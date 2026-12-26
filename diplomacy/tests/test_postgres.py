"""Integration check. Use a dedicated, empty local PostgreSQL test database."""
import asyncio
import os

import pytest

pytest.importorskip('psycopg')
from diplomacy.server.postgres import PostgresStore
from diplomacy.utils.exceptions import ResponseException

@pytest.mark.skipif(not os.getenv('STATECRAFT_TEST_DATABASE_URL'), reason='Requires disposable PostgreSQL')
def test_restart_and_deletion(tmp_path):
    """Restore native JSON, prevent stale writes, and keep deleted games deleted."""
    asyncio.run(check_restart(tmp_path))


async def check_restart(tmp_path):
    url = os.environ['STATECRAFT_TEST_DATABASE_URL']
    first, second, third = (PostgresStore(url) for _ in range(3))
    db = await first.connect()
    # Use a private schema so the test never touches application tables.
    schema = 'test_' + os.urandom(12).hex()
    await db.execute('CREATE SCHEMA ' + schema)
    try:
        for store in (first, second, third):
            conn = await store.connect()
            await conn.execute('SET search_path TO ' + schema)
        await first.restore(tmp_path / 'first')
        first.pending.update({'': '{"accounts":1}', 'match': '{"phase":"F1901M"}'})
        await first.flush()
        await second.restore(tmp_path / 'second')
        data = tmp_path / 'second' / 'data'
        assert (data / 'server.json').read_text() == '{"accounts":1}'
        assert (data / 'games/match.json').read_text() == '{"phase":"F1901M"}'
        first.pending['match'] = '{}'
        with pytest.raises(ResponseException):
            await first.flush()
        second.pending['match'] = None
        await second.flush()
        await third.restore(tmp_path / 'third')
        assert not (tmp_path / 'third/data/games/match.json').exists()
    finally:
        await db.execute('DROP SCHEMA ' + schema + ' CASCADE')
        for store in (first, second, third):
            if store.connection:
                await store.connection.close()
