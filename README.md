# Onslaught

Defend your king against waves on a timer in this game mode for [ProLeak](https://github.com/LegionTD2-Modding/ProLeak).

A wave spawns every few seconds, whatever is still alive, and your income is paid with it. There is no build phase: place fighters at any time, as long as you have the gold.

- Fighters fight from where you place them and never come back once they die. 
- You can sell fighters at any time, one or several at once. Each sale pays 75% of all the gold spent on the fighter (upgrades included), multiplied by the lowest health it has ever had. A fighter that once dropped to 10% health sells for 10% of that price, even after it heals. The Sell tooltip shows the exact price. You cannot sell mercenaries.
- Each unit cools down after you place it: 10 seconds per tier by default, so you wait 60 seconds before placing the same tier 6 fighter again. Upgrades have their own cooldown of the same length: after an upgrade, you can place the base unit again, but you must wait before upgrading another fighter the same way. The bottom bar grays out cooling buttons and shows the seconds left in a ring. A cooldown ends early when none of that unit is left on the field.
- Units have no cooldown before the first wave, so you can place as many of the same unit as you can afford. When the first wave starts, each unit you have on the field cools down once, however many of it you placed.
- The **Change legion** button replaces Reroll on the bottom bar. It opens the legion menu while the waves continue. The change costs 50 gold, paid when you pick another legion. Your fighters stay on the field, and the cooldowns of units that leave your build bar end. Picking your current legion again is free and changes nothing.
- Mastermind gives you six random fighters at once, with no playstyle. Pick it again in the legion menu to draw six new ones for 50 gold.
- Each fighter belongs to the area where it was placed. Attackers that have left a lane ignore fighters placed there later, and fighters walk back to their spot once no attacker is left in their area.
- A leak notice shows when a wave has left a lane and at least one attacker got past it. After a leak, the lane shows its next one only once a fighter has been placed there again. Cleared lanes show no notice.
- You build in your lane and in a shared area with your partner: the corridor in front of your king on the 2v2 map, or the middle on the 4v4 map.
- A fighter placed among attackers draws them back to it at once. Attackers that move on out of its area are left alone.
- On the 2v2 map, a barrier blocks each corridor. Attackers must break it to reach the corridor. While it stands, ranged fighters in the corridor can attack through it, and melee fighters cannot. Its defense type is Immaterial, so every attack type deals normal damage to it. Each king upgrade adds 20% of the barrier's starting health to its health and maximum, and closes a broken barrier again. The gold bar under each king's health bar shows the barrier's health. Hover over it for the exact numbers.
- A new barrier holds one lane's whole wave for 10 seconds by default, or 5 seconds when the waves of both lanes attack it together. It lasts as long against every wave: attackers of later waves deal a smaller share of their damage to it. Their damage to fighters and kings stays the same.
- Select any fighter on your side to cast a spell on it: full health for 50 gold, or full mana for 25 gold. The spells appear on the bottom bar, next to the fighter's upgrades and Sell button.
- King Regen also heals your fighters and your barrier at the same rate. Fighters heal while no attacker is in their area, and the barrier heals while nothing attacks it and no attacker is past it.

Choose the game before you start:

- **Versus**: the last king standing wins. Play against bots, or invite friends to your ProLeak lobby to replace them.
- **Survival**: your side holds out alone. The end screen shows the wave you reached and how long you held instead of Victory or Defeat. Your mercenaries either attack your own lane, or leave your king and fight the waves for you. Mercenaries that fight for you walk through your barrier, and you can control them: select them, then left-click an attacker to attack it (red line) or the ground to move there (green line). A faint line shows the path they would take before you click. To give another order, click a mercenary again, or hold Shift while you left-click to give several in a row. A mercenary you add to the group with Shift joins the order the group already has. Right-click to stop aiming, then right-click again to deselect them. Once the attacker is dead or the spot is reached, they pick their own targets again (yellow line). They then guard the last spot you sent them to.

The settings window also sets the map (2v2 or 4v4), the time between waves, the cooldown per tier, the barrier time (0 removes the barriers), and the barrier's growth per king upgrade. Four more settings apply to every player in the game:

- **Economy**: from x1 to x4. At x3, each worker you buy counts as three, and each kill pays three times its gold. It applies to bots too.
- **Lanes per player**: each player defends up to 2 lanes on the 2v2 map and up to 4 on the 4v4 map, while their side has enough lanes for everyone. Starting gold, mythium, income, workers and supply are multiplied by the number of lanes. To play alone on the whole 2v2 side, set it to 2: both lanes are yours, with no bot beside you. Bots always defend one lane.
- **Shorter cooldowns with several lanes**: enabled by default. It divides your cooldowns by the number of lanes you defend: half with 2 lanes, a quarter with 4.
- **Build on your whole side**: players can place fighters in every lane, corridor and middle of their side, to help their teammates.

To play, select **Onslaught** from the Solo & Co-op cards on the **ProLeak modes** screen.
