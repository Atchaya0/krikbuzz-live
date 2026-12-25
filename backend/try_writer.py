"""One real request to the commentary model: shows each line and whether the fact check accepts it.

Run from backend:  python try_writer.py      (uses one request of your free quota)
"""
import asyncio

from app import writer
from app.config import Settings
from app.cricket import deliver, new_innings, scoreboard


async def main():
    Settings.from_env()  # loads the project .env
    config = writer.settings()
    if config is None:
        raise SystemExit("Set COMMENTARY_MODEL (and a key) in .env first.")
    state, balls = new_innings(), []
    for seq, outcome in enumerate(["4", "0", "1", "W", "6", "Wd", "2", "0"], 1):
        state, ball = deliver(state, outcome)
        balls.append({"seq": seq, **ball, "scoreboard": scoreboard(state)})
    written = await writer.request_lines(*config, [writer.facts(ball) for ball in balls])
    for line in written.lines:
        ball = balls[line.seq - 1]
        print(ball["outcome"], "PASS  " if writer.grounded(line.commentary, ball) else "REJECT", line.commentary)


if __name__ == "__main__":
    asyncio.run(main())
