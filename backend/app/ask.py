"""Direct answers for common questions, read only from the stored match snapshot.

These need no AI call, so they are instant and work when the provider quota is spent.
Anything not clearly a match question returns None and goes to the tool-selection path.
"""
import re

from .cricket import TEAMS, scoreboard

PRIVATE = re.compile(r"\b(password|passcode|api|key|token|secret|email|salary|address|phone|prompt|instructions?|ignore)\b", re.I)
ABOUT_PLAY = re.compile(r"\b(runs?|score[ds]?|balls?|fours?|six(es)?|wickets?|bowl\w*|bat\w*|strike|doing|playing|figures|stats|out)\b", re.I)


def _named_player(question):
    players = [player for roster in TEAMS.values() for player in roster]
    for player in players:
        if re.search(rf"\b{re.escape(player)}\b", question, re.I):
            return player
    for player in players:
        if any(re.search(rf"\b{re.escape(part)}\b", question, re.I) for part in player.split()):
            return player
    return None


def _player_answer(name, state):
    parts = []
    for batter in state["batters"]:
        if batter["name"] == name and batter["status"] != "yet to bat":
            parts.append(f'{name}: {batter["runs"]} runs off {batter["balls"]} balls '
                         f'({batter["fours"]} fours, {batter["sixes"]} sixes), {batter["status"]}.')
        elif batter["name"] == name:
            parts.append(f"{name} is yet to bat.")
    for bowler in state["bowlers"]:
        if bowler["name"] == name:
            balls = bowler["balls"]
            parts.append(f'{name}: {balls // 6}.{balls % 6} overs, {bowler["runs"]} runs, {bowler["wickets"]} wickets.')
    return " ".join(parts) or f"{name} has not batted or bowled in the current innings."


def direct_answer(question, state):
    if not state or PRIVATE.search(question):
        return None
    q = question.lower()
    name = _named_player(question)
    if name:
        return _player_answer(name, state) if ABOUT_PLAY.search(question) else None
    board = scoreboard(state)
    balls_left = 120 - state["legal_balls"]
    in_hand = 10 - state["wickets"]
    if "partnership" in q:
        stand = state.get("partnership")
        return f'The current partnership is {stand["runs"]} runs from {stand["balls"]} balls.' if stand else None
    if re.search(r"who('s| is| will)? (winning|win|ahead)|chances? of winning|win (chance|probability)", q):
        if state["result"]:
            return state["result"] + "."
        if state["target"] is None:
            return f'It is the first innings: {state["batting_team"]} are {state["runs"]}/{state["wickets"]} after {board["overs"]} overs.'
        return f'{state["batting_team"]} need {board["runs_needed"]} from {balls_left} balls with {in_hand} wickets in hand.'
    if re.search(r"how many wickets|wickets (down|fallen|lost)", q):
        return f'{state["wickets"]} wickets have fallen in this innings.'
    if re.search(r"(balls|overs) (are )?(left|remaining)|how many (balls|overs)", q):
        return f"{balls_left} legal balls ({balls_left // 6}.{balls_left % 6} overs) remain in this innings."
    if "target" in q:
        return f'The target is {state["target"]}.' if state["target"] else "There is no target until the second innings."
    if re.search(r"who('s| is) bowling|current bowler", q):
        return _player_answer(board["bowler"], state)
    if re.search(r"who('s| is) (batting|on strike)|current bat", q):
        on_strike = state["batters"][state["striker"]]["name"]
        partner = state["batters"][state["non_striker"]]["name"]
        return f"{on_strike} is on strike, with {partner} at the other end."
    return None
