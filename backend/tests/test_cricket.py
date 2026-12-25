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


def test_over_log_and_partnership_follow_deliveries():
    from app.cricket import new_innings, deliver
    state = new_innings()
    for outcome in ["4", "Wd", "1", "0", "0", "0", "0", "6"]:
        state, _ = deliver(state, outcome)
    assert state["overs_log"] == [{"over": 1, "runs": 6, "wickets": 0}, {"over": 2, "runs": 6, "wickets": 0}]
    assert state["partnership"] == {"runs": 12, "balls": 7}
    state, _ = deliver(state, "W")
    assert state["partnership"] == {"runs": 0, "balls": 0}
    assert state["overs_log"][-1]["wickets"] == 1
