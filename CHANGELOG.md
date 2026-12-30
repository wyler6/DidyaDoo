# Changelog

## 0.3.1

- Fixed: conjured food and water always count, whatever your level (it used to show as too low-level). Only conjured items above your level, which you can't use yet, are left out.

## 0.3.0

- Ammo now follows the same level rule as food and water (vendor tiers 1, 10, 25, 40). Lower-level ammo shows as 'too low-level'.
- Fixed: food, water or ammo you are not high enough level to use no longer counts; it shows as 'too high-level'.
- The setting is now 'Only count food, water and ammo for my level'.

## 0.2.0

- Food and water only count when they're right for your level (the vendor tier at or below your level: 1, 5, 15, 25, 35, 45). Lower-level ones are shown as 'too low-level'. Turn it off in Settings with 'Only count food and water for my level'.

## 0.1.1

- Fixed: the train check listed spells you already know (Forever reports a trainer line's status in a different place). Visit your class trainer once after updating so the list is read again.

## 0.1.0

- First version. When you walk out of a town (you are in town after using a merchant, trainer, flight master, mailbox, bank or auction house; in the six capital cities only leaving the city counts), Didya Doo checks bags (free slots and grey junk), unlearned class spells, food, water, ammo, durability and class reagents, and shows a small popup naming what you forgot.
- `/didya` opens the full checklist; `/didya check`, `/didya config`, `/didya reset`, `/didya help`, and `/didya debug` to show what the leaving-town check sees.
- Minimap button (no libraries): left-click the checklist, right-click settings, drag to move, tooltip with what is missed. `/didya minimap` shows or hides it.
- Settings panel under Esc > Options > AddOns > Didya Doo. Thresholds are saved per character.
