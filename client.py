"""Client scope: the announcements, the barriers under the kings' health bars and the time held in
place of Victory and Defeat."""
from proleak import game, modes, ui


@modes.told("started")
def started_told(ev):
    """The mode's announcements stand in for the game's Fight and Build."""
    ui.hide_hud("announcements")


@modes.told("wave")
def wave_told(ev):
    # Again for a player who joined the game late.
    ui.hide_hud("announcements")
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
