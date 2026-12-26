"""Serve the built React app and game socket behind Render's HTTPS endpoint."""
import asyncio
import os
from pathlib import Path
import secrets

from tornado.ioloop import PeriodicCallback
from tornado.web import Application, RequestHandler, StaticFileHandler

from diplomacy import Server
from diplomacy.server.bots import play
from diplomacy.server.connection_handler import ConnectionHandler
from diplomacy.utils import constants
from diplomacy.utils.common import hash_password


class Health(RequestHandler):
    """Report readiness after the game server starts."""

    def get(self):
        self.write('ok')


async def main():
    """Keep the legacy bot socket private and publish only the browser routes."""
    build = Path(__file__).resolve().parents[1] / 'web' / 'build'
    if not (build / 'index.html').is_file():
        raise RuntimeError('Build diplomacy/web before launching the hosted server')
    if os.environ.get("DATABASE_URL"):
        from diplomacy.server.postgres import restore_server
        server = await restore_server(os.environ["DATABASE_URL"])
    else:
        server = Server(server_dir=os.environ.get("STATECRAFT_DATA_DIR", "hosted-data"))
    bot_password = secrets.token_urlsafe(32)
    server.users.get_user('admin').password_hash = hash_password(secrets.token_urlsafe(32))
    server.users.get_user(constants.PRIVATE_BOT_USERNAME).password_hash = hash_password(bot_password)
    if getattr(server, "store", None):
        server.save_data()
        await server.store.flush()
        # Retry pending writes after transient failures even with no connected players.
        PeriodicCallback(server.store.flush, 10000).start()
    private_port = int(os.environ.get('STATECRAFT_BOT_PORT', constants.DEFAULT_PORT))
    server.start(port=private_port, address='127.0.0.1')
    app = Application([
        (r'/healthz', Health),
        (r'/ws', ConnectionHandler, {'server': server}),
        (r'/(.*)', StaticFileHandler, {'path': str(build), 'default_filename': 'index.html'}),
    ], websocket_ping_interval=30, websocket_ping_timeout=30)
    app.listen(int(os.environ.get('PORT', '10000')), address='0.0.0.0')
    await play(bot_password, private_port)


if __name__ == '__main__':
    asyncio.run(main())
