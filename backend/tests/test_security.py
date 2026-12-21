import secrets
from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app


def test_sql_injection_and_privilege_inputs(tmp_path):
    app=create_app(Settings("sqlite+aiosqlite:///"+(tmp_path/"security.db").as_posix(),
                            secrets.token_urlsafe(50),("http://localhost:5173",)),initialize_schema=True)
    with TestClient(app) as client:
        value="<img src=x onerror=alert(1)>"
        signup=client.post("/api/auth/signup",json={"email":"security@example.com","password":"Secur3PasswordValue","name":value})
        assert signup.status_code==201 and signup.json()["user"]["name"]==value
        assert signup.json()["user"]["role"]=="fan"
        bad=client.post("/api/auth/login",json={"email":"' OR 1=1--","password":"Secur3PasswordValue"})
        assert bad.status_code==422
        correct_email_wrong_password=client.post("/api/auth/login",json={"email":"security@example.com","password":"' OR '1'='1"})
        assert correct_email_wrong_password.status_code==401
        assert client.get("/api/matches/demo%27%20OR%201=1--/leaderboard").status_code==404
        token=signup.json()["token"]
        assert client.post("/api/matches/demo/simulate",headers={"Authorization":"Bearer "+token}).status_code==403
