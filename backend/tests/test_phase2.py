import asyncio
import jwt
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from datetime import datetime, timedelta, timezone

from app.auth import decode_token
from app.config import Settings
from app.cricket import deliver, new_innings, scoreboard
from app.live import Hub
from app.main import create_app

SECRET = "phase-two-test-secret-not-for-production"

def test_invalid_jwt_subject_and_algorithm():
    claims={"iss":"krikbuzz-live","sub":"2147483648","iat":datetime.now(timezone.utc),
            "exp":datetime.now(timezone.utc)+timedelta(minutes=1)}
    with pytest.raises(HTTPException) as error:
        decode_token(jwt.encode(claims,SECRET,algorithm="HS256"),SECRET)
    assert error.value.status_code==401
    claims["sub"]="1"
    with pytest.raises(HTTPException) as error:
        decode_token(jwt.encode(claims,SECRET,algorithm="HS384"),SECRET)
    assert error.value.status_code==401

def test_real_protected_endpoints_and_invalid_socket(tmp_path):
    settings=Settings("sqlite+aiosqlite:///"+(tmp_path/"auth.db").as_posix(),SECRET,("http://localhost:5173",))
    with TestClient(create_app(settings,initialize_schema=True)) as client:
        user=client.post("/api/auth/signup",json={"email":"fan@example.com","password":"Password123456","name":"Fan"}).json()
        headers={"Authorization":"Bearer "+user["token"]}
        assert client.post("/api/matches/demo/simulate",headers=headers).status_code==403
        assert client.post("/api/matches/demo/simulate").status_code==401
        assert client.post("/api/matches/demo/predictions",json={"innings":1,"over":2,"bucket":"0-5"}).status_code==401
        for path,origin in [("/ws?matchId=demo&since=-1",None),("/ws?matchId=demo&since=999999",None),
                            ("/ws?matchId=demo&since=0","https://evil.example")]:
            with pytest.raises(Exception) as error:
                with client.websocket_connect(path,headers={"origin":origin} if origin else {}):
                    pass
            assert getattr(error.value,"code",None)==1008

def test_slow_socket_queue_is_bounded():
    hub=Hub()
    slow=asyncio.Queue(maxsize=2)
    fast=asyncio.Queue(maxsize=4)
    hub.clients.update([slow,fast])
    for seq in range(1,4):
        hub.publish({"type":"ball","seq":seq})
    assert slow not in hub.clients and slow.get_nowait() is None
    assert [fast.get_nowait()[0]["seq"] for _ in range(3)]==[1,2,3]

def test_scoreboard_legal_ball_arithmetic_and_required_rate():
    s=new_innings(innings=2,target=121)
    for outcome in ["4","1","Wd","Nb","6","0","2","0"]:
        s,ball=deliver(s,outcome)
    assert s["runs"]==15 and s["extras"]==2 and s["legal_balls"]==6
    score=scoreboard(s)
    assert score["run_rate"]==15 and score["required_rate"]==round(106*6/114,2)
    assert ball["over_finished"] and sum(p["runs"] for p in s["bowlers"])==s["runs"]
    assert sum(p["runs"] for p in s["batters"])+s["extras"]==s["runs"]

def test_full_twenty_overs_and_chase_result():
    s=new_innings()
    for _ in range(120):
        s,_=deliver(s,"1")
    assert s["status"]=="complete" and scoreboard(s)["overs"]=="20.0"
    assert all(p["balls"]==24 for p in s["bowlers"])
    chase=new_innings(innings=2,target=121)
    for _ in range(120):
        chase,_=deliver(chase,"1")
    assert chase["result"]=="Match tied"
