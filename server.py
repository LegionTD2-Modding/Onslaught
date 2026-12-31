"""Server scope: the local server runs the mode. Waves come on a clock, fighters hold their own
ground, and from the first wave on each unit type cools down while it stands on the field. Every wave
wears the barriers down at the same rate, king upgrades strengthen them, and the kings' regen heals the
fighters and barriers whose ground is clear of attackers."""
from proleak import modes

from .rules import (HEALTH_GOLD, LEGION_GOLD, MANA_GOLD, SELL_TEXT, SIDES, barrier_after_upgrade, barrier_bar,
                    barrier_damage_share, barrier_health, bot_king_upgrade, bot_sends,
                    cooldown_ms, corridor_area, extra_lanes, heal, held_text, order_of, partner_of,
                    sale_price, side_lanes, side_of, types_to_release)

PLAYERS = ("human", "open")
SEATED = PLAYERS + ("bot",)


class State:
    """One game's state, made again at each start."""

    def __init__(self, game):
        options = game.options
        self.game = game
        self.kind = options["game"]
        self.map = options["map"]
        self.cooldown = options["cooldown_seconds"]
        self.lanes_cooldown = options["lanes_cooldown"]
        self.barrier_seconds = options["barrier_seconds"]
        self.upgrade_share = options["upgrade_share"]
        self.economy = int(options["economy"])
        self.mercs = options["survival_mercs"]
        self.sides = ("west",) if self.kind == "survival" else SIDES
        self.lanes = [lane for side in self.sides for lane in side_lanes(self.map, side)
                      if game.lanes[lane].kind in SEATED]
        # The lanes a player defends on top of their own, each with that player's lane.
        self.extra = {}
        for side in self.sides:
            lanes = side_lanes(self.map, side)
            taken = [lane for lane in lanes if lane in self.lanes]
            players = [lane for lane in taken if game.lanes[lane].kind in PLAYERS]
            self.extra.update(extra_lanes(lanes, players, len(taken), options["lanes_each"]))
        self.anywhere = options["build_anywhere"]
        self.areas = {}
        # The area each pair of lanes shares, by the pair's first lane.
        self.pairs = {}
        self.barriers = self.sides if self.map == "2v2" and self.barrier_seconds > 0 else ()
        self.barrier_start = barrier_health(game.waves.dps(1), self.barrier_seconds)
        # The placed fighters' ids and their owners, to end a type's cooldown when its last fighter is gone.
        self.fighters = {}
        # Each bot's king upgrades bought, to take Regen and Attack in turn.
        self.bought = {}
        # The mercenaries that fight for their hirer in Survival, by id: the hirer's lane and where
        # the unit stood a second ago.
        self.helpers = {}
        # Where the player last sent each of them (it returns there), and the order each follows now.
        self.posts = {}
        self.orders = {}
        self.bars = {}
        self.started_at = None
        # The last wave spawned.
        self.wave = 0

    def lanes_of(self, player):
        """How many lanes a player defends."""
        return 1 + sum(owner == player for owner in self.extra.values())


state = None


def setup(game):
    global state
    state = State(game)
    game.waves.interval = game.options["wave_seconds"] * 1000
    game.combat.zones = True
    game.legion_change = LEGION_GOLD
    game.notices.clears = lambda lane: False
    game.building.sell_value = lambda player, unit, default: sale_price(unit.value, unit.lowest_life_share)
    game.building.sell_text = SELL_TEXT
    game.bots.king_upgrade = bot_upgrade
    game.bots.sends = lambda player, offers: bot_sends(offers, player.mythium, state.kind, state.mercs)
    if state.economy > 1:
        game.economy.workers = lambda player, default: default * state.economy
        game.economy.bounty = lambda dead, killer, default: default * state.economy
    sell_spells(game)
    if state.barriers:
        game.gates.damage_share = lambda wave: barrier_damage_share(game.waves.dps(1), game.waves.dps(wave))
    elif state.map == "2v2":
        game.gates.enabled = False
    if state.kind == "survival":
        game.mercenaries.delivery = lambda player, default: modes.NO_DELIVERY
        game.notices.versus = lambda: False
    for lane, player in state.extra.items():
        game.lanes[lane].idle(held_by=player)
    for lane in sorted(state.lanes + list(state.extra)):
        state.areas[lane] = areas_of(game, lane)
        game.lanes[lane].build_areas(state.areas[lane])


def sell_spells(game):
    game.unit_spell("health", fill_health, title="Full health", text="Restores all health of the selected fighter.",
                    image="icons/Stimpack.png", gold=HEALTH_GOLD, ready=lambda player, unit: unit.life < unit.max_life)
    game.unit_spell("mana", fill_mana, title="Full mana", text="Restores all mana of the selected fighter.",
                    image="icons/Booster.png", gold=MANA_GOLD, ready=lambda player, unit: unit.mana < unit.max_mana)


def fill_health(player, unit):
    unit.life = unit.max_life


def fill_mana(player, unit):
    unit.mana = unit.max_mana


def areas_of(game, lane):
    """A lane's build areas: the lane itself, then the corridor (2v2) or middle (4v4) of its pair,
    held by the pair's first lane in play. Each is open to the players who defend it, or to their
    whole side with `build_anywhere`."""
    first = min(lane, partner_of(lane))
    owners = {each: state.extra.get(each, each) for each in (first, first + 1)
              if each in state.lanes or each in state.extra}
    areas = [modes.Area(game.region(f"Lane{lane}"), shared_with=open_to(lane, [owners[lane]]))]
    if lane != min(owners):
        return areas
    if state.map == "2v2":
        shared = corridor_area(game.region(("L" if side_of(lane) == "west" else "R") + "CorridorTop"))
    else:
        shared = game.region(f"Mid{first}{first + 1}")
    state.pairs[first] = modes.Area(shared, shared_with=open_to(lane, owners.values()))
    return areas + [state.pairs[first]]


def open_to(lane, players):
    """The players an area of `lane` is open to, besides the lane's own."""
    if state.anywhere:
        players = [each for each in state.lanes if side_of(each) == side_of(lane)]
    return tuple(sorted(set(players) - {lane}))


def bot_areas(lane):
    """Most of a bot's value in its lane, the rest in the corridor or middle its pair shares. A bot
    counts its lane's areas first, then those the other lanes share with it."""
    open_areas = state.areas[lane] + [area for other in sorted(state.areas) if other != lane
                                      for area in state.areas[other] if lane in area.shared_with]
    return [(0, 0.75), (open_areas.index(state.pairs[min(lane, partner_of(lane))]), 0.25)]


@modes.on("game.started")
def started(ev):
    game = ev.game
    for side in state.barriers:
        gate = game.gate(side)
        gate.armor = "immaterial"
        if gate.is_open:
            gate.close(state.barrier_start)
        else:
            gate.life = state.barrier_start
    for lane in state.lanes:
        if game.lanes[lane].kind == "bot":
            game.bot(lane).areas = bot_areas(lane)
        game.tell(lane, "hide", hidden_parts())
    for lane in set(state.extra.values()):
        supply_lanes(game.player(lane), state.lanes_of(lane))
    tell_bars(game)
    game.every(1000, lambda: second(game))


def hidden_parts():
    """The game's HUD parts out of place in the mode: its Fight and Build announcements, and in
    Survival the king no one plays for."""
    return ["announcements"] + (["east_king"] if state.kind == "survival" else [])


def supply_lanes(player, lanes):
    """A player of several lanes starts with as much for each of them. What the waves pay then
    follows, since each lane has its own."""
    player.gold *= lanes
    player.mythium *= lanes
    player.income *= lanes
    player.workers *= lanes
    player.supply_cap *= lanes


@modes.on("wave.started")
def wave_started(ev):
    if state.started_at is None:
        state.started_at = ev.game.tick
        cool_down_placed(ev.game)
    state.wave = ev.wave
    for lane in state.lanes:
        # Again for a player who joined the game late.
        ev.game.tell(lane, "hide", hidden_parts())
        ev.game.tell(lane, "wave", ev.wave)
        if state.helpers:
            tell_mercs(ev.game, lane)


@modes.on("fighter.placed")
@modes.on("fighter.upgraded")
def cool_down(ev):
    """The type placed or upgraded into cools down on its own. An upgrade may leave none of the type
    it came from on the field. Nothing cools down before the first wave."""
    state.fighters[ev.unit.id] = ev.player
    if state.started_at is None:
        return
    start_cooldown(ev.game, ev.player, ev.type, ev.unit.tier)
    release_types(ev.game, ev.player)


def start_cooldown(game, slot, kind, tier):
    lanes = state.lanes_of(slot) if state.lanes_cooldown else 1
    ms = cooldown_ms(state.cooldown, tier, lanes)
    if ms > 0:
        game.player(slot).cooldown(kind, ms, line=False)


def cool_down_placed(game):
    """The first wave starts one cooldown for each type its players have on the field."""
    for slot in sorted(set(state.fighters.values())):
        for kind, tier in {unit.type: unit.tier for unit in fighters_of(game, slot)}.items():
            start_cooldown(game, slot, kind, tier)


@modes.on("unit.died")
def died(ev):
    slot = state.fighters.pop(ev.unit.id, None)
    if slot is not None:
        release_types(ev.game, slot)
    drop_helper(ev.game, ev.unit.id)


def release_types(game, slot):
    """A type with no fighter left on the field places freely again."""
    player = game.player(slot)
    cooling = player.cooldowns if player is not None else {}
    if not cooling:
        return
    for kind in types_to_release(cooling, {unit.type for unit in fighters_of(game, slot)}):
        player.clear_cooldown(kind, line=False)


def fighters_of(game, slot):
    """A player's placed fighters still on the field. They are found by id: a fighter just placed is
    known by its id before game.units lists it."""
    on_field = []
    for unit_id in [unit_id for unit_id, owner in state.fighters.items() if owner == slot]:
        unit = game.unit(unit_id)
        if unit is not None and unit.is_fighter and unit.owner == slot:
            on_field.append(unit)
        else:
            state.fighters.pop(unit_id)
    return on_field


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
    tell_mercs(game, ev.player)


def lane_top(game, lane):
    region = game.region(f"Lane{lane}")
    return region.centre[0], region.top


def tell_mercs(game, lane):
    """The player hears which mercenaries are theirs to order."""
    game.tell(lane, "mercs", [unit_id for unit_id, (owner, _) in state.helpers.items() if owner == lane])


def drop_helper(game, unit_id):
    state.posts.pop(unit_id, None)
    state.orders.pop(unit_id, None)
    helper = state.helpers.pop(unit_id, None)
    if helper is not None:
        tell_mercs(game, helper[0])


@modes.heard("order")
def ordered(ev):
    """A player sends the mercenaries they selected to a point, or at an attacker. Only the ones
    fighting for that player obey."""
    parsed = order_of(ev.data)
    if parsed is None:
        return
    unit_ids, order = parsed
    lane = ev.sender.slot
    target = ev.game.unit(order[1]) if order[0] == "attack" else None
    for unit_id in unit_ids:
        unit = ev.game.unit(unit_id) if state.helpers.get(unit_id, (None,))[0] == lane else None
        if unit is None:
            continue
        if order[0] == "move":
            unit.order_move(order[1], order[2], release=True, avoid_walls=True)
        elif target is not None and unit.is_enemy_of(target):
            unit.order_attack(target, release=True, avoid_walls=True)
        else:
            continue
        state.orders[unit_id] = order
        ev.game.tell(lane, "aim", {"unit": unit_id, "order": list(order)})


@modes.on("unit.targeted")
def targeted(ev):
    """The client's line to the target a mercenary chose itself."""
    helper = state.helpers.get(ev.unit.id)
    if helper is not None:
        ev.game.tell(helper[0], "target", {"unit": ev.unit.id, "target": None if ev.target is None else ev.target.id})


@modes.on("unit.order_done")
def order_done(ev):
    """The mercenary picks its own targets again: around the point it was sent to, or on its way back
    to its post once the attacker it was sent at is dead."""
    order = state.orders.pop(ev.unit.id, None)
    if order is None:
        return
    if order[0] == "move":
        # Where it stands: a point inside a wall leaves it beside the wall.
        state.posts[ev.unit.id] = (ev.unit.x, ev.unit.z)
    ev.game.tell(state.helpers[ev.unit.id][0], "aim", {"unit": ev.unit.id, "order": None})


@modes.on("game.ended")
def ended(ev):
    if state.kind == "survival" and state.started_at is not None:
        text = held_text(state.wave, ev.game.tick - state.started_at)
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
    """Each second: regen on clear ground, cooldowns of types with nothing left on the field, the fighting
    mercenaries back to their post once it is clear, and the barriers' bars."""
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
        release_types(game, lane)
    for unit_id, (lane, was_at) in list(state.helpers.items()):
        unit = game.unit(unit_id)
        if unit is None:
            drop_helper(game, unit_id)
            continue
        state.helpers[unit_id] = (lane, (unit.x, unit.z))
        # Standing still with no attacker to fight, away from its post (its lane's top, or where its
        # player last sent it): it walks back there.
        post = state.posts.get(unit_id)
        x, z = post or lane_top(game, lane)
        if unit_id not in state.orders and was_at == (unit.x, unit.z) and abs(unit.x - x) + abs(unit.z - z) > 2 \
                and (unit.ai_choice is None or unit.ai_choice["target"] is None):
            if post is None:
                unit.order_route(x, z)
            else:
                unit.order_move(x, z, avoid_walls=True)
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
