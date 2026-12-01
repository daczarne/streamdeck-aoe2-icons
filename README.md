# Stream Deck AoE2 icons

Icon packs for Elgato Stream Deck from Age of Empires II: Definitive Edition, built in Python from the game's images: the civilizations' emblems, and their unique castle units, animated.

Not an official Elgato or Microsoft product. The game's images are Microsoft's, used under its Game Content Usage Rules: see [`NOTICE.md`][notice].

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
uv run ruff check .       # lint the Python
uv run ty check           # check the Python's types
uv run pytest             # run the tests
```

[`docs/contributing.md`][contributing] describes how work is done here, and [`docs/icon_packs.md`][icon-packs] the format of a pack and how Stream Deck loads it.

## License

The code and the documentation are MIT licensed: see [`LICENSE`][license]. The game's images, and the icons made from them, aren't: they're Microsoft's, used under its [Game Content Usage Rules][rules], as [`NOTICE.md`][notice] says.

[contributing]: docs/contributing.md
[icon-packs]: docs/icon_packs.md
[license]: LICENSE
[notice]: NOTICE.md
[rules]: https://www.xbox.com/en-us/developers/rules
