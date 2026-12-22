"""The mode's numbers and seating, apart so they can be tested without the game."""
import math

# The start options: key, default, and what the settings window shows.
OPTIONS = (
    ("game", "versus", {"choices": ["versus", "survival"], "label": "Game",
                        "help": "Versus: the last king standing wins. Survival: hold as long as you can."}),
    ("map", "2v2", {"choices": ["2v2", "4v4"], "label": "Map"}),
    ("wave_seconds", 30, {"min": 5, "max": 300, "label": "Wave every", "subtitle": "In seconds"}),
    ("cooldown_seconds", 10, {"min": 0, "max": 120, "label": "Cooldown",
                              "subtitle": "Seconds per tier, while the line is on the field"}),
    ("barrier_life", 500, {"min": 1, "max": 100000, "label": "Barrier health", "active_if": {"map": "2v2"}}),
    ("upgrade_share", 20, {"min": 0, "max": 100, "label": "Barrier per king upgrade",
                           "subtitle": "Percent of its starting health", "active_if": {"map": "2v2"}}),
    ("survival_mercs", "attack", {"choices": ["attack", "fight"], "label": "Mercenaries",
                                  "help": "Attack: your mercenaries come down your lane. "
                                          "Fight: they leave your king and fight the waves for you.",
                                  "active_if": {"game": "survival"}}),
)

SIDES = ("west", "east")
LANES_BY_MAP = {"2v2": {"west": (1, 2), "east": (5, 6)},
          "4v4": {"west": (1, 2, 3, 4), "east": (5, 6, 7, 8)}}

# The mythium a bot keeps before it sends a mercenary.
BOT_SEND_MYTHIUM = 60
# A bot buys a king upgrade while its barrier is below this share or its king below KING_DAMAGED.
BARRIER_LOW = 0.5
KING_DAMAGED = 0.9


def map_name(options):
    """The game's map for the chosen options."""
    return "legiontd2" if options["map"] == "4v4" else "legiontd2_2v2"


def side_lanes(map_, side):
    """The lanes of one side on the `2v2` or `4v4` map."""
    return LANES_BY_MAP[map_][side]


def side_of(lane):
    return "west" if lane <= 4 else "east"


def partner_of(lane):
    """The other lane of the pair sharing a corridor (2v2) or a middle (4v4)."""
    return lane + 1 if lane % 2 == 1 else lane - 1


def seat_lanes(options, seated, solo, bot, is_bot):
    """The lanes the mode plays, from what the lobby asks for (lane to player or bot), or None when
    the lobby does not fit. Lobby bots become `bot()`. In Versus a player alone gets bots on every
    other lane. In Survival everyone plays the West side, in lane order, and the East side is
    empty."""
    seats = {lane: (bot() if is_bot(who) else who) for lane, who in seated.items()}
    west, east = side_lanes(options["map"], "west"), side_lanes(options["map"], "east")
    if options["game"] == "survival":
        if len(seats) > len(west):
            return None
        return {lane: seats[old] for lane, old in zip(west, sorted(seats))}
    if any(lane not in west + east for lane in seats):
        return None
    if solo:
        for lane in west + east:
            seats.setdefault(lane, bot())
    return seats


def corridor_area(king, below_gate):
    """The 2v2 corridor squares between a king's area and the squares below its gate, as
    `(left, bottom, right, top)` from the two regions' corners."""
    return (below_gate[0], king[3] - 0.5, below_gate[2], below_gate[1] - 1.0)


def cooldown_ms(base_seconds, tier):
    """A line's cooldown: the base cooldown times the tier of the fighter placed."""
    return int(base_seconds * tier * 1000)


def lines_to_release(cooling, on_field):
    """The cooling lines (base type to milliseconds left) with no fighter left on the field."""
    return {line for line in cooling if line not in on_field}


def sale_price(value, life, max_life):
    """What a sale pays: the fighter's value times its share of health left."""
    if max_life <= 0:
        return 0
    return math.floor(value * max(0.0, min(life, max_life)) / max_life)


def barrier_after_upgrade(life, max_life, start, share_pct, is_open):
    """The barrier after one king upgrade, as `(life, max_life, closes)`. The maximum grows by the
    share of the starting health. A standing barrier gains as much health, and an open one closes
    again with that much."""
    added = start * share_pct / 100
    if is_open:
        return (added, max_life + added, True)
    return (life + added, max_life + added, False)


def heal(life, max_life, whole_share, missing_share, seconds):
    """The health a unit gains in `seconds` from its king's regen (shares of whole and missing
    health per second), capped at its maximum."""
    gained = (whole_share * max_life + missing_share * (max_life - life)) * seconds
    return max(0.0, min(gained, max_life - life))


def barrier_bar(life, max_life, is_open):
    """The barrier's bar under the king: its share of its maximum and the exact health."""
    shown = 0 if is_open else math.ceil(life)
    share = 0.0 if is_open or max_life <= 0 else round(max(0.0, min(1.0, life / max_life)), 3)
    return share, f"{shown} / {math.ceil(max_life)}"


def held_text(ms):
    """The end screen line of a Survival game."""
    seconds = int(ms // 1000)
    return f"{seconds // 60}:{seconds % 60:02d} held"


def bot_king_upgrade(offers, bought, barrier_share, king_share):
    """The king upgrade a bot buys: Regen and Attack in turn, while its barrier is below half or
    its king is damaged."""
    low = barrier_share is not None and barrier_share < BARRIER_LOW
    if not offers or not (low or king_share < KING_DAMAGED):
        return None
    order = ("regen", "attack") if bought % 2 == 0 else ("attack", "regen")
    return next((kind for kind in order if kind in offers), offers[0])


def bot_sends(offers, mythium, game, survival_mercs):
    """The mercenaries a bot hires this second: the last offered once it holds enough mythium.
    Survival mercenaries that attack its own lane are never hired."""
    if not offers or mythium < BOT_SEND_MYTHIUM or (game == "survival" and survival_mercs == "attack"):
        return []
    return [offers[-1]]
