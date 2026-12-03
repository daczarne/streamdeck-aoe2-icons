"""
Link every icon pack into Stream Deck's icon packs folder on macOS, so Stream Deck loads it from the repository, or
remove the links with `--unlink`.

Stream Deck only finds a new pack when it starts. After that, a change shows the next time the Icon Library is opened.
Only links are ever replaced or removed: a folder there is an installed pack, which is uninstalled from the Icon
Library instead.

Usage:
    uv run python -m aoe2_icons.link
    uv run python -m aoe2_icons.link --unlink
"""

import argparse
import sys
from pathlib import Path

from aoe2_icons.images import REPOSITORY


ICON_PACKS: Path = Path.home() / "Library" / "Application Support" / "com.elgato.StreamDeck" / "IconPacks"


class NotALinkError(Exception):
    """
    A pack's place in the icon packs folder holds something that isn't a link, such as an installed pack.
    """


def find_packs(repository: Path) -> list[Path]:
    """
    Find the packs, the `*.sdIconPack` folders at the repository's root.

    Args:
        repository: The repository's root.

    Returns:
        The packs' folders, sorted.
    """

    return sorted(path for path in repository.glob("*.sdIconPack") if path.is_dir())


def link_pack(pack: Path, icon_packs: Path, *, unlink: bool) -> str:
    """
    Link a pack into the icon packs folder, replacing a link already there, or remove its link.

    Args:
        pack: The pack's folder.
        icon_packs: Stream Deck's icon packs folder.
        unlink: Whether to remove the link rather than make it.

    Returns:
        What was done, to report.

    Raises:
        NotALinkError: If the pack's place holds something that isn't a link.
    """

    link: Path = icon_packs / pack.name
    # A link to a folder that's gone still counts, so this doesn't follow it.
    exists: bool = link.is_symlink() or link.exists()
    if exists and not link.is_symlink():
        raise NotALinkError(
            f"{link} is not a link: uninstall the installed pack from Stream Deck's Icon Library first",
        )

    if exists:
        link.unlink()
    if unlink:
        return f"Unlinked {pack.name}" if exists else f"{pack.name} was not linked"

    link.symlink_to(pack.resolve(), target_is_directory = True)
    return f"Linked {pack.name} -> {link}"


def main(argv: list[str] | None = None) -> int:
    """
    Link every pack, or remove the links.

    Args:
        argv: The command line's arguments, or `None` to read them from `sys.argv`.

    Returns:
        The exit code: 0 when every pack was done, 1 otherwise.
    """

    parser = argparse.ArgumentParser(description = "Link the icon packs into Stream Deck, or remove the links.")
    parser.add_argument("--unlink", action = "store_true", help = "remove the links")
    arguments: argparse.Namespace = parser.parse_args(argv)

    if not ICON_PACKS.is_dir():
        sys.stderr.write(f"{ICON_PACKS} isn't there: is Stream Deck installed?\n")
        return 1

    code: int = 0
    for pack in find_packs(repository = REPOSITORY):
        try:
            sys.stdout.write(f"{link_pack(pack = pack, icon_packs = ICON_PACKS, unlink = arguments.unlink)}\n")
        except NotALinkError as error:
            sys.stderr.write(f"{error}\n")
            code = 1

    return code


if __name__ == "__main__":
    sys.exit(main())
