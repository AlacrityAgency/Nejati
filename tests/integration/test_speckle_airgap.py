from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_speckle_and_caddy_block_external_telemetry():
    speckle_yml = (ROOT / "infra" / "docker-compose.speckle.yml").read_text(encoding="utf-8")
    caddy = (ROOT / "pbirs_sso" / "Caddyfile.template").read_text(encoding="utf-8")

    # Speckle MUST disable tracking/telemetry and use native volume (no SMB)
    assert 'DISABLE_TRACKING: "true"' in speckle_yml
    assert 'SPECKLE_DISABLE_TELEMETRY: "true"' in speckle_yml
    assert "speckle_data:/app/blobs" in speckle_yml
    assert "PROJECTS_SMB_MOUNT_PATH" not in speckle_yml

    # Caddy MUST route /speckle/* and /reports/* through Edge Auth and strip client X-BIM-* headers
    assert "handle /speckle/*" in caddy
    assert "forward_auth backend:8000" in caddy
    assert "uri /internal/auth/verify" in caddy
    assert "request_header -X-BIM-User" in caddy
    assert "frame-ancestors 'self'" in caddy
    assert "bim2bi.ir" not in caddy
    assert "analytics.speckle.systems" not in caddy
