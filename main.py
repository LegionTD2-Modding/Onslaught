"""Onslaught: a mode on ProLeak's local server where a wave spawns on a clock, with no build or
fight phase. Fighters are placed at any time and never come back, each line under a cooldown while
it stands on the field. Each player builds in their lane and in the corridor (2v2) or middle (4v4)
shared with their partner. On the 2v2 map a barrier holds each corridor, and king upgrades
strengthen it.

The server scope (server.py) runs the mode on the local server; the client scope (client.py) shows
the announcements, the barriers under the kings' health bars and the time held in place of Victory and Defeat."""
from proleak import modes

# Importing the two scopes registers their handlers.
from . import client, server
from .rules import OPTIONS, map_name, seat_lanes

__all__ = ["client", "server"]

TOOLTIP = ("A wave spawns every few seconds and income comes with it. Place fighters at any time: each "
           "unit line cools down while it stands on the field, longer for higher tiers. Fighters hold "
           "their own ground and walk back when it is clear. On the 2v2 map, the waves must break a "
           "barrier to reach the corridor, and each king upgrade strengthens it.")


def seat(lobby):
    # Versus: the lobby's teams, with bots on every other lane for a player alone. Survival: everyone
    # on the West side.
    seated = modes.seat_default(lobby)
    if isinstance(seated, modes.Refusal):
        return seated
    lanes = seat_lanes(lobby.options, seated, lobby.solo, modes.bots.flexible, lambda who: isinstance(who, modes.Bot))
    if lanes is None:
        return modes.refuse("Onslaught has no lane for every player and bot here.")
    return lanes


@modes.mode("onslaught", title="Onslaught", subtitle="A wave every few seconds, no build phase.",
            tooltip=TOOLTIP, map=map_name, hue=0, seat=seat,
            options=[modes.option(key, default, **looks) for key, default, looks in OPTIONS])
def setup(game):
    server.setup(game)
