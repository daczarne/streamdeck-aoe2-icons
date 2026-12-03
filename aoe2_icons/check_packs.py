"""
Check every icon pack: its manifest is complete, at the repository's version, and every icon is listed, present and
sized as Stream Deck's Icon Library loads it.

Usage:
    uv run python -m aoe2_icons.check_packs
"""

import sys

from aoe2_icons.images import REPOSITORY
from aoe2_icons.packs import check_packs, find_packs


def main() -> int:
    """
    Check the packs, and report what's wrong.

    Returns:
        The exit code: 0 when every pack is sound, 1 otherwise.
    """

    problems: list[str] = check_packs(repository = REPOSITORY)
    for problem in problems:
        sys.stderr.write(f"{problem}\n")
    if problems:
        return 1

    names: str = ", ".join(pack.name for pack in find_packs(repository = REPOSITORY))
    sys.stdout.write(f"The packs are sound: {names}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
