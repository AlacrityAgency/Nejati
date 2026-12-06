using System;
using System.Collections.Specialized;
using System.Globalization;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Web;
using Microsoft.ReportingServices.Interfaces;

namespace BimPortalCustomAuth
{
    /// <summary>
    /// PBIRS IAuthenticationExtension2 implementation (T8.2).
    /// Validates HMAC-SHA256 signed headers (X-BIM-User, X-BIM-Ts, X-BIM-Sig)
    /// injected by Reverse Proxy after Edge Auth (/internal/auth/verify).
    /// </summary>
    public sealed class CustomAuthExtension : IAuthenticationExtension2
    {
        private string _sharedSecret = string.Empty;
        private const int MaxAgeSeconds = 60;

        public string LocalizedName => "BIM Portal Edge SSO";

        public void SetConfiguration(string configuration)
        {
            _sharedSecret = Environment.GetEnvironmentVariable("PBIRS_SSO_SHARED_SECRET") ?? string.Empty;
        }

        public static bool VerifyHmacHeaders(
            string username,
            string tsStr,
            string sigHex,
            string secret,
            long? nowUnix = null)
        {
            if (string.IsNullOrWhiteSpace(username) ||
                string.IsNullOrWhiteSpace(tsStr) ||
                string.IsNullOrWhiteSpace(sigHex) ||
                string.IsNullOrEmpty(secret))
            {
                return false;
            }

            if (!long.TryParse(tsStr, NumberStyles.Integer, CultureInfo.InvariantCulture, out long ts))
                return false;

            long now = nowUnix ?? DateTimeOffset.UtcNow.ToUnixTimeSeconds();
            if (Math.Abs(now - ts) > MaxAgeSeconds)
                return false;

            using var hmac = new HMACSHA256(Encoding.UTF8.GetBytes(secret));
            byte[] hash = hmac.ComputeHash(Encoding.UTF8.GetBytes($"{username}:{ts}"));
            string expectedHex = BitConverter.ToString(hash).Replace("-", "").ToLowerInvariant();
            return FixedTimeEquals(expectedHex, sigHex.ToLowerInvariant());
        }

        private static bool FixedTimeEquals(string a, string b)
        {
            if (a.Length != b.Length) return false;
            int diff = 0;
            for (int i = 0; i < a.Length; i++) diff |= a[i] ^ b[i];
            return diff == 0;
        }

        public void GetUserInfo(IRSRequestContext requestContext, out IIdentity userIdentity, out IntPtr userId)
        {
            userId = IntPtr.Zero;
            NameValueCollection headers = requestContext?.Headers ?? HttpContext.Current?.Request?.Headers;
            if (headers == null)
                throw new UnauthorizedAccessException("Missing request headers");

            string user = headers["X-BIM-User"] ?? string.Empty;
            string ts = headers["X-BIM-Ts"] ?? string.Empty;
            string sig = headers["X-BIM-Sig"] ?? string.Empty;

            if (!VerifyHmacHeaders(user, ts, sig, _sharedSecret))
                throw new UnauthorizedAccessException("Invalid or expired Edge Auth HMAC signature");

            userIdentity = new GenericIdentity(user, "BimPortalEdgeSSO");
        }

        public void GetUserInfo(out IIdentity userIdentity, out IntPtr userId)
        {
            GetUserInfo(null, out userIdentity, out userId);
        }

        public bool LogonUser(string userName, string password, string authority) => false;

        public bool IsValidPrincipalName(string principalName) => !string.IsNullOrWhiteSpace(principalName);
    }
}
