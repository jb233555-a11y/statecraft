"""Exercise hosted email without external credentials or a live database."""
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from tornado.testing import AsyncHTTPTestCase, gen_test
from tornado.web import Application

from diplomacy import Game
from diplomacy.server import mail
from diplomacy.server.user import User
from diplomacy.server.users import Users


class TestEmail(AsyncHTTPTestCase):
    def get_app(self):
        users = Users()
        users.add_user('alice', 'hash')
        users.add_user('bob', 'hash')
        self.user = users.get_user('alice')
        self.token = users.connect_user('alice', object())
        self.server = SimpleNamespace(users=users, save_data=Mock(),
                                      store=SimpleNamespace(owns_writer=AsyncMock(return_value=True),
                                                            flush=AsyncMock()))
        mail.pending.clear()
        mail.cooldowns.clear()
        self.send = Mock(return_value={'id': 'test'})
        for context in (patch.dict(mail.os.environ, RESEND_API_KEY='fake',
                                   RESEND_VERIFY_TEMPLATE='verify', RESEND_PHASE_TEMPLATE='phase'),
                        patch.object(mail.resend.Emails, 'send', self.send)):
            context.start()
            self.addCleanup(context.stop)
        return Application([('/api/email', mail.EmailSettings, {'server': self.server})])

    def post(self, action, **fields):
        return self.fetch('/api/email', method='POST', body=json.dumps(dict(action=action, **fields)),
                          headers={'Authorization': 'Bearer ' + self.token}).code

    def test_verify_disable(self):
        self.assertIsNone(User.from_dict({'username': 'old', 'password_hash': 'x'}).phase_email)
        self.assertEqual(self.post('request', email='invalid'), 400)
        self.assertEqual(self.post('request', email='alice@example.org'), 200)
        self.assertEqual(self.post('request', email='alice@example.org'), 429)
        code = self.send.call_args.args[0]['template']['variables']['CODE']
        self.assertEqual(self.post('verify', code='bad'), 400)
        self.assertIsNone(self.user.phase_email)
        self.assertEqual(self.post('verify', code=code), 200)
        self.assertEqual(User.from_dict(self.user.to_dict()).phase_email, 'alice@example.org')
        self.assertEqual(self.post('verify', code=code), 400)
        self.assertEqual(self.post('disable'), 200)
        self.assertIsNone(self.user.phase_email)
        self.token = 'invalid'
        self.assertEqual(self.post('status'), 401)

    @gen_test
    async def test_phase(self):
        game = Game()
        game.set_status('active')
        game.powers['FRANCE'].set_controlled('alice')
        game.powers['ENGLAND'].set_controlled('alice')
        self.user.phase_email = 'alice@example.org'
        phase = game.get_current_phase()
        await mail.notify_phase(self.server, game, phase)
        self.send.assert_not_called()
        game.powers['GERMANY'].set_controlled('bob')
        for _ in range(2):
            await mail.notify_phase(self.server, game, phase)
        self.assertEqual(self.send.call_count, 2)
        self.assertEqual(self.send.call_args_list[0], self.send.call_args_list[1])
        self.assertEqual(self.send.call_args.args[0]['to'], ['alice@example.org'])
        self.send.side_effect = TimeoutError()
        await mail.notify_phase(self.server, game, phase)

    @gen_test
    async def test_processed_phase(self):
        from diplomacy.server.server import Server
        from diplomacy.server.server_game import ServerGame
        import asyncio

        game = ServerGame(n_controls=2)
        game.set_status('active')
        for country, name in [('FRANCE', 'alice'), ('GERMANY', 'bob')]:
            game.powers[country].set_controlled(name)
            game.set_orders(country, [])
        self.user.phase_email = 'alice@example.org'
        self.server.save_game = Mock()
        delivered = asyncio.Event()

        async def record(*args):
            await original(*args)
            delivered.set()

        original = mail.notify_phase
        with patch('diplomacy.server.server.Notifier') as notifier, patch.object(mail, 'notify_phase', record):
            notifier.return_value.notify_game_processed = AsyncMock()
            await Server._process_game(self.server, game)
            await asyncio.wait_for(delivered.wait(), 2)
        self.server.store.flush.assert_awaited_once()
        self.send.assert_called_once()
        self.assertEqual(self.send.call_args.args[0]['template']['variables']['PHASE'], game.get_current_phase())
