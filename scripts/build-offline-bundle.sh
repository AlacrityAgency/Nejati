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
IMAGES=(
  bim-portal/backend:latest
  bim-portal/workers:latest
  bim-portal/portal:latest
  pgvector/pgvector:pg16
  redis:7-alpine
  caddy:2.8-alpine
)
for base_img in pgvector/pgvector:pg16 redis:7-alpine caddy:2.8-alpine; do
  docker image inspect "${base_img}" >/dev/null 2>&1 || docker pull --platform linux/amd64 "${base_img}"
done

SPECKLE_STATUS="omitted"
if [[ "${INCLUDE_SPECKLE:-true}" == "true" ]]; then
  if docker image inspect speckle/speckle-server:2.20 >/dev/null 2>&1 || docker pull --platform linux/amd64 speckle/speckle-server:2.20; then
    IMAGES+=(speckle/speckle-server:2.20)
    SPECKLE_STATUS="included (payload/bim-portal-images-amd64.tar.zst)"
  else
    echo "Warning: failed to pull speckle/speckle-server:2.20; continuing without Speckle image." >&2
    SPECKLE_STATUS="failed-to-pull (pull manually before air-gapped transfer)"
  fi
fi

docker save "${IMAGES[@]}" | zstd -T0 -o "${DIST_DIR}/payload/bim-portal-images-amd64.tar.zst"

echo "[3/5] Copying compose, pbirs_sso, scripts, source, assets, and docs..."
cp "${ROOT_DIR}/infra/docker-compose.prod.yml" "${DIST_DIR}/compose/"
cp "${ROOT_DIR}/infra/docker-compose.speckle.yml" "${DIST_DIR}/compose/"
cp "${ROOT_DIR}/infra/.env.example" "${DIST_DIR}/compose/"
# Must sit at ${DIST_DIR}/pbirs_sso so compose/docker-compose.prod.yml resolves ../pbirs_sso/Caddyfile.template
cp -R "${ROOT_DIR}/pbirs_sso" "${DIST_DIR}/pbirs_sso"
cp "${ROOT_DIR}/scripts/"*.ps1 "${DIST_DIR}/scripts/"
cp "${ROOT_DIR}/Install-BIM-Portal.bat" "${DIST_DIR}/"
cp "${ROOT_DIR}/scripts/pbix_sanitizer.py" "${DIST_DIR}/scripts/"
cp -R "${ROOT_DIR}/backend" "${ROOT_DIR}/flux_core" "${ROOT_DIR}/workers" "${ROOT_DIR}/portal" "${ROOT_DIR}/db" "${DIST_DIR}/source/"
cp -R "${ROOT_DIR}/docs/"* "${DIST_DIR}/docs/"

mkdir -p "${DIST_DIR}/payload/assets"
ONNX_STAGED="fetched-by-install.ps1 (or stage under payload/assets/models)"
if [[ -d "${ROOT_DIR}/models" ]]; then
  cp -R "${ROOT_DIR}/models" "${DIST_DIR}/payload/assets/models"
  ONNX_STAGED="included (payload/assets/models)"
fi
MPXJ_STAGED="optional-staged-separately (MPXJ_JAR_PATH=/opt/mpxj/mpxj.jar; JSON .mpp fallback active)"
if [[ -d "${ROOT_DIR}/vendor/mpxj" ]]; then
  cp -R "${ROOT_DIR}/vendor/mpxj" "${DIST_DIR}/payload/assets/mpxj"
  MPXJ_STAGED="included (payload/assets/mpxj)"
fi

cat > "${DIST_DIR}/BUNDLE_MANIFEST.md" <<EOF
# BIM Portal Offline Bundle Manifest (linux/amd64)

## 1. Bundle Directory Layout
- \`compose/docker-compose.prod.yml\` (mounts \`../pbirs_sso/Caddyfile.template\`)
- \`compose/docker-compose.speckle.yml\`
- \`compose/.env.example\`
- \`pbirs_sso/\` (Caddyfile.template, iis_arr_web.config.template, BimPortalCustomAuth)
- \`payload/bim-portal-images-amd64.tar.zst\`
- \`payload/assets/\` (optional pre-staged ONNX & MPXJ assets)
- \`source/\` (backend, flux_core, workers, portal, db — supports local \`docker compose build\`)
- \`scripts/\` (install.ps1, preflight.ps1, backup.ps1, restore.ps1, upgrade.ps1, rollback.ps1, uninstall.ps1, collect-diagnostics.ps1, pbix_sanitizer.py)
- \`docs/\` (01–08 + pbix_remediation_guide.md + ThirdPartyNotices.txt)

## 2. Container Images (linux/amd64)
- \`bim-portal/backend:latest\` (includes \`backend/\`, \`flux_core/\`, \`db/\`, \`workers/\`)
- \`bim-portal/workers:latest\` (OpenJDK 17 + JPype1 + Node.js 20 + ONNX Runtime + RapidOCR + PyMuPDF)
- \`bim-portal/portal:latest\` (Next.js standalone + local Vazirmatn fonts)
- \`pgvector/pgvector:pg16\`
- \`redis:7-alpine\`
- \`caddy:2.8-alpine\`
- \`speckle/speckle-server:2.20\` — ${SPECKLE_STATUS}

## 3. Air-Gapped AI / OCR / Schedule Assets
- **PaddleOCR ONNX (Persian/Arabic CPU):** ${ONNX_STAGED}
  Target host path: \`D:\\BIM_Portal_Data\\Models\\paddleocr-onnx\\\` (\`det.onnx\`, \`cls.onnx\`, \`rec.onnx\`, \`ppocr_keys_v1.txt\`)
- **Multilingual E5 Base ONNX INT8 (768-D CPU Embeddings):** ${ONNX_STAGED}
  Target host path: \`D:\\BIM_Portal_Data\\Models\\onnx-multilingual-e5-int8\\\` (\`model_quantized.onnx\`, \`tokenizer.json\`, \`config.json\`)
- **MPXJ (.mpp Parser via OpenJDK 17 + JPype1):** ${MPXJ_STAGED}
  Runtime env: \`MPXJ_JAR_PATH=/opt/mpxj/mpxj.jar\` (falls back to structured MPXJ JSON export when JAR is not mounted)
EOF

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
