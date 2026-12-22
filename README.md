# Onslaught

Defend your king against waves on a timer in this game mode for [ProLeak](https://github.com/LegionTD2-Modding/ProLeak).

A wave spawns every few seconds, whatever is still alive, and your income is paid with it. There is no build phase: place fighters at any time, as long as you have the gold.

- Fighters fight from where you place them and never come back once they die. Selling a fighter pays its value times its share of health left.
- Each unit line cools down while at least one of its fighters stands on the field: 10 seconds per tier by default, so a tier 6 fighter blocks its line for 60 seconds. The build bar grays out cooling buttons and shows the seconds left in a ring. A line with no fighter left places freely, and an upgrade is possible once its line has cooled down.
- Each fighter belongs to the area where it was placed. Attackers that have left a lane ignore fighters placed there later, and fighters walk back to their spot once no attacker is left in their area.
- A leak notice shows when a wave has left a lane and at least one attacker got past it. After a leak, the lane shows its next one only once a fighter has been placed there again. Cleared lanes show no notice.
- You build in your lane and in a shared area with your partner: the corridor in front of your king on the 2v2 map, or the middle on the 4v4 map.
- A fighter placed among attackers draws them back to it at once. Attackers that move on out of its area are left alone.
- On the 2v2 map, a barrier blocks each corridor. Attackers must break it to reach the corridor, and fighters in the corridor cannot attack while it stands. Each king upgrade adds 20% of the barrier's starting health to its health and maximum, and closes a broken barrier again. The gold bar under each king's health bar shows the barrier's health. Hover over it for the exact numbers.
- Select any fighter on your side to cast a spell on it: full health for 50 gold, or full mana for 25 gold. The spells appear on the bottom bar, next to the fighter's upgrades and Sell button.
- King Regen also heals your fighters and your barrier at the same rate. Fighters heal while no attacker is in their area, and the barrier heals while nothing attacks it and no attacker is past it.

Choose the game before you start:

- **Versus**: the last king standing wins. Play against bots, or invite friends to your ProLeak lobby to replace them.
- **Survival**: your side holds out alone. The end screen shows the wave you reached and how long you held instead of Victory or Defeat. Your mercenaries either attack your own lane, or leave your king and fight the waves for you.

The settings window also sets the map (2v2 or 4v4), the time between waves, the cooldown per tier, and the barrier's health and growth per king upgrade. Three more settings apply to every player in the game:

- **Economy**: from x1 to x4. At x3, each worker you buy counts as three, and each kill pays three times its gold. It applies to bots too.
- **Lanes per player**: each player defends up to 2 lanes on the 2v2 map and up to 4 on the 4v4 map, while their side has enough lanes for everyone. Starting gold, mythium, income, workers and supply are multiplied by the number of lanes, and cooldowns are divided by it. To play alone on the whole 2v2 side, set it to 2: both lanes are yours, with no bot beside you. Bots always defend one lane.
- **Build on your whole side**: players can place fighters in every lane, corridor and middle of their side, to help their teammates.

To play, select **Onslaught** from the Solo & Co-op cards on the **ProLeak modes** screen.
