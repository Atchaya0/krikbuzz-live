"""Generative ball-by-ball commentary with a fact check on every line.

The model writes the prose; this module decides whether it may be shown. A line that
names the wrong player, the wrong outcome, an unknown number or a detail the simulator
never records is dropped, and the caller falls back to the verified-template path.
"""
import json
import logging
import os
import re
from time import monotonic

import httpx
from pydantic import BaseModel

from .cricket import TEAMS

logger = logging.getLogger(__name__)

PROMPT = (
    "You are an excited T20 television commentator calling a live match. Write one short line "
    "(under 20 words) for every delivery given. Put energy into it: exclaim on FOUR, SIX and "
    "WICKET, build pressure on dot balls, and use the score, runs needed or balls left when they "
    "add drama. Never start two lines the same way, and avoid flat phrasing such as 'concedes', "
    "'gives' or 'bowls to'. Use only the facts supplied and name the batter or the bowler. Never "
    "describe shot types, field positions, how a wicket fell, crowd reaction, milestones or "
    "anything else that is not in the data. Write numbers as digits."
)


class Line(BaseModel):
    seq: int
    commentary: str


class Lines(BaseModel):
    lines: list[Line]


# Details the simulator does not record, so any mention would be invented.
UNRECORDED = re.compile(
    r"\b(caught|catch|bowled|lbw|stumped|stumps|run[- ]out|yorker|bouncer|full toss|googly|"
    r"drive[sn]?|drove|pull(s|ed)?|cuts?|sweeps?|swept|loft(s|ed)?|edge[sd]?|covers?|mid[- ]?wicket|"
    r"mid[- ](on|off)|square leg|fine leg|long[- ](on|off)|third man|point|slips?|gully|deep|crowd|"
    r"appeal|review|umpire|fifty|half[- ]century|century|hat[- ]?trick|milestone|free hit|record)\b",
    re.I,
)
WICKET = re.compile(r"\b(wicket|out|gone|dismiss\w*|departs?|falls?|fell)\b", re.I)
WORD_NUMBERS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def _names(player):
    return [part for part in (player, *player.split()) if len(part) > 2]


def _mentions(text, player):
    return any(re.search(rf"\b{re.escape(part)}\b", text, re.I) for part in _names(player))


def facts(ball):
    board = ball["scoreboard"]
    return {
        "seq": ball["seq"], "over": ball["over"], "outcome": ball["outcome"], "runs": ball["runs"],
        "bowler": ball["bowler"], "batter": ball["batter"], "innings": board["innings"],
        "score": board["runs"], "wickets": board["wickets"], "runs_needed": board.get("runs_needed"),
        "balls_left": 120 - board["legal_balls"],
    }


def grounded(text, ball):
    """True only when nothing in the line contradicts or goes beyond the delivery record."""
    text = text.strip()
    if not 10 <= len(text) <= 200 or "\n" in text or UNRECORDED.search(text):
        return False
    data = facts(ball)
    outcome = data["outcome"]
    batter, bowler = data["batter"], data["bowler"]
    if not (_mentions(text, batter) or _mentions(text, bowler)):
        return False
    lowered = text.lower()
    # Another player from either squad must not appear.
    allowed = {part.lower() for player in (batter, bowler) for part in _names(player)}
    for roster in TEAMS.values():
        for player in roster:
            for part in _names(player):
                if part.lower() not in allowed and re.search(rf"\b{re.escape(part.lower())}\b", lowered):
                    return False
    numbers = {data[key] for key in ("over", "runs", "score", "wickets", "runs_needed", "balls_left", "innings") if data[key] is not None}
    if any(int(found) not in numbers for found in re.findall(r"\d+", text)):
        return False
    if outcome != "W" and WICKET.search(text):
        return False
    if outcome == "W" and not WICKET.search(text):
        return False
    if outcome != "6" and re.search(r"\bsix(es)?\b|\bmaximum\b|over the rope|clears the", lowered):
        return False
    if outcome != "4" and re.search(r"\bfours?\b", lowered):
        return False
    if outcome not in ("4", "6") and re.search(r"\bboundary\b|\bfence\b|\brope", lowered):
        return False
    if outcome == "4" and not re.search(r"\bfour\b|\bboundary\b|\b4\b", lowered):
        return False
    if outcome == "6" and not re.search(r"\bsix\b|\bmaximum\b|\b6\b|rope", lowered):
        return False
    if outcome != "Wd" and re.search(r"\bwides?\b", lowered):
        return False
    if outcome != "Nb" and re.search(r"\bno[- ]?ball\b", lowered):
        return False
    if outcome != "0" and re.search(r"\bdot\b|\bno runs?\b", lowered):
        return False
    if outcome != "1" and re.search(r"\bsingle\b", lowered):
        return False
    if outcome != "2" and re.search(r"\b(a couple|brace)\b", lowered):
        return False
    for word, value in WORD_NUMBERS.items():
        if re.search(rf"\b{word} (more )?runs?\b", lowered) and value not in (data["runs"], data["runs_needed"]):
            return False
    return True


class Budget:
    """Separate, conservative request budget for the writing model."""

    def __init__(self):
        self.recent = []
        self.day = None
        self.used = 0
        self.blocked_until = 0.0

    def take(self):
        now = monotonic()
        day = int(now // 86400)
        if day != self.day:
            self.day, self.used = day, 0
        self.recent = [at for at in self.recent if at > now - 60]
        if (now < self.blocked_until or len(self.recent) >= int(os.getenv("COMMENTARY_MAX_RPM", "8"))
                or self.used >= int(os.getenv("COMMENTARY_MAX_RPD", "450"))):
            return False
        self.recent.append(now)
        self.used += 1
        return True


budget = Budget()


def settings():
    provider = os.getenv("COMMENTARY_PROVIDER", "gemini")
    model = os.getenv("COMMENTARY_MODEL", "")
    key = os.getenv("COMMENTARY_API_KEY", "")
    if not key and provider == "gemini" and os.getenv("AI_PROVIDER", "gemini").startswith("gemini"):
        key = os.getenv("AI_API_KEY", "")
    return (provider, model, key) if model and key else None


def wanted(app):
    """Spend the writing quota only while somebody is watching (unless told otherwise)."""
    if settings() is None:
        return False
    return os.getenv("COMMENTARY_VIEWERS_ONLY", "1") != "1" or bool(app.state.hub.clients)


async def request_lines(provider, model, key, deliveries):
    body = json.dumps({"deliveries": deliveries}, separators=(",", ":"))
    async with httpx.AsyncClient(timeout=10) as http:
        if provider == "groq":
            response = await http.post("https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": "Bearer " + key}, json={"model": model, "response_format": {"type": "json_object"},
                    "messages": [{"role": "system", "content": PROMPT + " Return JSON matching " + json.dumps(Lines.model_json_schema())},
                                 {"role": "user", "content": body}]})
        else:
            response = await http.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": key}, json={"systemInstruction": {"parts": [{"text": PROMPT}]},
                    "contents": [{"parts": [{"text": body}]}],
                    "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": Lines.model_json_schema()}})
        if response.status_code == 429:
            budget.blocked_until = monotonic() + 60
        response.raise_for_status()
        result = response.json()
    if provider == "groq":
        content = result["choices"][0]["message"]["content"]
    else:
        content = "".join(part["text"] for part in result["candidates"][0]["content"]["parts"]
                          if "text" in part and not part.get("thought"))
    return Lines.model_validate_json(content)


async def write_lines(balls):
    """Return {seq: line} for the lines that pass the fact check. Never raises for provider trouble."""
    config = settings()
    if config is None or not budget.take():
        return {}
    by_seq = {ball["seq"]: ball for ball in balls}
    try:
        written = await request_lines(*config, [facts(ball) for ball in balls])
    except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Commentary writer failed error=%s", type(exc).__name__)
        return {}
    accepted = {line.seq: line.commentary.strip() for line in written.lines
                if line.seq in by_seq and grounded(line.commentary, by_seq[line.seq])}
    logger.info("Commentary writer accepted=%s requested=%s", len(accepted), len(balls))
    return accepted
