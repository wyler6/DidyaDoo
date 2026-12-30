# Didya Doo

"Did ya do?" Reminds you what you forgot to do in town. When you walk out of a town, Didya Doo runs a short checklist and, if something was missed, shows a small popup. Click **Show me** for the full checklist with the reason for each item.

For WoW Forever (Classic Era with the modern UI).

## What it checks

| Check | Missed when |
|---|---|
| Bags | Fewer free general-purpose bag slots than your minimum (quivers and special bags do not count), or you carry grey junk that can be sold |
| Train spells | Your class trainer has spells or ranks your level allows that you have not learned |
| Food | Fewer food items than your minimum. Only food right for your level counts (vendor tiers 1, 5, 15, 25, 35, 45); lower-level food is shown as "too low-level" and food above your level as "too high-level". Conjured food and water always count unless it is above your level. Turn this off in Settings |
| Water | Same as food, for drinks (mana users only) |
| Ammo | Fewer arrows or bullets than your minimum: 1000 for hunters, 200 for everyone else (only with a bow, crossbow or gun). Only ammo right for your level counts (vendor tiers 1, 10, 25, 40); lower or higher level ammo is shown as "too low-level" or "too high-level". Same Settings option as food |
| Repair | Your most damaged item is below your repair percent |
| Reagents | A reagent for a spell you know is below its minimum (mage, priest, paladin, shaman, druid, rogue, warlock) |

A check that does not apply to your character (ammo for a mage, water for a warrior) is hidden. A check that cannot tell yet shows a yellow "?" and is not counted as forgotten.

**The train check needs one visit to your class trainer first.** Didya Doo reads the trainer's list once each time you open it and remembers it for that character. Weapon masters and pet trainers are ignored. Until then the check shows "?". Visit the trainer again after you level up to refresh the list; it also refreshes every time you open the trainer.

## Minimap button

A round button on the minimap edge. Left-click opens the checklist, right-click opens the settings, drag moves it around the minimap. Hover it to see what is missed right now (red), what cannot be told yet (yellow), or "All set." Hide or show it with `/didya minimap` or in the settings.

## Commands

- `/didya` open or close the checklist window
- `/didya check` run the leaving-town check now (shows the popup even if all is well)
- `/didya config` open the settings
- `/didya reset` reset the window and minimap button positions
- `/didya minimap` show or hide the minimap button
- `/didya debug` turn on or off chat messages that show what the leaving-town check sees
- `/didya help` list the commands

`/didyadoo` works too.

## Settings

Esc > Options > AddOns > Didya Doo, or the Settings button in the checklist.

- Popup: play a sound, hide after N seconds (0 = stays until closed), show a popup even when nothing is missed.
- Which checks run.
- Minimums, saved per character: free bag slots, warn about grey junk, food, water, ammo, repair percent, and one number per reagent of your class.

## Notes

- You are "in town" after you use a merchant, trainer, flight master, mailbox, bank or auction house. The check runs when you walk out of that town's area (or change zone). In the six capital cities only leaving the city counts.
- The popup only appears after you have been out of town for a moment, and at most once a minute. It does not appear after logging in or reloading inside a town.
- Reagent item and spell IDs in `Data.lua` are Classic Era values. If one is wrong on your client, edit the table there.
