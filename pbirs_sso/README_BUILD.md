# راهنمای بیلد و استقرار افزونه `BimPortalCustomAuth` در `PBIRS` (`T8.2`)

1. فایل `Microsoft.ReportingServices.Interfaces.dll` را از مسیر نصب `Power BI Report Server` (`C:\Program Files\Microsoft Power BI Report Server\PBIRS\Portal\`) کپی کنید.
2. روی سرور بیلد ویندوز (`.NET Framework 4.8`) دستور زیر را اجرا کنید:
   ```powershell
   msbuild BimPortalCustomAuth.csproj /p:Configuration=Release
   ```
3. فایل خروجی `BimPortalCustomAuth.dll` را در مسیرهای `PBIRS\Portal\bin` و `PBIRS\ReportServer\bin` قرار دهید.
4. تنظیمات `rsreportserver.config.template` را در `rsreportserver.config` اعمال و سرویس `PBIRS` را ریستارت کنید.
5. متغیر محیطی `PBIRS_SSO_SHARED_SECRET` را دقیقاً هم‌مقدار با `.env` بک‌اند روی سرویس ویندوز تنظیم کنید.
