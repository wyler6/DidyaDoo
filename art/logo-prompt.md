# Logo prompt

The ChatGPT image prompt for `art/logo.png`, kept so the art can be
regenerated or restyled later. Same frame, colors and lighting as the
TalentOrder logo so the addons look like a set.

## Prompt

```
Create a square 1:1 logo for a World of Warcraft-style addon called "Didya Doo". In the center, show an open leather adventurer's satchel with a few supplies poking out of the top: a bundle of arrows, a loaf of bread, and a corked water flask. Pinned to the front of the satchel is a small aged parchment checklist with four short rows: the top two have gold check marks and the bottom two have red X marks, as if a few things were forgotten. Put the words "Didya Doo?" in a bold fantasy serif font in gold along the bottom, spelled exactly like that. The style should look like a hand-painted fantasy game icon with a beveled dark bronze frame, warm gold, leather and parchment colors on a deep blue-purple background, and soft rim lighting. Keep it simple and high-contrast so it still reads when shrunk to a small icon. Don't include any people, real game logos, or other text.
```

## Where to save the image

1. Paste the prompt above into ChatGPT and download the image you like.
2. Save it as **`E:\Projects\DidyaDoo\art\logo.png`** (this `art` folder, file
   name exactly `logo.png`). If ChatGPT gives you a `.webp` or `.jpg`, open it
   and "Save as" PNG, or ask Claude to convert it.
3. Run `pwsh tools/gen_icons.ps1` from `E:\Projects\DidyaDoo` (or ask Claude to)
   to make the in-game icon and the CurseForge picture listed below.
4. Run `pwsh tools/deploy.ps1`, then `/reload` in game to see the new icon in
   the AddOns list.

## Derived files

Generated from `logo.png` the same way as TalentOrder (`tools/gen_icons.ps1`).

| File | Size | Purpose |
| --- | --- | --- |
| `logo.png` | square, ~1254x1254 | source art, never shipped |
| `curseforge-logo-400.png` | 400x400 | CurseForge project avatar |
| `../Media/icon.tga` | 64x64 | in-game icon, referenced by `## IconTexture` in the .toc |
