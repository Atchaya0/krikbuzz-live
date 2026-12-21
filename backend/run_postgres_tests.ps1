# The supplied database must be a dedicated empty test database.
$DatabaseUrl = $env:TEST_DATABASE_URL
if ($DatabaseUrl -notmatch '^postgresql\+(asyncpg|psycopg)://') {
    throw "Provide a PostgreSQL SQLAlchemy URL for an empty test database."
}
$env:DATABASE_URL=$DatabaseUrl
$env:TEST_DATABASE_URL=$DatabaseUrl
if ($DatabaseUrl.StartsWith('postgresql+psycopg://')) {
    python -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from alembic.config import main; main(['upgrade','head'])"
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    python -c "import asyncio,pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); raise SystemExit(pytest.main(['-q','tests/test_postgres.py']))"
} else {
    python -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
    python -m pytest -q tests/test_postgres.py
}
exit $LASTEXITCODE
