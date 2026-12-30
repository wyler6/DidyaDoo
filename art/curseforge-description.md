# Didya Doo

"Did ya do?" When you walk out of a town, Didya Doo runs a short checklist and, if you missed something, shows a small popup naming it. Click **Show me** for the full checklist with the reason for each item. Made for WoW Forever.

## Features
- **Leave-town popup:** appears a moment after you walk out of a town (you are in town after using a merchant, trainer, flight master, mailbox, bank or auction house; in the six capital cities only leaving the city counts), never after a login or reload inside one. It works in combat, can play a sound and hides itself after a few seconds.
- **Checklist window:** every check with a green check, red cross or yellow question mark and a short reason. Missed items come first.
- **Minimap button:** left-click opens the checklist, right-click opens the settings, drag to move it. Hover it to see what is missed right now.
- **Per-character settings:** a mage and a hunter want different numbers, so minimums are saved for each character.
- **Lightweight:** no libraries.

## What it checks
- **Bags:** fewer than 4 free general bag slots (quivers and special bags do not count), or grey junk you can sell.
- **Train spells:** your class trainer has spells or ranks your level allows that you have not learned.
- **Food:** fewer than 20 that are right for your level (vendor tiers 1, 5, 15, 25, 35, 45; lower-level food shows as "too low-level", food above your level as "too high-level"; conjured food and water always count unless it is above your level; can be turned off in Settings).
- **Water:** same rule, fewer than 20 (mana users only).
- **Ammo:** fewer than 1000 for hunters, 200 for everyone else (only with a bow, crossbow or gun; arrows or bullets to match). Only ammo right for your level counts (vendor tiers 1, 10, 25, 40), under the same Settings option as food and water.
- **Repair:** your most damaged item is below 70%.
- **Reagents:** a reagent for a spell you know is low (mage, priest, paladin, shaman, druid, rogue, warlock).

A check that does not apply to your character is hidden. A check that cannot tell yet shows a yellow "?" and is not counted as forgotten.

**The train check needs one visit to your class trainer first.** Didya Doo reads the trainer's list once each time you open it and remembers it for that character. Until then it shows "?".

## Commands
`/didya` or `/didyadoo`
- `/didya`: open or close the checklist
- `/didya check`: run the leaving-town check now (shows the popup even if all is well)
- `/didya config`: open the settings
- `/didya minimap`: show or hide the minimap button
- `/didya debug`: show what the leaving-town check sees
- `/didya reset`: reset the window and button positions
- `/didya help`: list the commands

## Settings
Esc > Options > AddOns > Didya Doo, or the Settings button in the checklist.
- Popup: play a sound, hide after N seconds (0 = stays until closed), show a popup even when nothing is missed, show the minimap button.
- Which checks run.
- Minimums for this character: free bag slots, warn about grey junk, food, water, ammo, repair percent, and one number per reagent of your class.
