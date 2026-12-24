"""The mode's numbers and seating, apart so they can be tested without the game."""
import math

# The start options: key, default, and what the settings window shows.
OPTIONS = (
    ("game", "versus", {"choices": ["versus", "survival"], "label": "Game",
                        "help": "Versus: the last king standing wins. Survival: hold as long as you can."}),
    ("map", "2v2", {"choices": ["2v2", "4v4"], "label": "Map"}),
    ("survival_mercs", "attack", {"choices": ["attack", "fight"], "label": "Mercenaries",
                                  "help": "Attack: your mercenaries come down your lane. "
                                          "Fight: they leave your king and fight the waves for you.",
                                  "active_if": {"game": "survival"}}),
    ("economy", "1", {"choices": {"1": "x1", "2": "x2", "3": "x3", "4": "x4"}, "label": "Economy",
                      "subtitle": "Workers per purchase and gold per kill",
                      "help": "At x3, each worker you buy counts as three, and each kill pays three times its "
                              "gold. It applies to every player and bot."}),
    ("wave_seconds", 30, {"group": "Pace", "min": 5, "max": 300, "step": 5, "unit": "s", "label": "Time between waves"}),
    ("cooldown_seconds", 10, {"min": 0, "max": 120, "unit": "s", "label": "Unit cooldown", "subtitle": "Per tier of the unit placed",
                              "help": "After you place a unit, it cools down before you can place it again. After "
                                      "you upgrade one, only that upgrade cools down. A cooldown ends early when "
                                      "none of that unit is left on the field."}),
    ("lanes_each", 1, {"group": "Lanes", "min": 1, "max": 4, "max_if": {"map": {"2v2": 2}}, "label": "Lanes per player",
                       "help": "Each player defends this many lanes, while their side has enough lanes for "
                               "everyone. Starting gold, income, workers, mythium and supply are multiplied by "
                               "the number of lanes."}),
    ("lanes_cooldown", True, {"label": "Shorter cooldowns with several lanes",
                              "help": "Divides a player's cooldowns by the number of lanes they defend: half with 2 "
                                      "lanes, a quarter with 4."}),
    ("build_anywhere", False, {"label": "Build on your whole side",
                               "help": "Players can place fighters in every lane of their side, and in every "
                                       "corridor or middle."}),
    ("barrier_seconds", 10, {"group": "Barrier", "min": 0, "max": 300, "unit": "s", "label": "Barrier time",
                             "subtitle": "How long it holds one lane's wave",
                             "help": "How long a new barrier holds when every attacker of one lane reaches it. It is "
                                     "the same for every wave, and half as long when two lanes attack it at "
                                     "once. 0 removes the barriers.",
                             "active_if": {"map": "2v2"}}),
    ("upgrade_share", 20, {"min": 0, "max": 100, "step": 5, "unit": "%", "label": "Health per king upgrade",
                           "subtitle": "Share of the starting health", "active_if": {"map": "2v2"}}),
)

# What a change of legion costs, in gold.
LEGION_GOLD = 50
# The share of the gold spent on a fighter that a sale pays, for one never hurt.
SELL_SHARE = 0.75
SELL_TEXT = ("Sells the selected fighters. Each pays 75% of all the gold spent on it, multiplied by the lowest "
             "health it has ever had. A fighter that once dropped to 10% health sells for 10% of that price, "
             "even after it heals.")
# What each unit spell costs, in gold.
HEALTH_GOLD = 50
MANA_GOLD = 25

SIDES = ("west", "east")
LANES_BY_MAP = {"2v2": {"west": (1, 2), "east": (5, 6)},
          "4v4": {"west": (1, 2, 3, 4), "east": (5, 6, 7, 8)}}

# The corridor's build area, in map units: from the barrier (below the corridor top) down toward the
# king, on the lanes' squares (their z edges end in .5).
GATE_ROW = 1.5
CORRIDOR_DEPTH = 11.0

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


def lanes_per_player(lanes, humans, taken, wanted):
    """How many lanes each player of a side defends: up to `wanted`, the same for all of them. `lanes`
    is the side's number of lanes, `humans` its players and `taken` its seated players and bots."""
    return 1 if humans == 0 else 1 + min(wanted - 1, (lanes - taken) // humans)


def extra_lanes(lanes, humans, taken, wanted):
    """The lanes a side's players defend on top of their own, each with its player's lane: the ones
    after it."""
    count = lanes_per_player(len(lanes), len(humans), taken, wanted)
    return {lane + i: lane for lane in humans for i in range(1, count)}


def spread(lanes, seats, wanted, is_bot):
    """A side's seats with room for each player's extra lanes: the players first, then the bots. They
    stay where they are when nobody gets an extra lane."""
    humans = [seats[lane] for lane in sorted(seats) if not is_bot(seats[lane])]
    bots = [seats[lane] for lane in sorted(seats) if is_bot(seats[lane])]
    count = lanes_per_player(len(lanes), len(humans), len(seats), wanted)
    if count == 1:
        return seats
    spaced = {lanes[i * count]: who for i, who in enumerate(humans)}
    spaced.update(zip(lanes[len(humans) * count:], bots))
    return spaced


def seat_lanes(options, seated, solo, bot, is_bot):
    """The lanes the mode plays, from what the lobby asks for (lane to player or bot), or None when
    the lobby does not fit. Lobby bots become `bot()`. In Versus a player alone gets bots on every
    other lane. In Survival everyone plays the West side, in lane order, and the East side is
    empty. The extra lanes of a player with several are left out (see `extra_lanes`)."""
    west, east = side_lanes(options["map"], "west"), side_lanes(options["map"], "east")
    if options["game"] == "survival":
        if len(seated) > len(west):
            return None
        sides = [(west, {lane: seated[old] for lane, old in zip(west, sorted(seated))})]
    else:
        if any(lane not in west + east for lane in seated):
            return None
        sides = [(lanes, {lane: who for lane, who in seated.items() if lane in lanes}) for lanes in (west, east)]
    seats = {}
    for lanes, side in sides:
        side = spread(lanes, side, options["lanes_each"], is_bot)
        seats.update((lane, bot() if is_bot(who) else who) for lane, who in side.items())
        if solo and options["game"] == "versus":
            humans = [lane for lane in side if not is_bot(side[lane])]
            extra = extra_lanes(lanes, humans, len(side), options["lanes_each"])
            seats.update((lane, bot()) for lane in lanes if lane not in side and lane not in extra)
    return seats


def corridor_area(corridor_top):
    """The 2v2 corridor's build area as `(left, bottom, right, top)`: between its railings,
    CORRIDOR_DEPTH rows down from the barrier. `corridor_top` is a map region with `left`, `bottom`
    and `right`."""
    top = corridor_top.bottom - GATE_ROW
    return (corridor_top.left, top - CORRIDOR_DEPTH, corridor_top.right, top)


def cooldown_ms(base_seconds, tier, lanes=1):
    """A unit's cooldown: the base cooldown times the tier of the fighter placed or upgraded, divided
    by `lanes`."""
    return int(base_seconds * tier * 1000 / lanes)


def types_to_release(cooling, on_field):
    """The cooling unit types (each with its milliseconds left) with no fighter left on the field."""
    return {kind for kind in cooling if kind not in on_field}


def sale_price(value, lowest_share):
    """What a sale pays: SELL_SHARE of the gold spent on the fighter, times the lowest share of its
    health it ever had."""
    # The share comes as a float: 40 gold at 0.1 is 3, never 2.99.
    return math.floor(value * SELL_SHARE * max(0.0, min(lowest_share, 1.0)) + 0.001)


def order_of(sent):
    """A player's order for mercenaries as (unit ids, order), the order ("move", x, z) or
    ("attack", unit id), or None for a message that is not one."""
    try:
        units = [int(unit) for unit in sent["units"]]
        if "target" in sent:
            return units, ("attack", int(sent["target"]))
        x, z = float(sent["x"]), float(sent["z"])
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    return (units, ("move", x, z)) if math.isfinite(x) and math.isfinite(z) else None


def barrier_health(dps, seconds):
    """A barrier's starting health: what one lane's first wave, `dps` a second, deals to it in
    `seconds`."""
    return dps * seconds


def barrier_damage_share(first_dps, dps):
    """The share of their damage a wave's units deal to a barrier, so that every wave deals the
    first one's."""
    return first_dps / dps if dps > 0 else 1.0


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


def held_text(wave, ms):
    """The wave a Survival game reached and how long it was held, for its end screen."""
    seconds = int(ms // 1000)
    return f"WAVE {wave}\n{seconds // 60}:{seconds % 60:02d}"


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
