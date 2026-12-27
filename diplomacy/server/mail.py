"""Opt-in phase alerts for the single hosted writer."""
import asyncio
import hashlib
import json
import logging
import os
import secrets
import time

from email_validator import EmailNotValidError, validate_email
import resend
from tornado.web import HTTPError, RequestHandler

from diplomacy.utils.constants import PRIVATE_BOT_USERNAME

LOG = logging.getLogger(__name__)
SENDER = 'Statecraft <notifications@mail.playstatecraft.fyi>'
pending = {}
cooldowns = {}
send_lock = asyncio.Lock()


def enabled():
    return all(os.getenv(name) for name in (
        'RESEND_API_KEY', 'RESEND_VERIFY_TEMPLATE', 'RESEND_PHASE_TEMPLATE'))


async def deliver(address, template, variables, event):
    key = hashlib.sha256(json.dumps(event).encode()).hexdigest()
    params = {'from': SENDER, 'to': [address],
              'template': {'id': os.environ[template], 'variables': variables}}
    async with send_lock:
        try:
            result = await asyncio.to_thread(resend.Emails.send, params, {'idempotency_key': key})
            LOG.info('Statecraft email accepted %s', result['id'])
        except Exception as error:
            LOG.warning('Email delivery failed (%s)', type(error).__name__)
            return False
        finally:
            await asyncio.sleep(0.55)
    return True


async def notify_phase(server, game, phase):
    if not enabled() or not game.is_game_active or game.get_current_phase() != phase:
        return
    players = {p.get_controller() for p in game.powers.values()
               if p.is_controlled() and p.get_controller() != PRIVATE_BOT_USERNAME}
    if len(players) < 2:
        return
    for name in players:
        user = server.users.get_user(name)
        if not user or not user.phase_email:
            continue
        if not any(p.get_controller() == name and not p.is_eliminated() for p in game.powers.values()):
            continue
        await deliver(user.phase_email, 'RESEND_PHASE_TEMPLATE',
                      {'GAME': game.game_id, 'PHASE': phase},
                      [game.game_id, game.timestamp_created, phase, name])


class EmailSettings(RequestHandler):
    def initialize(self, server):
        self.server = server

    async def post(self):
        self.set_header('Cache-Control', 'no-store')
        token = self.request.headers.get('Authorization', '').removeprefix('Bearer ')
        users = self.server.users
        if not token or not users.token_is_alive(token):
            raise HTTPError(401)
        name = users.get_name(token)
        user = users.get_user(name)
        try:
            data = json.loads(self.request.body)
            action = data['action']
        except (ValueError, TypeError, KeyError):
            raise HTTPError(400)
        if action == 'status':
            self.write({'available': bool(getattr(self.server, 'store', None) and enabled()),
                        'active': bool(user.phase_email)})
            return
        if not getattr(self.server, 'store', None) or not await self.server.store.owns_writer():
            raise HTTPError(503)
        now = time.monotonic()
        for mapping in (pending, cooldowns):
            for key, value in list(mapping.items()):
                if value[0] <= now:
                    del mapping[key]
        if action == 'request' and enabled():
            try:
                address = validate_email(str(data.get('email', '')), check_deliverability=False,
                                         allow_smtputf8=False).normalized
            except EmailNotValidError:
                raise HTTPError(400)
            keys = [('user', name), ('address', address.lower())]
            if any(k in cooldowns for k in keys) or len(cooldowns) >= 20:
                raise HTTPError(429)
            for key in keys:
                cooldowns[key] = (now + 60,)
            code = f'{secrets.randbelow(1000000):06d}'
            challenge = [now + 600, user, address, code, 5]
            pending[name] = challenge
            if not await deliver(address, 'RESEND_VERIFY_TEMPLATE', {'CODE': code}, [secrets.token_hex(16)]):
                if pending.get(name) is challenge:
                    del pending[name]
                raise HTTPError(503)
            self.write({'sent': True})
            return
        if action == 'verify' and enabled():
            challenge = pending.get(name)
            if not challenge or challenge[1] is not user:
                raise HTTPError(400)
            challenge[4] -= 1
            if not secrets.compare_digest(challenge[3].encode(), str(data.get('code', '')).encode()):
                if not challenge[4]:
                    del pending[name]
                raise HTTPError(400)
            user.phase_email = challenge[2]
        elif action == 'disable':
            user.phase_email = None
        else:
            raise HTTPError(400)
        pending.pop(name, None)
        self.server.save_data()
        await self.server.store.flush()
        self.write({'active': bool(user.phase_email)})
