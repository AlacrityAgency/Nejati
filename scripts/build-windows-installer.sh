#!/usr/bin/env bash
set -euo pipefail

# Lightweight Windows Server 2022 Installer Builder (.iso + .zip)
# Produces dist/bim-portal-windows-installer.iso & dist/bim-portal-windows-installer.zip
# Includes Install-BIM-Portal.bat, PowerShell scripts (with auto OCR/ONNX model download),
# Docker Compose configs, PBIRS SSO C# source, clean app source, and Persian PDF docs.

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
STAGE_DIR="${ROOT_DIR}/dist/bim-portal-windows-installer"
ISO_OUT="${ROOT_DIR}/dist/bim-portal-windows-installer.iso"
ZIP_OUT="${ROOT_DIR}/dist/bim-portal-windows-installer.zip"

rm -rf "${STAGE_DIR}" "${ISO_OUT}" "${ZIP_OUT}"
mkdir -p "${STAGE_DIR}"/{compose,scripts,source,docs}

echo "[1/4] Staging Windows installer, scripts, compose, and docs..."
cp "${ROOT_DIR}/Install-BIM-Portal.bat" "${STAGE_DIR}/"
cp "${ROOT_DIR}/infra/docker-compose.prod.yml" "${STAGE_DIR}/compose/"
cp "${ROOT_DIR}/infra/docker-compose.dev.yml" "${STAGE_DIR}/compose/"
cp "${ROOT_DIR}/infra/docker-compose.speckle.yml" "${STAGE_DIR}/compose/"
cp "${ROOT_DIR}/infra/.env.example" "${STAGE_DIR}/compose/"
cp -R "${ROOT_DIR}/pbirs_sso" "${STAGE_DIR}/compose/"
cp "${ROOT_DIR}/scripts/"*.ps1 "${STAGE_DIR}/scripts/"
cp "${ROOT_DIR}/scripts/pbix_sanitizer.py" "${STAGE_DIR}/scripts/"
cp -R "${ROOT_DIR}/docs/"* "${STAGE_DIR}/docs/"

cat > "${STAGE_DIR}/README_INSTALL_FA.txt" <<'EOF'
======================================================================
  راهنمای نصب پورتال هوشمند BIM 4D/5D روی Windows Server 2022
======================================================================

۱. فایل ISO را در ویندوز دابل‌کلیک (Mount) کنید یا محتویات را در یک پوشه
   مانند C:\BIM_Portal_Installer کپی نمایید.
۲. روی فایل Install-BIM-Portal.bat راست‌کلیک کرده و گزینه
   "Run as Administrator" را انتخاب کنید.
۳. نصاب به‌صورت خودکار موارد زیر را انجام می‌دهد:
   - بررسی پیش‌نیازها (preflight.ps1)
   - ساخت پوشه‌های ۱۰ پروژه در D:\BIM_Portal_Data\Projects\Proj_01..Proj_10
   - دانلود خودکار وزن‌های آفلاین PaddleOCR ONNX و ONNX INT8 768-D
     (در محیط بدون اینترنت از پرچم -SkipModelDownload استفاده کنید)
   - تولید رمزهای تصادفی امن در compose\.env
   - راه‌اندازی سرویس‌ها با Docker Compose و ایجاد ۱۰ اسکیمای PostgreSQL 16
۴. پس از پایان نصب، رمز موقت یک‌بارمصرف مدیر سامانه (sysadmin) را یادداشت کنید.
۵. مستندات کامل فنی و راهنمای کاربری در پوشه docs\BIM_Portal_Technical_Documentation_fa.pdf
   در دسترس است.
EOF

echo "[2/4] Copying clean application source (excluding node_modules/.next/__pycache__)..."
rsync -a \
  --exclude 'node_modules' \
  --exclude '.next' \
  --exclude '__pycache__' \
  --exclude '*.pyc' \
  --exclude '.pytest_cache' \
  --exclude '*.tsbuildinfo' \
  --exclude '.DS_Store' \
  "${ROOT_DIR}/backend" \
  "${ROOT_DIR}/flux_core" \
  "${ROOT_DIR}/workers" \
  "${ROOT_DIR}/portal" \
  "${ROOT_DIR}/db" \
  "${STAGE_DIR}/source/"

echo "[3/4] Generating SHA256SUMS..."
(cd "${STAGE_DIR}" && find . -type f ! -name "SHA256SUMS" -print0 | sort -z | xargs -0 shasum -a 256 > SHA256SUMS)

echo "[4/4] Building .iso and .zip packages..."
if command -v hdiutil >/dev/null 2>&1; then
  hdiutil makehybrid -iso -joliet -default-volume-name "BIM_PORTAL_SETUP" -o "${ISO_OUT}" "${STAGE_DIR}"
elif command -v xorriso >/dev/null 2>&1; then
  xorriso -as mkisofs -o "${ISO_OUT}" -J -R -V "BIM_PORTAL_SETUP" "${STAGE_DIR}"
fi
(cd "${ROOT_DIR}/dist" && zip -qr "bim-portal-windows-installer.zip" "bim-portal-windows-installer")

ls -lh "${ISO_OUT}" "${ZIP_OUT}"
