from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_cloud_container_installs_websocket_protocol_support() -> None:
    requirements = (PROJECT_ROOT / "App" / "Api" / "requirements.txt").read_text(encoding="utf-8")
    normalized = {line.strip().lower() for line in requirements.splitlines() if line.strip()}

    assert any(
        requirement.startswith("uvicorn[standard]")
        or requirement.startswith("websockets")
        or requirement.startswith("wsproto")
        for requirement in normalized
    )
