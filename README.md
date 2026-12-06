# Stream Deck AoE2 icons

> [!NOTE]
> Age of Empires II: Definitive Edition © Microsoft Corporation. Stream Deck AoE2 icons was created under Microsoft's "[Game Content Usage Rules][rules]" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft.

Icon packs for Elgato Stream Deck from Age of Empires II: Definitive Edition, built in Python from the game's images: the civilizations' emblems, and their unique castle units, animated.

Not an official Elgato or Microsoft product.

- [Installing](#installing)
- [Working on the packs](#working-on-the-packs)
- [Packaging](#packaging)
- [License](#license)

## Installing

1. Download the file of each pack you want, such as `com.daczarne.aoe2-civ-emblems.streamDeckIconPack`, from [the latest release][latest-release].
2. Open it: Stream Deck asks to confirm, installs the pack, and its icons appear in the Icon Library.

A newer release installs the same way, over the pack installed. To remove a pack, uninstall it from the Icon Library, with the trash can next to its name. Stream Deck won't install an older release over a newer one, so going back to one takes uninstalling the pack first, then opening the older file. A key keeps a copy of the icon it was given, so updating or removing a pack doesn't change the keys that already use its icons.

## Working on the packs

The repository is worked on with the Python and uv versions it pins: Python in `.python-version`, and uv in `pyproject.toml`'s `required-version`. With uv installed, install that Python, then the environment from the lockfile:

```shell
uv python install
uv sync --locked
```

The environment holds the development tools, at the versions the lockfile pins, and every command runs in it through `uv run`:

```shell
uv run yamllint -c .yamllint.yaml .       # lint the YAML
uv run ruff check .                       # lint the Python
uv run ty check                           # check the Python's types
uv run python -m aoe2_icons.check         # check the game's images against their record
uv run python -m aoe2_icons.check_packs   # check every pack: manifest complete, every icon listed, sized and present
uv run python -m aoe2_icons.build --check # check the committed packs against a build, pixel for pixel
uv run pytest                             # run the tests
```

[`docs/contributing.md`][contributing] describes how work is done here, and [`docs/icon_packs.md`][icon-packs] the format of a pack and how Stream Deck loads it.

## Packaging

A release attaches the files this writes:

```shell
uv run python -m aoe2_icons.pack
```

It checks the packs, then writes `release/<id>.streamDeckIconPack` for each one: a zip that holds the pack's folder, which Stream Deck installs when the file is opened. `aoe2_icons/pack.py` writes it with Python's `zipfile`, so packing needs no dependency, and dates every entry alike, so the same pack always makes the same file, with the same SHA-256. Stream Deck installs the pack under the name of its folder, the same name a linked pack has: run `uv run python -m aoe2_icons.link --unlink` before installing a release on a computer where the packs are linked, and linking refuses to replace a pack that's installed. The Icon Library offers to uninstall a linked pack too: remove it with `--unlink` instead, since uninstalling could delete the folder the link points to, in the repository.

How a release is made, from the version to publishing it, is in [`docs/releases.md`][releases].

## License

The code, the documentation, and the packs' files that hold none of the game's images, such as their manifests, are MIT licensed: see [`LICENSE`][license], which covers nothing else.

The images of the game in this repository, and the icons the packs make from them, are Microsoft's, used under its [Game Content Usage Rules][rules], as the notice above says. Those rules keep them free: they aren't sold, and nothing is charged for them. Microsoft can revoke that permission at any time. The images come from [`aoe2cm2`][aoe2cm2], the Captains Mode drafting tool, which takes them from the game.

Each pack carries both in its `LICENSE.txt`: the MIT license, for what's made here, then the notice of the Game Content Usage Rules, for the game's images.

[aoe2cm2]: https://github.com/SiegeEngineers/aoe2cm2
[contributing]: docs/contributing.md
[icon-packs]: docs/icon_packs.md
[latest-release]: https://github.com/daczarne/streamdeck-aoe2-icons/releases/latest
[license]: LICENSE
[releases]: docs/releases.md
[rules]: https://www.xbox.com/en-us/developers/rules
