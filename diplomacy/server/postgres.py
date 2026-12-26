"""Single-instance hosted storage. Keep the engine's native JSON representation."""
import asyncio
import logging
from pathlib import Path
import tempfile

import psycopg
import ujson

from diplomacy import Server
from diplomacy.utils.exceptions import ResponseException, GameIdException

LOGGER = logging.getLogger(__name__)


def check_id(game_id):
    """Restored IDs must be single filenames inside the games directory."""
    if not game_id or '/' in game_id or '\\' in game_id or '\0' in game_id:
        raise GameIdException()


class PostgresStore:
    """Store only changed documents, fencing off older Render processes on restart."""

    def __init__(self, url):
        self.url = url
        self.pending = {}
        self.lock = asyncio.Lock()
        self.connection = None
        self.generation = None
        self.fenced = False

    async def connect(self):
        if self.connection is None or self.connection.closed:
            self.connection = await psycopg.AsyncConnection.connect(
                self.url, autocommit=True, connect_timeout=10, prepare_threshold=None)
        return self.connection

    async def restore(self, directory):
        """Materialize a consistent snapshot in a new private working directory."""
        root = Path(directory) / 'data'
        games = root / 'games'
        games.mkdir(parents=True)
        db = await self.connect()
        async with db.transaction():
            await db.execute('CREATE TABLE IF NOT EXISTS statecraft_writer '
                             '(id int PRIMARY KEY, generation bigint NOT NULL)')
            await db.execute('CREATE TABLE IF NOT EXISTS statecraft_saves '
                             '(name text PRIMARY KEY, document text NOT NULL)')
            cursor = await db.execute('INSERT INTO statecraft_writer VALUES (1, 1) '
                                      'ON CONFLICT (id) DO UPDATE SET generation = '
                                      'statecraft_writer.generation + 1 RETURNING generation')
            self.generation = (await cursor.fetchone())[0]
            async for name, document in await db.execute('SELECT name, document FROM statecraft_saves'):
                path = root / 'server.json'
                if name:
                    check_id(name)
                    path = games / (name + '.json')
                path.write_text(document, encoding='utf-8')

    async def owns_writer(self):
        if self.fenced or self.generation is None:
            return False
        async with self.lock:
            db = await self.connect()
            cursor = await db.execute('SELECT generation FROM statecraft_writer WHERE id=1')
            row = await cursor.fetchone()
            self.fenced = not row or row[0] != self.generation
            return not self.fenced

    async def flush(self):
        """Serialize commits and retain newer changes made while awaiting PostgreSQL."""
        async with self.lock:
            if not self.pending:
                return
            batch = self.pending.copy()
            try:
                db = await self.connect()
                async with db.transaction():
                    cursor = await db.execute('SELECT generation FROM statecraft_writer WHERE id=1 FOR UPDATE')
                    if (await cursor.fetchone())[0] != self.generation:
                        self.fenced = True
                        raise ResponseException('Server restarted. Reload to reconnect.')
                    for name, document in batch.items():
                        if document is None:
                            await db.execute('DELETE FROM statecraft_saves WHERE name=%s', (name,))
                        else:
                            await db.execute('INSERT INTO statecraft_saves VALUES (%s, %s) '
                                             'ON CONFLICT (name) DO UPDATE SET document=excluded.document',
                                             (name, document))
            except psycopg.Error as error:
                LOGGER.error('Database save failed (%s)', type(error).__name__)
                raise ResponseException('Save unconfirmed. Please retry.') from error
            for name, document in batch.items():
                if self.pending.get(name) == document:
                    self.pending.pop(name, None)


class PersistentServer(Server):
    """Queue immutable snapshots for request handling and scheduled phase changes."""
    store = None

    def save_data(self):
        super().save_data()
        if self.store:
            self.store.pending[''] = ujson.dumps(self.backup_server)

    def has_game_id(self, game_id):
        check_id(game_id)
        return super().has_game_id(game_id)

    def load_game(self, game_id):
        check_id(game_id)
        return super().load_game(game_id)

    def save_game(self, server_game):
        check_id(server_game.game_id)
        super().save_game(server_game)
        self.store.pending[server_game.game_id] = ujson.dumps(self.backup_games[server_game.game_id])

    def delete_game(self, server_game):
        super().delete_game(server_game)
        self.store.pending[server_game.game_id] = None


async def restore_server(url):
    """Never start an empty fallback server on a database connection failure."""
    store = PostgresStore(url)
    directory = tempfile.TemporaryDirectory(prefix='statecraft-')
    await store.restore(directory.name)
    server = PersistentServer(server_dir=directory.name)
    server.working_directory = directory
    server.store = store
    return server
