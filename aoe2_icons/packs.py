"""
The icon packs, each a `*.sdIconPack` folder at the repository's root, and the check that each one is what Stream
Deck's Icon Library loads, at the repository's version.
"""

import json
import tomllib
lazy from pathlib import Path

from PIL import Image, UnidentifiedImageError


# From Elgato's API glossary for icon packs and its icon guidelines (see `docs/icon_packs.md`). `License` is optional
# there, and required here: it holds the repository's MIT license and the notice of the Game Content Usage Rules,
# which every pack ships.
REQUIRED_MANIFEST_MEMBERS: tuple[str, ...] = ("Name", "Author", "Version", "Icon", "License")
ICON_SIZE: int = 144
MAX_FILE_NAME_LENGTH: int = 80
# An animated icon is a GIF, with its first frame as a PNG of the same name next to it, which `icons.json` doesn't list.
ANIMATED_SUFFIX: str = ".gif"
STILL_SUFFIX: str = ".png"


def find_packs(repository: Path) -> list[Path]:
    """
    Find the packs, the `*.sdIconPack` folders at the repository's root.

    Args:
        repository: The repository's root.

    Returns:
        The packs' folders, sorted.
    """

    return sorted(path for path in repository.glob("*.sdIconPack") if path.is_dir())


def read_version(repository: Path) -> str:
    """
    Read the repository's version, the `version` in `pyproject.toml`, which every pack is released at.

    Args:
        repository: The repository's root.

    Returns:
        The version, such as `0.1.0`.
    """

    with (repository / "pyproject.toml").open("rb") as file:
        return str(tomllib.load(file)["project"]["version"])


def read_json(file: Path, problems: list[str]) -> object:
    """
    Read a JSON file, recording in `problems` why it can't be read.

    Args:
        file: The file.
        problems: The problems found so far, which this adds to.

    Returns:
        What the file holds, or `None` if it can't be read.
    """

    try:
        return json.loads(file.read_text(encoding = "utf-8"))
    except (OSError, ValueError) as error:
        problems.append(f"{file.parent.name}/{file.name}: {error}")
        return None


def check_manifest(pack: Path, version: str) -> list[str]:
    """
    Check a pack's `manifest.json`: the members it needs are there, the files it names exist, and its version is the
    repository's.

    Args:
        pack: The pack's folder.
        version: The repository's version.

    Returns:
        What's wrong with the manifest, if anything.
    """

    problems: list[str] = []
    manifest: object = read_json(file = pack / "manifest.json", problems = problems)
    if manifest is None:
        return problems
    if not isinstance(manifest, dict):
        return [*problems, f"{pack.name}/manifest.json: not an object"]

    for member in REQUIRED_MANIFEST_MEMBERS:
        value: object = manifest.get(member)
        if not isinstance(value, str) or not value.strip():
            problems.append(f"{pack.name}/manifest.json: {member} is required")
        elif member in {"Icon", "License"} and not (pack / value).is_file():
            problems.append(f"{pack.name}/manifest.json: {member} {value} does not exist")
    if isinstance(manifest.get("Version"), str) and manifest["Version"] != version:
        problems.append(f"{pack.name}/manifest.json: Version {manifest['Version']} is not pyproject.toml's {version}")
    return problems


def check_icon(icon: Path) -> str | None:
    """
    Check that an icon is an image of 144 x 144 px.

    Args:
        icon: The icon's file.

    Returns:
        What's wrong with the icon, or `None` if nothing is.
    """

    try:
        with Image.open(icon) as image:
            size: tuple[int, int] = image.size
    except (OSError, UnidentifiedImageError) as error:
        return f"{icon.parent.parent.name}/icons/{icon.name}: {error}"
    if size != (ICON_SIZE, ICON_SIZE):
        expected: str = f"{ICON_SIZE} x {ICON_SIZE} px"
        return f"{icon.parent.parent.name}/icons/{icon.name}: {size[0]} x {size[1]} px, not {expected}"
    return None


def check_entry(pack: Path, index: int, entry: object) -> tuple[str | None, list[str]]:
    """
    Check one entry of a pack's `icons.json`: it has a path, a name and tags, and its icon is there, at its size, with
    its still next to it if it's animated.

    Args:
        pack: The pack's folder.
        index: The entry's place in `icons.json`, counted from 0.
        entry: The entry.

    Returns:
        The icon's path, if the entry gives one, and what's wrong with the entry, if anything.
    """

    where: str = f"{pack.name}/icons.json[{index}]"
    if not isinstance(entry, dict):
        return None, [f"{where}: not an object"]
    path: object = entry.get("path")
    if not isinstance(path, str) or not path:
        return None, [f"{where}: path is required"]

    problems: list[str] = []
    name: object = entry.get("name")
    if not isinstance(name, str) or not name.strip():
        problems.append(f"{where} ({path}): name is required")
    tags: object = entry.get("tags")
    if not isinstance(tags, list) or not tags or not all(isinstance(tag, str) for tag in tags):
        problems.append(f"{where} ({path}): tags must be a non-empty list of strings")
    icon: Path = pack / "icons" / path
    if not icon.is_file():
        problems.append(f"{where}: icons/{path} does not exist")
    elif (problem := check_icon(icon = icon)) is not None:
        problems.append(problem)
    if icon.suffix == ANIMATED_SUFFIX:
        still: Path = icon.with_suffix(STILL_SUFFIX)
        if not still.is_file():
            problems.append(f"{where}: icons/{still.name}, the still of {path}, does not exist")
        elif (problem := check_icon(icon = still)) is not None:
            problems.append(problem)
    return path, problems


def check_icons(pack: Path) -> list[str]:
    """
    Check a pack's `icons.json` and its `icons/` folder: every entry is complete, every icon it lists is there, at its
    size, and listed once, and every file in `icons/` is listed, or is the still of an animated icon listed, with a
    name no longer than Elgato's limit.

    Args:
        pack: The pack's folder.

    Returns:
        What's wrong with the pack's icons, if anything.
    """

    problems: list[str] = []
    entries: object = read_json(file = pack / "icons.json", problems = problems)
    if entries is None:
        return problems
    if not isinstance(entries, list):
        return [*problems, f"{pack.name}/icons.json: not a list"]

    listed: set[str] = set()
    for index, entry in enumerate(entries):
        path, entry_problems = check_entry(pack = pack, index = index, entry = entry)
        problems.extend(entry_problems)
        if path is not None and path in listed:
            problems.append(f"{pack.name}/icons.json[{index}]: {path} is listed twice")
        if path is not None:
            listed.add(path)

    folder: Path = pack / "icons"
    # Hidden files, such as the .DS_Store Finder leaves, are neither listed nor packed.
    files: list[Path] = sorted(folder.iterdir()) if folder.is_dir() else []
    stills: set[str] = {
        Path(path).with_suffix(STILL_SUFFIX).name for path in listed if Path(path).suffix == ANIMATED_SUFFIX
    }
    for file in (file for file in files if not file.name.startswith(".")):
        if file.name not in listed and file.name not in stills:
            problems.append(f"{pack.name}/icons/{file.name}: not listed in icons.json")
        if len(file.name) > MAX_FILE_NAME_LENGTH:
            problems.append(f"{pack.name}/icons/{file.name}: file name longer than {MAX_FILE_NAME_LENGTH} characters")
    return problems


def check_packs(repository: Path) -> list[str]:
    """
    Check every pack: its manifest and its icons.

    Args:
        repository: The repository's root.

    Returns:
        What's wrong with the packs, if anything.
    """

    packs: list[Path] = find_packs(repository = repository)
    if not packs:
        return ["no *.sdIconPack folder found"]

    version: str = read_version(repository = repository)
    problems: list[str] = []
    for pack in packs:
        problems.extend(check_manifest(pack = pack, version = version))
        problems.extend(check_icons(pack = pack))
    return problems
