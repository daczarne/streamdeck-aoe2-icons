# Stream Deck AoE2 icons

> [!NOTE]
> Age of Empires II: Definitive Edition © Microsoft Corporation. Stream Deck AoE2 icons was created under Microsoft's "[Game Content Usage Rules][rules]" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or affiliated with Microsoft.

Icon packs for Elgato Stream Deck from Age of Empires II: Definitive Edition, built in Python from the game's images: the civilizations' emblems, and their unique castle units, animated.

Not an official Elgato or Microsoft product.

- [Working on the packs](#working-on-the-packs)
- [License](#license)

## Working on the packs

The repository is worked on with the Python and uv versions it pins: Python in `.python-version`, and uv in `pyproject.toml`'s `required-version`. With uv installed, install that Python, then the environment from the lockfile:

```shell
uv python install
uv sync --locked
```

The environment holds the development tools, at the versions the lockfile pins, and every command runs in it through `uv run`:

```shell
uv run ruff check .                 # lint the Python
uv run ty check                     # check the Python's types
uv run python -m aoe2_icons.check   # check the game's images against their record
uv run pytest                       # run the tests
```

[`docs/contributing.md`][contributing] describes how work is done here, and [`docs/icon_packs.md`][icon-packs] the format of a pack and how Stream Deck loads it.

## License

The code and the documentation are MIT licensed: see [`LICENSE`][license], which covers nothing else.

The images of the game in this repository, and the icons the packs make from them, are Microsoft's, used under its [Game Content Usage Rules][rules], as the notice above says. Those rules keep them free: they aren't sold, and nothing is charged for them. Microsoft can revoke that permission at any time. The images come from [`aoe2cm2`][aoe2cm2], the Captains Mode drafting tool, which takes them from the game.

[aoe2cm2]: https://github.com/SiegeEngineers/aoe2cm2
[contributing]: docs/contributing.md
[icon-packs]: docs/icon_packs.md
[license]: LICENSE
[rules]: https://www.xbox.com/en-us/developers/rules
