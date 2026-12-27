"""Serve the built React app and game socket behind Render's HTTPS endpoint."""
import asyncio
import os
from pathlib import Path
import secrets
import signal
import logging

LOGGER = logging.getLogger(__name__)

from tornado.ioloop import PeriodicCallback
from tornado.web import Application, RequestHandler, StaticFileHandler

from diplomacy import Server
from diplomacy.server.bots import play
from diplomacy.server.mail import EmailSettings
from diplomacy.server.connection_handler import ConnectionHandler
from diplomacy.utils import constants
from diplomacy.utils.common import hash_password


class Health(RequestHandler):
    """Report readiness after the game server starts."""

    def initialize(self, server):
        self.server = server

    async def get(self):
        store = getattr(self.server, 'store', None)
        try:
            ready = store is None or await store.owns_writer()
        except Exception:
            ready = False
        self.set_status(200 if ready else 503)
        self.write('ok' if ready else 'not ready')


async def main():
    """Keep the legacy bot socket private and publish only the browser routes."""
    build = Path(__file__).resolve().parents[1] / 'web' / 'build'
    if not (build / 'index.html').is_file():
        raise RuntimeError('Build diplomacy/web before launching the hosted server')
    # Compute expensive password hashes before claiming database ownership.
    bot_password = secrets.token_urlsafe(32)
    admin_hash, bot_hash = await asyncio.gather(
        asyncio.to_thread(hash_password, secrets.token_urlsafe(32)),
        asyncio.to_thread(hash_password, bot_password))
    if os.environ.get("DATABASE_URL"):
        from diplomacy.server.postgres import restore_server
        # During migration the legacy instance may restart and claim a newer generation.
        # Restore a fresh snapshot on each retry; never flush a stale snapshot.
        from diplomacy.utils.exceptions import ResponseException
        for attempt in range(8):
            server = await restore_server(os.environ["DATABASE_URL"])
            server.users.get_user('admin').password_hash = admin_hash
            server.users.get_user(constants.PRIVATE_BOT_USERNAME).password_hash = bot_hash
            server.save_data()
            try:
                await server.store.flush()
                break
            except ResponseException:
                await server.store.connection.close()
                server.working_directory.cleanup()
                if attempt == 7:
                    raise
                await asyncio.sleep(2)
    else:
        server = Server(server_dir=os.environ.get("STATECRAFT_DATA_DIR", "hosted-data"))
    server.users.get_user('admin').password_hash = admin_hash
    server.users.get_user(constants.PRIVATE_BOT_USERNAME).password_hash = bot_hash
    if getattr(server, "store", None):
        # Initial database flush completed during restore above.
        # Retry pending writes after transient failures even with no connected players.
        PeriodicCallback(server.store.flush, 10000).start()
    private_port = int(os.environ.get('STATECRAFT_BOT_PORT', constants.DEFAULT_PORT))
    server.start(port=private_port, address='127.0.0.1')
    app = Application([
        (r"/api/email", EmailSettings, {"server": server}),
        (r'/healthz', Health, {'server': server}),
        (r'/ws', ConnectionHandler, {'server': server}),
        (r'/(.*)', StaticFileHandler, {'path': str(build), 'default_filename': 'index.html'}),
    ], websocket_ping_interval=30, websocket_ping_timeout=30)
    listener = app.listen(int(os.environ.get('PORT', '10000')), address='0.0.0.0')
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(sig, stop.set)
    # Register saved human campaigns without automatically running unattended bot-only games.
    for game_id in list(server.get_game_indices()):
        try:
            saved = server.load_game(game_id)
            if saved.is_game_active and saved.get_expected_controls_count() > 0:
                server.get_game(game_id)
        except Exception:
            LOGGER.warning('Could not register a saved campaign for bots')
    bot = asyncio.ensure_future(play(bot_password, private_port))
    stopping = asyncio.create_task(stop.wait())
    try:
        done, _ = await asyncio.wait((bot, stopping), return_when=asyncio.FIRST_COMPLETED)
        if bot in done:
            try:
                await bot
            except Exception:
                LOGGER.warning('Bot disconnected; awaiting shutdown rather than reclaiming database ownership')
                await stopping
    finally:
        listener.stop()
        bot.cancel()
        stopping.cancel()
        await asyncio.gather(bot, stopping, return_exceptions=True)
        if getattr(server, 'store', None):
            try:
                await asyncio.wait_for(server.store.flush(), timeout=5)
            except Exception:
                LOGGER.warning('Final flush unavailable; previously committed saves retained')
            if server.store.connection:
                await server.store.connection.close()



if __name__ == '__main__':
    asyncio.run(main())
