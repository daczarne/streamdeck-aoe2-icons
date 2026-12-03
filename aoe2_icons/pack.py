"""
Pack every icon pack into `release/<id>.streamDeckIconPack`, the file Stream Deck installs when it's opened, once the
packs pass their check.

The file is a zip that holds the pack's folder, named as it is here, which Stream Deck installs under that name: a zip
of the folder's contents is refused (see `docs/icon_packs.md`). It's written with Python's `zipfile`, so packing adds
no dependency. Its entries are sorted, and dated 1980-01-01, the earliest date a zip holds, so the same files always
make the same package, with the same SHA-256.

Usage:
    uv run python -m aoe2_icons.pack
"""

import shutil
import sys
import zipfile
lazy from pathlib import Path

from aoe2_icons.images import REPOSITORY
from aoe2_icons.packs import check_packs, find_packs


RELEASE: Path = REPOSITORY / "release"
SUFFIX: str = ".streamDeckIconPack"
DATE: tuple[int, int, int, int, int, int] = (1980, 1, 1, 0, 0, 0)
# Made on Unix, so the entries carry Unix permissions, in the high half of their attributes.
UNIX: int = 3
FILE_MODE: int = 0o100644
DIRECTORY_MODE: int = 0o040755
# The MS-DOS attribute that also marks a folder.
DOS_DIRECTORY: int = 0x10
COMPRESS_LEVEL: int = 9


def entries_of(folder: Path) -> list[Path]:
    """
    List a folder and everything under it, in the order the zip holds them: each folder before what it holds, sorted by
    name. Hidden files, such as the `.DS_Store` Finder leaves, are left out, as the packs' check leaves them out.

    Args:
        folder: The folder.

    Returns:
        The folder, then every folder and file under it.
    """

    entries: list[Path] = [folder]
    for child in sorted(folder.iterdir(), key = lambda path: path.name):
        if child.name.startswith("."):
            continue
        if child.is_dir():
            entries.extend(entries_of(folder = child))
        else:
            entries.append(child)
    return entries


def write_package(pack: Path, release: Path) -> Path:
    """
    Write a pack's file: a zip of its folder, the folder included.

    Args:
        pack: The pack's folder.
        release: The folder the file is written to.

    Returns:
        The file.
    """

    package: Path = release / f"{pack.name.removesuffix('.sdIconPack')}{SUFFIX}"
    with zipfile.ZipFile(package, mode = "w") as archive:
        for entry in entries_of(folder = pack):
            name: str = entry.relative_to(pack.parent).as_posix()
            if entry.is_dir():
                info = zipfile.ZipInfo(f"{name}/", date_time = DATE)
                info.create_system = UNIX
                info.external_attr = (DIRECTORY_MODE << 16) | DOS_DIRECTORY
                archive.writestr(info, b"")
            else:
                info = zipfile.ZipInfo(name, date_time = DATE)
                info.create_system = UNIX
                info.external_attr = FILE_MODE << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, entry.read_bytes(), compresslevel = COMPRESS_LEVEL)
    return package


def main() -> int:
    """
    Check the packs, then pack each one into `release/`, which is emptied first.

    Returns:
        The exit code: 0 when every pack was packed, 1 when the packs fail their check.
    """

    problems: list[str] = check_packs(repository = REPOSITORY)
    for problem in problems:
        sys.stderr.write(f"{problem}\n")
    if problems:
        return 1

    if RELEASE.exists():
        shutil.rmtree(RELEASE)
    RELEASE.mkdir()
    for pack in find_packs(repository = REPOSITORY):
        package: Path = write_package(pack = pack, release = RELEASE)
        sys.stdout.write(f"Wrote {package.relative_to(REPOSITORY)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
