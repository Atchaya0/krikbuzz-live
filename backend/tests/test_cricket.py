from app.cricket import new_innings, deliver, scoreboard

def test_extras_and_legal_balls():
    s = new_innings()
    for outcome in ["Wd","Nb","4","1","0","2","0","6"]:
        s, b = deliver(s, outcome)
    assert s["runs"] == 15
    assert s["legal_balls"] == 6
    assert s["extras"] == 2
    assert scoreboard(s)["overs"] == "1.0"
    assert scoreboard(s)["run_rate"] == 15
    assert b["over_finished"]
    assert b["over_total"] == 15

def test_strike_wicket_and_target():
    s = new_innings(target=3)
    s, _ = deliver(s, "1")
    assert s["striker"] == 1
    s, _ = deliver(s, "W")
    assert s["wickets"] == 1 and s["striker"] == 2
    s, _ = deliver(s, "4")
    assert s["status"] == "complete"

def test_all_out():
    s = new_innings()
    for _ in range(10):
        s, _ = deliver(s, "W")
    assert s["wickets"] == 10 and s["status"] == "complete"
