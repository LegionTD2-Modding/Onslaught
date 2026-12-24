"""Client scope: the announcements, the hidden HUD parts, the barriers under the kings' health bars,
the orders for the mercenaries that fight for the player, and the wave reached and time held in place
of Victory and Defeat."""
from proleak import game, modes, timers, ui, world
from proleak import input as keys

AIM_SECONDS = 0.1
# A mercenary's line on the ground: to the attacker it chose itself, the one it was ordered to attack,
# or the point it was sent to.
AIM_COLORS = {"target": "#ffcc00", "attack": "#ff4040", "move": "#40ff60"}

# The mercenaries the player orders, each one's order as the server last gave it, and the lines drawn.
mercs = set()
aims = {}
lines = {}
clicks = {"ours": False}


@modes.told("hide")
def hide_told(ev):
    ui.hide_hud(*ev.data)


@modes.told("wave")
def wave_told(ev):
    ui.announce(f"WAVE {ev.data} INCOMING", look="battle", seconds=3)


@modes.told("barriers")
def barriers_told(ev):
    for side, (share, health) in ev.data.items():
        ui.king_bar(side, share, tooltip=health)


@modes.told("held")
def held_told(ev):
    ui.end_banner(ev.data, file="time.png")


@modes.told("mercs")
def mercs_told(ev):
    mercs.clear()
    mercs.update(ev.data)
    for unit in [u for u in aims if u not in mercs]:
        aims.pop(unit)


@modes.told("aim")
def aim_told(ev):
    if ev.data["order"] is None:
        aims.pop(ev.data["unit"], None)
    else:
        aims[ev.data["unit"]] = tuple(ev.data["order"])


# A right click orders the selected mercenaries: on an attacker, to attack it. On the ground, to go there.
@keys.click(button=1, on="unit")
def attack(ev):
    chosen = selected_mercs()
    if chosen:
        modes.tell("order", {"units": chosen, "target": ev.unit.id})


@keys.click(button=1, on="ground")
def move(ev):
    chosen = selected_mercs()
    if chosen:
        modes.tell("order", {"units": chosen, "x": ev.world_x, "z": ev.world_z})


def selected_mercs():
    return [u.id for u in world.selected() if u.id in mercs] if mercs else []


@timers.every(AIM_SECONDS)
def aim_lines():
    """A line from each selected mercenary to where it goes. While one is selected, right clicks are
    orders, never pings."""
    chosen = selected_mercs()
    if bool(chosen) != clicks["ours"]:
        clicks["ours"] = bool(chosen)
        ui.right_click_pings(not chosen)
    for unit in [u for u in lines if u not in chosen]:
        lines.pop(unit)[1].remove()
    for unit in chosen:
        order = aims.get(unit)
        if order is None:
            kind, end = "target", "target"
        elif order[0] == "attack":
            kind, end = "attack", int(order[1])
        else:
            kind, end = "move", (float(order[1]), float(order[2]))
        # A line follows its ends: it is laid again only when the end changes.
        if unit not in lines or lines[unit][0] != end:
            lines[unit] = (end, ui.ground_line(f"aim{unit}", unit, end, color=AIM_COLORS[kind]))


@game.on_end
def no_orders():
    mercs.clear()
    aims.clear()
    aim_lines()


@game.on_end
def no_bars():
    for side in ("west", "east"):
        ui.king_bar(side, None)
