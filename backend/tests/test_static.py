from pathlib import Path
import secrets
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app


def test_single_service_serves_ui_and_api(tmp_path):
    assert (Path(__file__).resolve().parents[2] / "frontend" / "dist" / "index.html").is_file()
    settings = Settings("sqlite+aiosqlite:///" + (tmp_path / "static.db").as_posix(),
                        secrets.token_urlsafe(40), ("http://localhost:5173",))
    with TestClient(create_app(settings, initialize_schema=True, start_workers=False)) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        page = client.get("/")
        assert page.status_code == 200 and "<html" in page.text.lower()
