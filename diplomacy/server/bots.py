"""Simple local opponents for the development server's standard-map bot queue."""
import asyncio
import logging
import random

from diplomacy.client.connection import connect
from diplomacy.utils import constants
from diplomacy.utils.exceptions import ResponseException


def choose_orders(game, name):
    """Prefer moves, retreats and builds, respecting the adjustment count."""
    possible = game.get_all_possible_orders()
    locations = game.get_orderable_locations(name)
    random.shuffle(locations)
    if game.get_current_phase().endswith('A'):
        power = game.get_power(name)
        locations = locations[:abs(len(power.centers) - len(power.units))]
    orders = []
    destinations = set()
    owned = set(game.get_power(name).centers)
    centers = set(game.map.scs)
    for location in locations:
        options = possible[location]
        preferred = [order for order in options
                     if ' - ' in order or ' R ' in order or order.endswith(' B')]
        if game.get_current_phase().endswith('M'):
            moves = [order for order in options if len(order.split()) == 4 and order.split()[2] == '-']
            if moves:
                def score(order):
                    target = order.split()[3].split('/')[0]
                    return (4 if target in centers and target not in owned else 0) - (6 if target in destinations else 0) + random.random()
                chosen = max(moves, key=score)
                destinations.add(chosen.split()[3].split('/')[0])
                orders.append(chosen)
                continue
            preferred = [order for order in options if order.endswith(' H')]
        if preferred or options:
            orders.append(random.choice(preferred or list(options)))
    return orders


async def play(password=constants.PRIVATE_BOT_PASSWORD, port=constants.DEFAULT_PORT):
    connection = await connect('127.0.0.1', port)
    channel = await connection.authenticate(constants.PRIVATE_BOT_USERNAME, password)
    # The client keeps weak references. Retain active games for phase notifications.
    games = {}
    while True:
        games = {key: game for key, game in games.items()
                 if not (game.is_game_completed or game.is_game_canceled)}
        waiting = await channel.get_dummy_waiting_powers(buffer_size=100)
        for game_id, names in waiting.items():
            for name in names:
                try:
                    game = await channel.join_game(game_id=game_id, power_name=name)
                    games[game_id, name] = game
                    if game.is_game_active:
                        await game.set_orders(power_name=name, orders=choose_orders(game, name), wait=False)
                except ResponseException:
                    # A player may have joined or the phase may have changed.
                    logging.exception("Could not submit orders for %s in %s", name, game_id)
        await asyncio.sleep(3)


if __name__ == '__main__':
    asyncio.run(play())
