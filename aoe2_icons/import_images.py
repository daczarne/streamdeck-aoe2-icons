"""
Copy the game's images from a clone of aoe2cm2, at the commit it's on, and record where each one came from.

The images are read from the commit, not from the clone's files, so a change in the clone that isn't committed never
reaches them. Nothing is written until every set has been read and holds the images it expects.

Usage:
    uv run python -m aoe2_icons.import_images ~/aoe2cm2
"""

import argparse
import shutil
import subprocess  # ruff: ignore[S404] git is run with this module's own arguments, as `git` explains
import sys
from pathlib import Path

from aoe2_icons.images import IMAGE_SETS, IMAGES, ImageSet, Source, Sources, sha256_of, write_sources


class ImportFailedError(Exception):
    """
    The clone doesn't hold the images the sets expect, or can't be read, so nothing was copied.
    """


def git(clone: Path, *args: str) -> bytes:
    """
    Run a git command that reads the clone.

    Args:
        clone: The clone of aoe2cm2.
        *args: The command and its arguments.

    Returns:
        What the command wrote to its standard output.

    Raises:
        ImportFailedError: If git isn't installed, or the command fails.
    """

    executable: str | None = shutil.which("git")
    if executable is None:
        raise ImportFailedError("git isn't installed")

    # The arguments are this module's own: only the paths and object names in them come from the clone.
    result = subprocess.run([executable, *args], cwd = clone, capture_output = True, check = False)  # ruff: ignore[S603]
    if result.returncode != 0:
        raise ImportFailedError(f"git {' '.join(args)} failed: {result.stderr.decode().strip()}")

    return result.stdout


def read_commit(clone: Path) -> str:
    """
    Find the commit the clone is on.

    Args:
        clone: The clone of aoe2cm2.

    Returns:
        The commit's full hash.

    Raises:
        ImportFailedError: If the folder isn't the top of a git repository.
    """

    top: Path = Path(git(clone, "rev-parse", "--show-toplevel").decode().strip())
    if top.resolve() != clone.resolve():
        raise ImportFailedError(f"{clone} isn't the top of a git repository")

    return git(clone, "rev-parse", "--verify", "HEAD^{commit}").decode().strip()


def read_set(clone: Path, commit: str, image_set: ImageSet) -> dict[str, bytes]:
    """
    Read the images of a set from a commit of the clone.

    Args:
        clone: The clone of aoe2cm2.
        commit: The commit to read them from.
        image_set: The set to read.

    Returns:
        The bytes of each image the set takes, by its file name.

    Raises:
        ImportFailedError: If the source folder holds anything but the set's images, or an image the set leaves out is
            no longer there, or the set doesn't take as many images as it expects.
    """

    folder: str = f"{image_set.source}/"
    listing: str = git(clone, "ls-tree", "-z", commit, "--", folder).decode()
    if not listing:
        raise ImportFailedError(f"{image_set.source} isn't a folder at {commit}")

    #* The folder holds only the set's images, as regular files
    blobs: dict[str, str] = {}
    for entry in listing.split("\0"):
        if not entry:
            continue
        info, path = entry.split("\t", maxsplit = 1)
        mode, _kind, blob = info.split(" ")
        name: str = path.removeprefix(folder)
        if mode not in {"100644", "100755"} or not name.endswith(image_set.suffix):
            raise ImportFailedError(f"{path} isn't a {image_set.suffix} image")
        blobs[name] = blob

    #* The images left out are still there, so no exclusion is stale
    names: set[str] = {name.removesuffix(image_set.suffix) for name in blobs}
    stale: frozenset[str] = image_set.excluded - names
    if stale:
        raise ImportFailedError(
            f"{image_set.source} no longer holds {', '.join(sorted(stale))}, which {image_set.name} leaves out",
        )

    #* The set takes as many images as it expects
    taken: list[str] = sorted(name for name in blobs if name.removesuffix(image_set.suffix) not in image_set.excluded)
    if len(taken) != image_set.count:
        raise ImportFailedError(
            f"{image_set.name} takes {len(taken)} images from {image_set.source}, not {image_set.count}: "
            f"{', '.join(taken)}",
        )

    return {name: git(clone, "cat-file", "blob", blobs[name]) for name in taken}


def import_images(clone: Path, images: Path, image_sets: tuple[ImageSet, ...]) -> Sources:
    """
    Copy every set's images from the commit the clone is on, and record where each one came from.

    Each set's folder is replaced, so an image the source no longer holds goes too. When the clone can't be read, or
    doesn't hold the images a set expects, `ImportFailedError` is raised before anything is written.

    Args:
        clone: The clone of aoe2cm2.
        images: The folder to copy the images to, which holds the record.
        image_sets: The sets to copy.

    Returns:
        The record written.
    """

    commit: str = read_commit(clone = clone)
    taken: dict[str, dict[str, bytes]] = {
        image_set.name: read_set(clone = clone, commit = commit, image_set = image_set) for image_set in image_sets
    }

    #* Every set has been read, so the images are written
    records: dict[str, Source] = {}
    for image_set in image_sets:
        folder: Path = images / image_set.name
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents = True)
        for name, data in taken[image_set.name].items():
            (folder / name).write_bytes(data)
            records[f"{image_set.name}/{name}"] = Source(
                source = f"{image_set.source}/{name}",
                sha256 = sha256_of(data = data),
            )

    sources: Sources = Sources(commit = commit, images = records)
    write_sources(images = images, sources = sources)
    return sources


def main(argv: list[str] | None = None) -> int:
    """
    Copy the game's images from the clone of aoe2cm2 given on the command line.

    Args:
        argv: The command line's arguments, or `None` to read them from `sys.argv`.

    Returns:
        The exit code: 0 once the images are copied, 1 if nothing was.
    """

    parser = argparse.ArgumentParser(description = "Copy the game's images from a clone of aoe2cm2.")
    parser.add_argument("clone", type = Path, help = "the clone of aoe2cm2")
    arguments: argparse.Namespace = parser.parse_args(argv)

    try:
        sources: Sources = import_images(clone = arguments.clone.expanduser(), images = IMAGES, image_sets = IMAGE_SETS)
    except ImportFailedError as error:
        sys.stderr.write(f"{error}\n")
        return 1

    sys.stdout.write(f"Copied {len(sources.images)} images from aoe2cm2 at {sources.commit}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
