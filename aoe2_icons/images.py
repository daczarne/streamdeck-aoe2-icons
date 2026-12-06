"""
The game's images this repository takes from aoe2cm2, and the record of where each one came from.
"""

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path


REPOSITORY: Path = Path(__file__).resolve().parent.parent
IMAGES: Path = REPOSITORY / "images"
SOURCES_FILE: str = "sources.json"


@dataclass(frozen = True)
class ImageSet:
    """
    A folder of images taken from aoe2cm2.

    Attributes:
        name: The folder under `images/` the set is copied to.
        source: The folder of aoe2cm2 the set is copied from.
        suffix: The suffix of every image in the source folder.
        excluded: The images of the source folder the set leaves out, by name, without their suffix.
        count: How many images the set takes.
    """

    name: str
    source: str
    suffix: str
    excluded: frozenset[str]
    count: int


IMAGE_SETS: tuple[ImageSet, ...] = (
    ImageSet(
        name = "civ-emblems",
        source = "public/images/civemblems",
        suffix = ".png",
        # The drafts' random and hidden picks, bans and steals aren't civilizations, and the Indians were split into
        # the Bengalis, the Dravidians, the Gurjaras and the Hindustanis.
        excluded = frozenset({"hidden_ban", "hidden_pick", "hidden_steal", "indians", "random"}),
        count = 62,
    ),
    ImageSet(
        name = "units-animated",
        source = "public/images/units-animated",
        suffix = ".apng",
        # Each civilization's unique castle unit, facing left and facing right. The drafts' random pick isn't a
        # civilization, and the Indians were split, as for the emblems.
        excluded = frozenset({"indians-left", "indians-right", "random-right"}),
        count = 124,
    ),
)


@dataclass(frozen = True)
class Source:
    """
    Where an image came from.

    Attributes:
        source: The image's path in aoe2cm2.
        sha256: The SHA-256 of the image, in hex.
    """

    source: str
    sha256: str


@dataclass(frozen = True)
class Sources:
    """
    The record of the images taken from aoe2cm2.

    Attributes:
        commit: The commit of aoe2cm2 every image was taken from.
        images: Where each image came from, by its path under `images/`.
    """

    commit: str
    images: dict[str, Source]


def sha256_of(data: bytes) -> str:
    """
    Hash an image's bytes.

    Args:
        data: The image's bytes.

    Returns:
        The SHA-256 of the bytes, in hex.
    """

    return hashlib.sha256(data).hexdigest()


def read_sources(images: Path) -> Sources:
    """
    Read the record of the images taken from aoe2cm2.

    Args:
        images: The folder the images are copied to, which holds the record.

    Returns:
        The record.
    """

    data = json.loads((images / SOURCES_FILE).read_text(encoding = "utf-8"))
    return Sources(
        commit = data["commit"],
        images = {
            path: Source(source = image["source"], sha256 = image["sha256"])
            for path, image in data["images"].items()
        },
    )


def write_sources(images: Path, sources: Sources) -> None:
    """
    Write the record of the images taken from aoe2cm2, with the images sorted by path.

    Args:
        images: The folder the images are copied to, which holds the record.
        sources: The record.
    """

    data: dict[str, object] = {
        "commit": sources.commit,
        "images": {
            path: {"source": sources.images[path].source, "sha256": sources.images[path].sha256}
            for path in sorted(sources.images)
        },
    }
    (images / SOURCES_FILE).write_text(json.dumps(data, indent = 2) + "\n", encoding = "utf-8")


def check_images(images: Path, image_sets: tuple[ImageSet, ...]) -> list[str]:
    """
    Check the images against the record of where each one came from.

    Every image the record lists must be there, with its hash, every set must hold as many images as it takes, and no
    image may be there that the record doesn't list.

    Args:
        images: The folder the images are copied to, which holds the record.
        image_sets: The sets of images taken.

    Returns:
        What's wrong, one problem per item, or nothing when the images match their record.
    """

    if not (images / SOURCES_FILE).is_file():
        return [f"{images / SOURCES_FILE} is missing"]

    sources: Sources = read_sources(images = images)
    problems: list[str] = []
    if re.fullmatch(pattern = r"[0-9a-f]{40}", string = sources.commit) is None:
        problems.append(f"The record's commit isn't a commit: {sources.commit}")

    return [
        *problems,
        *check_counts(sources = sources, image_sets = image_sets),
        *check_listed(images = images, sources = sources, image_sets = image_sets),
        *check_unlisted(images = images, sources = sources),
    ]


def check_counts(sources: Sources, image_sets: tuple[ImageSet, ...]) -> list[str]:
    """
    Check that the record lists as many images of every set as the set takes.

    Args:
        sources: The record.
        image_sets: The sets of images taken.

    Returns:
        One problem for each set the record lists another number of images of.
    """

    problems: list[str] = []
    for image_set in image_sets:
        listed: int = sum(1 for path in sources.images if path.startswith(f"{image_set.name}/"))
        if listed != image_set.count:
            problems.append(f"The record lists {listed} images of {image_set.name}, not {image_set.count}")

    return problems


def check_listed(images: Path, sources: Sources, image_sets: tuple[ImageSet, ...]) -> list[str]:
    """
    Check that every image the record lists belongs to a set, and is there, with its hash.

    Args:
        images: The folder the images are copied to.
        sources: The record.
        image_sets: The sets of images taken.

    Returns:
        One problem for each image listed that belongs to no set, is missing, or doesn't match its hash.
    """

    set_names: set[str] = {image_set.name for image_set in image_sets}
    problems: list[str] = []
    for path, source in sorted(sources.images.items()):
        if path.split("/", maxsplit = 1)[0] not in set_names:
            problems.append(f"The record lists {path}, which belongs to no set")
        file: Path = images / path
        if not file.is_file():
            problems.append(f"{path} is missing")
        elif sha256_of(data = file.read_bytes()) != source.sha256:
            problems.append(f"{path} doesn't match its hash")

    return problems


def check_unlisted(images: Path, sources: Sources) -> list[str]:
    """
    Check that no image is there that the record doesn't list. Hidden files, such as `.DS_Store`, are left alone.

    Args:
        images: The folder the images are copied to.
        sources: The record.

    Returns:
        One problem for each file the record doesn't list.
    """

    problems: list[str] = []
    for file in sorted(images.rglob("*")):
        path: str = file.relative_to(images).as_posix()
        if file.is_file() and not file.name.startswith(".") and path != SOURCES_FILE and path not in sources.images:
            problems.append(f"{path} isn't in the record")

    return problems
