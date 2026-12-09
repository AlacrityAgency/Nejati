#!/usr/bin/env bash
set -euo pipefail

# Air-Gapped Offline Bundle Builder (macOS Apple Silicon -> linux/amd64) (T9.1)
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIST_DIR="${ROOT_DIR}/dist/bim-portal-offline"

rm -rf "${DIST_DIR}"
mkdir -p "${DIST_DIR}"/{compose,payload,scripts,source,docs}

echo "[1/5] Building linux/amd64 images via docker buildx..."
docker buildx build --platform linux/amd64 --load -t bim-portal/backend:latest -f "${ROOT_DIR}/backend/Dockerfile" "${ROOT_DIR}"
docker buildx build --platform linux/amd64 --load -t bim-portal/workers:latest -f "${ROOT_DIR}/workers/Dockerfile" "${ROOT_DIR}"
docker buildx build --platform linux/amd64 --load -t bim-portal/portal:latest -f "${ROOT_DIR}/portal/Dockerfile" "${ROOT_DIR}"

echo "[2/5] Exporting compressed image tarballs (zstd)..."
docker save \
  bim-portal/backend:latest \
  bim-portal/workers:latest \
  bim-portal/portal:latest \
  pgvector/pgvector:pg16 \
  redis:7-alpine \
  caddy:2.8-alpine \
  | zstd -T0 -o "${DIST_DIR}/payload/bim-portal-images-amd64.tar.zst"

echo "[3/5] Copying compose, scripts, source, and docs..."
cp "${ROOT_DIR}/infra/docker-compose.prod.yml" "${DIST_DIR}/compose/"
cp "${ROOT_DIR}/infra/docker-compose.speckle.yml" "${DIST_DIR}/compose/"
cp "${ROOT_DIR}/infra/.env.example" "${DIST_DIR}/compose/"
cp -R "${ROOT_DIR}/pbirs_sso" "${DIST_DIR}/compose/"
cp "${ROOT_DIR}/scripts/"*.ps1 "${DIST_DIR}/scripts/"
cp "${ROOT_DIR}/Install-BIM-Portal.bat" "${DIST_DIR}/"
cp "${ROOT_DIR}/scripts/pbix_sanitizer.py" "${DIST_DIR}/scripts/"
cp -R "${ROOT_DIR}/backend" "${ROOT_DIR}/flux_core" "${ROOT_DIR}/workers" "${ROOT_DIR}/portal" "${ROOT_DIR}/db" "${DIST_DIR}/source/"
cp -R "${ROOT_DIR}/docs/"* "${DIST_DIR}/docs/"

echo "[4/5] Generating SHA256SUMS..."
(cd "${DIST_DIR}" && find . -type f ! -name "SHA256SUMS" -print0 | sort -z | xargs -0 shasum -a 256 > SHA256SUMS)

echo "[5/5] Packaging .zip and .iso..."
(cd "${ROOT_DIR}/dist" && zip -qr "bim-portal-offline-amd64.zip" "bim-portal-offline")
if command -v xorriso >/dev/null 2>&1; then
  xorriso -as mkisofs -o "${ROOT_DIR}/dist/bim-portal-offline-amd64.iso" -J -R "${DIST_DIR}"
elif command -v mkisofs >/dev/null 2>&1; then
  mkisofs -o "${ROOT_DIR}/dist/bim-portal-offline-amd64.iso" -J -R "${DIST_DIR}"
elif command -v hdiutil >/dev/null 2>&1; then
  hdiutil makehybrid -iso -joliet -default-volume-name "BIM_PORTAL_INSTALL" -o "${ROOT_DIR}/dist/bim-portal-offline-amd64.iso" "${DIST_DIR}"
else
  echo "Note: xorriso/mkisofs/hdiutil not found; ZIP bundle created at dist/bim-portal-offline-amd64.zip"
fi

echo "Offline bundle ready in ${ROOT_DIR}/dist/"
