from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app
from app.ai import Moderation
from app import engagement

def test_engagement(tmp_path,monkeypatch):
    settings=Settings("sqlite+aiosqlite:///"+(tmp_path/"engagement.db").as_posix(),
                      "long-test-secret-only-for-local-tests",("http://localhost:5173",))
    async def moderator(text):
        return Moderation(allowed=text!="abuse",reason="test fixture")
    monkeypatch.setattr(engagement,"moderate",moderator)
    with TestClient(create_app(settings,initialize_schema=True)) as client:
        fan=client.post("/api/auth/signup",json={"email":"fan@example.com","name":"Fan","password":"Password123456"}).json()
        headers={"Authorization":"Bearer "+fan["token"]}
        assert client.post("/api/matches/demo/chat",json={"text":"hi"}).status_code==401
        assert client.post("/api/matches/demo/chat",json={"text":"abuse"},headers=headers).status_code==422
        with client.websocket_connect("/ws?matchId=demo&since=0") as ws:
            assert client.post("/api/matches/demo/chat",json={"text":"Great match"},headers=headers).status_code==201
            while True:
                message=ws.receive_json()
                if message["type"]=="chat":
                    assert message["text"]=="Great match"
                    break
        for _ in range(3):
            assert client.post("/api/matches/demo/chat",json={"text":"hello"},headers=headers).status_code==201
        assert client.post("/api/matches/demo/chat",json={"text":"over limit"},headers=headers).status_code==429
        assert len(client.get("/api/matches/demo/chat").json()["messages"])==4
        board=client.get("/api/matches").json()["matches"][0]["scoreboard"]
        if board["status"]=="live":
            target=board["legal_balls"]//6+1+int(board["over_started"])
            pred={"innings":board["innings"],"over":target,"bucket":"6-10"}
            assert client.post("/api/matches/demo/predictions",json=pred,headers=headers).status_code==201
            assert client.post("/api/matches/demo/predictions",json=pred,headers=headers).status_code==409
        assert isinstance(client.get("/api/matches/demo/leaderboard").json()["leaderboard"],list)
        assert "answer" in client.post("/api/matches/demo/ask",json={"question":"Who is top scorer?"}).json()
