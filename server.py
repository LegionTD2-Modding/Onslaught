"""Server scope: the local server runs the mode. Waves come on a clock, fighters hold their own
ground, unit lines cool down while they stand on the field, the barriers follow the king upgrades,
and the kings' regen heals the fighters and barriers whose ground is clear of attackers."""
from proleak import modes

from .rules import (SIDES, barrier_after_upgrade, barrier_bar, bot_king_upgrade, bot_sends, cooldown_ms,
                    corridor_area, heal, held_text, lines_to_release, partner_of, sale_price, side_lanes,
                    side_of)

SEATED = ("human", "bot", "open")


class State:
    """One game's state, made again at each start."""

    def __init__(self, game):
        options = game.options
        self.game = game
        self.kind = options["game"]
        self.map = options["map"]
        self.cooldown = options["cooldown_seconds"]
        self.barrier_start = options["barrier_life"]
        self.upgrade_share = options["upgrade_share"]
        self.mercs = options["survival_mercs"]
        self.sides = ("west",) if self.kind == "survival" else SIDES
        self.lanes = [lane for side in self.sides for lane in side_lanes(self.map, side)
                      if game.lanes[lane].kind in SEATED]
        self.barriers = self.sides if self.map == "2v2" else ()
        # The placed fighters' ids and their owners, to free a line when its last fighter dies.
        self.fighters = {}
        # Each bot's king upgrades bought, to take Regen and Attack in turn.
        self.bought = {}
        # The mercenaries that fight for their hirer in Survival, by id: the hirer's lane and where
        # the unit stood a second ago.
        self.helpers = {}
        self.bars = {}
        self.started_at = None


state = None


def setup(game):
    global state
    state = State(game)
    game.waves.interval = game.options["wave_seconds"] * 1000
    game.combat.zones = True
    game.building.sell_value = lambda player, unit, default: sale_price(default, unit.life, unit.max_life)
    game.bots.king_upgrade = bot_upgrade
    game.bots.sends = lambda player, offers: bot_sends(offers, player.mythium, state.kind, state.mercs)
    if state.kind == "survival":
        game.mercenaries.delivery = lambda player, default: modes.NO_DELIVERY
    for lane in state.lanes:
        game.lanes[lane].build_areas(areas_of(game, lane))


def areas_of(game, lane):
    """A lane's build areas: the lane itself, then the corridor (2v2) or middle (4v4) of its pair.
    The pair's first seated lane holds the shared area, open to its partner."""
    own = [modes.Area(game.region(f"Lane{lane}"))]
    partner = partner_of(lane)
    if partner in state.lanes and partner < lane:
        return own
    if state.map == "2v2":
        side = "L" if side_of(lane) == "west" else "R"
        king, gate = game.region(side + "King"), game.region(side + "BelowGate")
        shared = corridor_area((king.left, king.bottom, king.right, king.top), (gate.left, gate.bottom, gate.right, gate.top))
    else:
        first = min(lane, partner)
        shared = game.region(f"Mid{first}{first + 1}")
    return own + [modes.Area(shared, shared_with=(partner,))]


@modes.on("game.started")
def started(ev):
    game = ev.game
    for side in state.barriers:
        gate = game.gate(side)
        if gate.is_open:
            gate.close(state.barrier_start)
        else:
            gate.life = state.barrier_start
    for lane in state.lanes:
        if game.lanes[lane].kind == "bot":
            # Most of the value in the lane, the rest in the shared corridor or middle.
            game.bot(lane).areas = [(0, 0.75), (1, 0.25)]
    tell_bars(game)
    game.every(1000, lambda: second(game))


@modes.on("wave.started")
def first_wave(ev):
    if state.started_at is None:
        state.started_at = ev.game.tick


@modes.on("fighter.placed")
def cool_down(ev):
    unit = ev.game.unit(ev.unit)
    state.fighters[ev.unit] = ev.player
    ms = cooldown_ms(state.cooldown, unit.tier if unit is not None else 1)
    if ms > 0:
        ev.game.player(ev.player).cooldown(ev.type, ms)


@modes.on("fighter.upgraded")
def upgraded(ev):
    state.fighters[ev.unit] = ev.player


@modes.on("unit.died")
def died(ev):
    slot = state.fighters.pop(ev.unit, None)
    if slot is not None:
        release_lines(ev.game, slot)
    state.helpers.pop(ev.unit, None)


def release_lines(game, slot):
    """A line with no fighter left on the field places freely again."""
    player = game.player(slot)
    cooling = player.cooldowns if player is not None else {}
    if not cooling:
        return
    on_field = {u.line for u in game.units(owner=slot) if u.is_fighter}
    for line in lines_to_release(cooling, on_field):
        player.clear_cooldown(line)


@modes.on("king.upgraded")
def strengthen(ev):
    state.bought[ev.player] = state.bought.get(ev.player, 0) + 1
    if ev.side not in state.barriers:
        return
    gate = ev.game.gate(ev.side)
    life, max_life, closes = barrier_after_upgrade(gate.life or 0, gate.max_life, state.barrier_start,
                                                   state.upgrade_share, gate.is_open)
    if closes:
        gate.close(life)
        gate.max_life = max_life
    else:
        gate.max_life = max_life
        gate.life = life
    tell_bars(ev.game)


@modes.on("gate.damaged")
def barrier_hit(ev):
    tell_bars(ev.game)


@modes.on("gate.opened")
def barrier_broken(ev):
    tell_bars(ev.game)


@modes.on("mercenary.hired")
def hired(ev):
    if state.kind != "survival":
        return
    game = ev.game
    if state.mercs == "attack":
        game.send(ev.type, ev.player)
        return
    king = game.region("LKing" if side_of(ev.player) == "west" else "RKing")
    unit = game.spawn(ev.type, ev.player, king.centre[0], king.top)
    state.helpers[unit.id] = (ev.player, None)
    unit.order_route(*lane_top(game, ev.player))


def lane_top(game, lane):
    region = game.region(f"Lane{lane}")
    return region.centre[0], region.top


@modes.on("game.ended")
def ended(ev):
    if state.kind == "survival" and state.started_at is not None:
        text = held_text(ev.game.tick - state.started_at)
        for lane in state.lanes:
            ev.game.tell(lane, "held", text)


def bot_upgrade(player, offers):
    side = side_of(player.slot)
    king = state.game.king(side)
    barrier = None
    if side in state.barriers:
        gate = state.game.gate(side)
        barrier = 0.0 if gate.is_open else (gate.life or 0) / gate.max_life
    return bot_king_upgrade(offers, state.bought.get(player.slot, 0), barrier, king.life / king.max_life)


def second(game):
    """Each second: regen on clear ground, lines with nothing left on the field, the fighting
    mercenaries back to their lane once it is clear, and the barriers' bars."""
    regen = {side: game.king(side).regen for side in state.sides}
    for unit in game.units():
        if not unit.is_fighter or unit.home is None or unit.life >= unit.max_life:
            continue
        side = side_of(unit.owner)
        rate = regen.get(side)
        if rate and game.enemies_in(game.zone_of(*unit.home), side) == 0:
            unit.life = unit.life + heal(unit.life, unit.max_life, rate[0], rate[1], 1)
    for side in state.barriers:
        gate, rate = game.gate(side), regen.get(side)
        if rate and not gate.is_open and gate.life is not None and gate.life < gate.max_life \
                and not gate.attackers and game.enemies_in(f"corridor:{side}", side) == 0:
            gate.life = gate.life + heal(gate.life, gate.max_life, rate[0], rate[1], 1)
    for lane in state.lanes:
        release_lines(game, lane)
    for unit_id, (lane, was_at) in list(state.helpers.items()):
        unit = game.unit(unit_id)
        if unit is None:
            state.helpers.pop(unit_id)
            continue
        state.helpers[unit_id] = (lane, (unit.x, unit.z))
        # Standing still with no attacker to fight, away from its lane's top: it walks back there.
        x, z = lane_top(game, lane)
        if was_at == (unit.x, unit.z) and abs(unit.x - x) + abs(unit.z - z) > 2 \
                and (unit.ai_choice is None or unit.ai_choice["target"] is None):
            unit.order_route(x, z)
    tell_bars(game)


def tell_bars(game):
    """The players hear the barriers' bars when one changed."""
    bars = {}
    for side in state.barriers:
        gate = game.gate(side)
        bars[side] = barrier_bar(gate.life or 0, gate.max_life, gate.is_open)
    if bars and bars != state.bars:
        state.bars = bars
        for lane in state.lanes:
            game.tell(lane, "barriers", {side: list(bar) for side, bar in bars.items()})
