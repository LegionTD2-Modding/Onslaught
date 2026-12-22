"""Client scope: the announcements, the hidden HUD parts, the barriers under the kings' health bars,
and the wave reached and time held in place of Victory and Defeat."""
from proleak import game, modes, ui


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


@game.on_end
def no_bars():
    for side in ("west", "east"):
        ui.king_bar(side, None)
