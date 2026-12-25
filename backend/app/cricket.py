"""Pure, testable T20 rules for the demo league."""
from copy import deepcopy
import random

TEAMS = {"Mumbai Meteors": ["Arjun Mehta", "Dev Sharma", "Kabir Rao", "Rohan Patel", "Nikhil Shah", "Aditya Jain", "Vikram Singh", "Aman Joshi", "Karan Das", "Sahil Roy", "Neel Kumar"],
         "Bengal Blazers": ["Ishan Sen", "Ravi Bose", "Ayaan Nair", "Tanmay Ghosh", "Raj Malhotra", "Abhay Dutt", "Mihir Saha", "Jay Reddy", "Pranav Pal", "Varun Sethi", "Akash Paul"]}
TEAM_NAMES = list(TEAMS)


def new_innings(cycle=1, innings=1, target=None):
    batting, bowling = TEAM_NAMES if innings == 1 else TEAM_NAMES[::-1]
    return {"cycle": cycle, "innings": innings, "batting_team": batting, "bowling_team": bowling,
            "runs": 0, "wickets": 0, "legal_balls": 0, "extras": 0, "target": target,
            "striker": 0, "non_striker": 1, "next_batter": 2, "over_runs": 0, "over_started": False,
            "batters": [{"name": name, "runs": 0, "balls": 0, "fours": 0, "sixes": 0, "status": "not out" if i < 2 else "yet to bat"} for i, name in enumerate(TEAMS[batting])],
            "bowlers": [{"name": name, "runs": 0, "balls": 0, "wickets": 0} for name in TEAMS[bowling][-5:]],
            "recent": [], "overs_log": [], "previous_overs": [], "partnership": {"runs": 0, "balls": 0},
            "status": "live", "result": None}


def scoreboard(state):
    balls = state["legal_balls"]
    target = state["target"]
    needed = max(0, target-state["runs"]) if target is not None else None
    return {**state, "overs": f"{balls//6}.{balls%6}",
            "run_rate": round(state["runs"]*6/balls, 2) if balls else 0,
            "required_rate": round(needed*6/(120-balls), 2) if needed is not None and balls < 120 else None,
            "runs_needed": needed, "bowler": state["bowlers"][min(balls//6,19)%5]["name"]}


def random_outcome():
    return random.choices(["0","1","2","3","4","6","W","Wd","Nb"], [30,31,12,2,12,5,5,2,1])[0]


def deliver(previous, outcome):
    state = deepcopy(previous)
    if state["status"] != "live":
        raise ValueError("Innings is finished")
    over = state["legal_balls"]//6+1
    batter = state["batters"][state["striker"]]
    bowler = state["bowlers"][(over-1)%5]
    legal = outcome not in ("Wd", "Nb")
    wicket = outcome == "W"
    batter_runs = int(outcome) if outcome.isdigit() else 0
    extras = int(not legal)
    runs = batter_runs + extras
    state["runs"] += runs
    state["extras"] += extras
    state["over_runs"] += runs
    bowler["runs"] += runs
    state["over_started"] = True
    if legal:
        state["legal_balls"] += 1
        batter["balls"] += 1
        bowler["balls"] += 1
        batter["runs"] += batter_runs
        batter["fours"] += int(batter_runs == 4)
        batter["sixes"] += int(batter_runs == 6)
    if wicket:
        state["wickets"] += 1
        bowler["wickets"] += 1
        batter["status"] = "out"
        if state["next_batter"] < 11:
            state["striker"] = state["next_batter"]
            state["batters"][state["striker"]]["status"] = "not out"
            state["next_batter"] += 1
    # .setdefault keeps snapshots saved before these fields existed working.
    overs = state.setdefault("overs_log", [])
    if not overs or overs[-1]["over"] != over:
        overs.append({"over": over, "runs": 0, "wickets": 0})
    overs[-1]["runs"] += runs
    overs[-1]["wickets"] += int(wicket)
    stand = state.setdefault("partnership", {"runs": 0, "balls": 0})
    stand["runs"] += runs
    stand["balls"] += int(legal)
    if wicket:
        state["partnership"] = {"runs": 0, "balls": 0}
    name = batter["name"]
    if batter_runs % 2:
        state["striker"], state["non_striker"] = state["non_striker"], state["striker"]
    over_finished = legal and state["legal_balls"] % 6 == 0
    completed_runs = state["over_runs"]
    if over_finished:
        state["striker"], state["non_striker"] = state["non_striker"], state["striker"]
        state["over_runs"] = 0
        state["over_started"] = False
    if state["target"] is not None and state["runs"] >= state["target"]:
        state["status"] = "complete"
        state["result"] = f'{state["batting_team"]} won by {10-state["wickets"]} wickets'
    elif state["wickets"] == 10 or state["legal_balls"] == 120:
        state["status"] = "complete"
        if state["target"] is not None:
            margin = state["target"]-1-state["runs"]
            state["result"] = "Match tied" if margin == 0 else f'{state["bowling_team"]} won by {margin} runs'
    state["recent"] = (state["recent"] + [outcome])[-12:]
    ball = {"over": over, "outcome": outcome, "legal": legal, "runs": runs,
            "batter": name, "bowler": bowler["name"], "wicket": wicket,
            "over_finished": over_finished, "over_total": completed_runs}
    return state, ball
