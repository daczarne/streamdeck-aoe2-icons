# Testing the packs

- [When to run these checks](#when-to-run-these-checks)
- [Setup](#setup)
- [Checks](#checks)

`uv run python -m aoe2_icons.check_packs` checks that every pack is complete: every icon listed in `icons.json`, present and sized as Elgato asks, an animated one with its still next to it, and the manifest's required members set, at the repository's version. CI also rebuilds the packs, to check that the committed icons are what the code draws from the game's images. The checks below cover what they take for granted: that Stream Deck loads a pack from the repository, and that its Icon Library shows and finds the icons, and that they read well on a key. How Stream Deck loads and shows a pack is described in [`icon_packs.md`][icon-packs].

## When to run these checks

- After a change to a pack: its icons, how `aoe2_icons/build.py` draws them, or its `manifest.json`. Run them for that pack: checks 5 and 6 are the emblems', and 7 and 8 the units'.
- After the game's images are imported again, for the packs built from the images that changed, such as a new civilization's emblem.
- After a Stream Deck update.

## Setup

Build the packs and link them into Stream Deck:

```shell
uv run python -m aoe2_icons.build
uv run python -m aoe2_icons.link
```

The first time a pack is linked, quit and reopen Stream Deck: it only finds a new pack when it starts. After that, a change shows the next time the Icon Library is opened. Open the Icon Library from any key's image menu (the down chevron, then **Open Stream Deck Icon Library**).

## Checks

1. **The pack is listed.** The Icon Library lists the pack by its `Name` (such as "AoE2 Civ Emblems" or "AoE2 Unique Units"), with its own icon, the Britons' emblem or unit, and the number of icons in its `icons.json`.
2. **Every icon shows, in order.** Expand the pack: its icons show in the order of `icons.json`, which follows the rules in "The packs" of [the contributing guide][contributing]. The emblems go by civilization, alphabetically, then big before small, then in color, grayscale, warm gray and red gray, and the units by civilization, then left before right, then big before small. Hovering over an icon shows its name, such as "Britons (big - color)" or "Britons (left - big)", and the pack's name, and plays a unit.
3. **Search finds the icons.** Searching for a civilization's name finds its icons, and so does searching for one of their tags. Searching for "aoe2" finds every icon in the pack.
4. **An icon works on a key.** Assign one of the pack's icons to a key: the key shows it on the Deck, with the same colors as in the library, on the key's own background, since the icons have none.
5. **The sizes read as they should.** Assign a civilization's big and small icons to two keys side by side: the big one fills its key, with no part of the emblem cut off, and the small one keeps clear of the key's edges, which stay undistorted seen from an angle.
6. **The grays read as the same emblem.** Assign a civilization's icons in color, grayscale, warm gray and red gray to four keys side by side: each gray shows the same emblem, in grays only. For each civilization, at least one gray keeps its motif readable on the key's black: check the Britons' lions in the grayscale, and the Koreans' red and blue in the red gray.
7. **A unit plays on its key.** Assign a unit's icon to a key: it plays on the Deck, looping, at the game's pace, and its background stays the key's in every frame, with no flash between frames.
8. **A unit sits centered, without a shadow.** Assign a unit's big and small icons to two keys side by side: each is centered on its key, with no dark specks under it, and its own dark edges are whole, such as the legs of the Cumans' horse. The Shu's unit, whose shadow is long, shows it best.

[contributing]: ../contributing.md
[icon-packs]: ../icon_packs.md
