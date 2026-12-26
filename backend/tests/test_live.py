from fastapi.testclient import TestClient
from app.config import Settings
from app.main import create_app

def test_replay_and_restart(tmp_path):
    settings = Settings("sqlite+aiosqlite:///"+(tmp_path/"match.db").as_posix(),
                        "testing-secret-with-at-least-32-characters", ("http://localhost:5173",),
                        "admin@example.com", "AdminPassword123456")
    with TestClient(create_app(settings, initialize_schema=True)) as client:
        admin = client.post("/api/auth/login",json={"email":"admin@example.com","password":"AdminPassword123456"}).json()
        headers = {"Authorization":"Bearer "+admin["token"]}
        assert client.post("/api/matches/demo/simulate").status_code == 401
        with client.websocket_connect("/ws?matchId=demo&since=0") as ws:
            one = ws.receive_json()
            assert one["seq"] == 1
            generated = client.post("/api/matches/demo/simulate",headers=headers).json()
            next_seq = generated["seq"]
            last = one["seq"]
            while last < next_seq:
                event = ws.receive_json()
                if event["type"] != "ball":
                    continue
                assert event["seq"] == last+1
                last = event["seq"]
        assert client.get("/api/matches/demo/balls?since=0").json()["balls"][0]["seq"] == 1
    with TestClient(create_app(settings, initialize_schema=True)) as client:
        with client.websocket_connect(f"/ws?matchId=demo&since={next_seq-1}") as ws:
            assert ws.receive_json()["seq"] == next_seq
        assert client.get("/api/matches").json()["matches"][0]["seq"] >= next_seq


def test_viewers_connect_while_the_simulator_holds_the_hub_lock(tmp_path):
    settings = Settings("sqlite+aiosqlite:///"+(tmp_path/"match.db").as_posix(),
                        "testing-secret-with-at-least-32-characters", ("http://localhost:5173",))
    app = create_app(settings, initialize_schema=True, start_workers=False)
    with TestClient(app) as client:
        client.portal.call(app.state.hub.lock.acquire)
        with client.websocket_connect("/ws?matchId=demo&since=0"):
            assert len(app.state.hub.clients) == 1
        client.portal.call(app.state.hub.lock.release)
