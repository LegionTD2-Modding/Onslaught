"""Client scope: the barriers under the kings' health bars and the time held on the end screen."""
from proleak import game, modes, ui


@modes.told("barriers")
def barriers_told(ev):
    for side, (share, health) in ev.data.items():
        ui.king_bar(side, share, tooltip=health)


@modes.told("held")
def held_told(ev):
    ui.end_line(ev.data)


@game.on_end
def no_bars():
    for side in ("west", "east"):
        ui.king_bar(side, None)
