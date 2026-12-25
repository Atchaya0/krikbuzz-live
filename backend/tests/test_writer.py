import asyncio
import json
import secrets

import httpx
import pytest

from app import writer
from app.config import Settings
from app.cricket import deliver, new_innings, scoreboard
from app.live import turn
from app.main import create_app


def ball(outcome, seq=1):
    state, data = deliver(new_innings(), outcome)
    return {"seq": seq, **data, "scoreboard": scoreboard(state)}


@pytest.mark.parametrize("outcome,line", [
    ("4", "FOUR! Arjun Mehta finds the boundary off Varun Sethi."),
    ("0", "Tight from the bowler, Mehta cannot get it away, dot ball."),
    ("W", "Big moment as Mehta is gone, and Sethi has the wicket."),
])
def test_accepts_lines_that_match_the_delivery(outcome, line):
    data = ball(outcome)
    line = line.replace("Varun Sethi", data["bowler"]).replace("Sethi", data["bowler"].split()[-1])
    assert writer.grounded(line, data)


@pytest.mark.parametrize("outcome,line", [
    ("1", "SIX! Arjun Mehta launches it."),
    ("4", "Arjun Mehta takes a quiet single."),
    ("0", "Arjun Mehta is out, what a wicket!"),
    ("4", "Arjun Mehta hits a glorious cover drive for four."),
    ("W", "Arjun Mehta is caught, out he goes."),
    ("4", "Four to Arjun Mehta, who moves to 87."),
    ("4", "Four! Dev Sharma finds the boundary."),
    ("2", "That is a lovely shot for two."),
])
def test_rejects_invented_or_wrong_details(outcome, line):
    assert not writer.grounded(line, ball(outcome))


@pytest.mark.asyncio
async def test_written_lines_are_stored_and_bad_ones_fall_back(tmp_path, monkeypatch):
    monkeypatch.setenv("COMMENTARY_MODEL", "fixture-writer")
    monkeypatch.setenv("COMMENTARY_API_KEY", "fixture-only")
    monkeypatch.setenv("COMMENTARY_VIEWERS_ONLY", "0")
    monkeypatch.setenv("AI_API_KEY", "")
    monkeypatch.setenv("AI_COMMENTARY_BATCH_SIZE", "2")
    monkeypatch.setenv("AI_COMMENTARY_WAIT_SECONDS", "60")
    monkeypatch.setattr(writer, "budget", writer.Budget())

    def handler(request):
        sent = json.loads(json.loads(request.content)["contents"][0]["parts"][0]["text"])["deliveries"]
        first, second = sent
        outcome = {"0": "a dot ball", "4": "four", "6": "six", "W": "the wicket", "1": "a single",
                   "2": "two runs", "3": "three runs", "Wd": "a wide", "Nb": "a no-ball"}[first["outcome"]]
        lines = [{"seq": first["seq"], "commentary": f'{first["batter"]} and it is {outcome}.'},
                 {"seq": second["seq"], "commentary": "An unnamed player plays a cover drive."}]
        return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps({"lines": lines})}]}}]})

    original = httpx.AsyncClient
    monkeypatch.setattr(writer.httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    app = create_app(Settings("sqlite+aiosqlite:///" + (tmp_path / "writer.db").as_posix(),
                              secrets.token_urlsafe(40), ("http://localhost:5173",)), initialize_schema=True)
    async with app.router.lifespan_context(app):
        queue = asyncio.Queue(maxsize=128)
        app.state.hub.clients.add(queue)
        await turn(app, force=True)
        await turn(app, force=True)
        updates = []
        while len(updates) < 2:
            event, _ = await asyncio.wait_for(queue.get(), timeout=5)
            if event["type"] == "commentary":
                updates.append(event)
    assert [update["ai_generated"] for update in updates] == [True, False]
    assert "cover drive" not in updates[1]["text"]
