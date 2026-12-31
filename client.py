"""Client scope: the announcements, the hidden HUD parts, the barriers under the kings' health bars,
the orders for the mercenaries that fight for the player, and the wave reached and time held in place
of Victory and Defeat."""
from proleak import camera, game, modes, timers, ui, world
from proleak import input as keys

AIM_SECONDS = 0.1
# A mercenary's line on the ground: to the attacker it chose itself, the one it was ordered to attack,
# or the point it was sent to.
AIM_COLORS = {"target": "#ffcc00", "attack": "#ff4040", "move": "#40ff60"}
PREVIEW_OPACITY = 0.25

# The mercenaries the player orders, each one's order as the server last gave it and the target its own
# AI chose, the lines drawn, by ((the kind, the end), the line), and the faint ones of the orders a left
# click would give: (the order's kind, the line).
mercs = set()
aims = {}
targets = {}
lines = {}
previews = {}
# Whether right clicks ping nothing, whether the left button's last press aimed an order, given as it is
# released, and whether the aim goes on after it.
clicks = {"ours": False, "order": False, "keep": False}
# Whether the next left click orders the selected mercenaries, and those last seen selected.
aim = {"on": False, "selected": set()}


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
    for unit in [u for u in targets if u not in mercs]:
        targets.pop(unit)


@modes.told("aim")
def aim_told(ev):
    if ev.data["order"] is None:
        aims.pop(ev.data["unit"], None)
    else:
        aims[ev.data["unit"]] = tuple(ev.data["order"])


@modes.told("target")
def target_told(ev):
    if ev.data["target"] is None:
        targets.pop(ev.data["unit"], None)
    else:
        targets[ev.data["unit"]] = ev.data["target"]


# A left click orders the selected mercenaries: on an attacker, to attack it. On the ground, to go there.
# The order is given as the button comes up, since a drag draws the game's selection box.
@keys.click(button=0, pre=True)
def press(ev):
    """A click that gives an order keeps the selection, and with Shift the aim too. The game has every
    other one. Those that select aim the next order."""
    chosen = selected_mercs()
    clicks["order"] = not (ev.ctrl or ev.alt) and still_aiming(chosen) and aimed_order() is not None
    clicks["keep"] = ev.shift
    if clicks["order"]:
        ev.cancel()
        return
    mouse = camera.mouse()
    # Shift adds to the selection, whose order goes on.
    if not (ev.shift or ev.alt or mouse["over_hud"] or mouse["aiming"]):
        aim["on"] = True


@keys.click(button=1, pre=True)
def cancel(ev):
    """The first right click stops aiming, and the next lets the selected mercenaries go. The orders
    given stay."""
    mouse = camera.mouse()
    if mouse["over_hud"] or mouse["aiming"]:
        return
    chosen = selected_mercs()
    if still_aiming(chosen):
        aim["on"] = False
    elif chosen:
        world.deselect(*chosen)


@keys.release(button=0, on="unit")
def attack(ev):
    chosen = selected_mercs(ev.unit.x, ev.unit.z) if clicks["order"] and can_attack(ev.unit) else []
    if chosen:
        give(chosen, ("attack", ev.unit.id))
        order_given()


@keys.release(button=0, on="ground")
def move(ev):
    chosen = selected_mercs(ev.world_x, ev.world_z) if clicks["order"] else []
    if chosen:
        give(chosen, ("move", ev.world_x, ev.world_z))
        order_given()


def give(units, order):
    if order[0] == "attack":
        modes.tell("order", {"units": units, "target": int(order[1])})
    else:
        modes.tell("order", {"units": units, "x": float(order[1]), "z": float(order[2])})


def can_attack(unit):
    """No player owns the waves' units (Honey Bears among them, mercenaries by kind), the kings or the
    barriers."""
    return unit.is_enemy or (unit.owner is None and unit.kind in ("wave", "mercenary"))


def selected_mercs(x=None, z=None):
    """The ids of the selected mercenaries the player orders. With a point, only those that can walk there."""
    return [u.id for u in world.selected() if u.id in mercs and (x is None or u.can_reach(x, z))] if mercs else []


@timers.every(AIM_SECONDS)
def aim_lines():
    """The path of each selected mercenary. While one is selected, right clicks ping nothing."""
    chosen = selected_mercs()
    # A unit that joins its group's order has its line at once.
    aiming = still_aiming(chosen)
    if bool(chosen) != clicks["ours"]:
        clicks["ours"] = bool(chosen)
        ui.right_click_pings(not chosen)
    for unit in [u for u in lines if u not in chosen]:
        lines.pop(unit)[1].remove()
    for unit in chosen:
        order = aims.get(unit)
        if order is None:
            kind, end = "target", targets.get(unit)
        elif order[0] == "attack":
            kind, end = "attack", int(order[1])
        else:
            kind, end = "move", (float(order[1]), float(order[2]))
        # A line follows its ends: it is laid again only when the end changes. A unit walks around the
        # walls under an order, and straight at a target of its own.
        if unit in lines and lines[unit][0] != (kind, end):
            lines.pop(unit)[1].remove()
        if unit not in lines and end is not None:
            lines[unit] = ((kind, end), ui.ground_line(f"aim{unit}", unit, end, color=AIM_COLORS[kind],
                                               avoid_walls=order is not None))
    preview(chosen if aiming else [])


def preview(chosen):
    """The path each selected mercenary would walk if the player left-clicked now, in the order's
    colour but faint. None shows where a click would give no order."""
    kind = aimed_order() if chosen else None
    for unit in [u for u in previews if u not in chosen or previews[u][0] != kind]:
        previews.pop(unit)[1].remove()
    if kind is None:
        return
    for unit in chosen:
        if unit not in previews:
            previews[unit] = (kind, ui.ground_line(f"preview{unit}", unit, "mouse", color=AIM_COLORS[kind],
                                                   opacity=PREVIEW_OPACITY, avoid_walls=True))


def still_aiming(chosen):
    """Whether a left click would order the selected mercenaries. An order or a right click ends it, and
    it starts again once another one is selected. One added to a group under an order joins it."""
    added = [unit for unit in chosen if unit not in aim["selected"]]
    if added and not aim["on"]:
        aim["on"] = not join(added, {aims.get(unit) for unit in chosen if unit not in added})
    aim["selected"] = set(chosen)
    return aim["on"] and bool(chosen)


def join(added, orders):
    """Gives the mercenaries added to a group its order. False without one order they can all follow."""
    order = orders.pop() if len(orders) == 1 else None
    if order is None:
        return False
    if order[0] == "attack":
        target = world.unit(int(order[1]))
        point = (target.x, target.z) if target is not None else None
    else:
        point = (float(order[1]), float(order[2]))
    if point is None or not set(added) <= set(selected_mercs(*point)):
        return False
    give(added, order)
    return True


def order_given():
    aim["on"] = clicks["keep"]


def aimed_order():
    """The order a left click would give where the mouse is: "attack", "move" or None."""
    mouse = camera.mouse()
    if mouse["over_hud"] or mouse["aiming"]:
        return None
    if mouse["unit"] is not None:
        return "attack" if can_attack(mouse["unit"]) else None
    return "move" if mouse["map"] is not None else None


@game.on_end
def no_orders():
    mercs.clear()
    aims.clear()
    targets.clear()
    aim_lines()


@game.on_end
def no_bars():
    for side in ("west", "east"):
        ui.king_bar(side, None)
