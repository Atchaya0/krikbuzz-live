# Test report

Phase 1 local run: Python 3.10.11, SQLite, installed FastAPI 0.111 and SQLAlchemy 2.0.31. Command: python -m pytest -q tests from backend. Actual result: 5 passed in 16.45s, 1 Pydantic deprecation warning (subsequently corrected). Alembic initial migration generated and applied successfully on SQLite. PostgreSQL and public deployment have not been tested. No latency measurements yet.
