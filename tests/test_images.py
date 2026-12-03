lazy from pathlib import Path

from aoe2_icons.images import SOURCES_FILE, ImageSet, Source, Sources, check_images, sha256_of, write_sources

import pytest


EMBLEMS: ImageSet = ImageSet(
    name = "emblems",
    source = "public/emblems",
    suffix = ".png",
    excluded = frozenset(),
    count = 2,
)

COMMIT: str = "5589428dfe79eef06cf4ba30b4a5b12ec2a5f52a"


@pytest.fixture
def images(tmp_path: Path) -> Path:
    """
    Make a folder of images that match their record: two emblems.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The folder.
    """

    images: Path = tmp_path / "images"
    (images / "emblems").mkdir(parents = True)
    records: dict[str, Source] = {}
    for name in ("britons", "franks"):
        data: bytes = name.encode()
        (images / "emblems" / f"{name}.png").write_bytes(data)
        records[f"emblems/{name}.png"] = Source(source = f"public/emblems/{name}.png", sha256 = sha256_of(data = data))
    write_sources(images = images, sources = Sources(commit = COMMIT, images = records))
    return images


def test_passes_images_that_match_their_record(images: Path) -> None:
    assert check_images(images = images, image_sets = (EMBLEMS,)) == []


def test_ignores_hidden_files(images: Path) -> None:
    (images / "emblems" / ".DS_Store").write_bytes(b"")

    assert check_images(images = images, image_sets = (EMBLEMS,)) == []


def test_reports_a_changed_image(images: Path) -> None:
    (images / "emblems" / "franks.png").write_bytes(b"changed")

    assert check_images(images = images, image_sets = (EMBLEMS,)) == ["emblems/franks.png doesn't match its hash"]


def test_reports_a_missing_image(images: Path) -> None:
    (images / "emblems" / "franks.png").unlink()

    assert check_images(images = images, image_sets = (EMBLEMS,)) == ["emblems/franks.png is missing"]


def test_reports_an_image_the_record_does_not_list(images: Path) -> None:
    (images / "emblems" / "goths.png").write_bytes(b"goths")

    assert check_images(images = images, image_sets = (EMBLEMS,)) == ["emblems/goths.png isn't in the record"]


def test_reports_a_set_that_does_not_hold_as_many_images_as_it_takes(images: Path) -> None:
    three = ImageSet(name = "emblems", source = "public/emblems", suffix = ".png", excluded = frozenset(), count = 3)

    assert check_images(images = images, image_sets = (three,)) == ["The record lists 2 images of emblems, not 3"]


def test_reports_an_image_that_belongs_to_no_set(images: Path) -> None:
    other = ImageSet(name = "units", source = "public/units", suffix = ".apng", excluded = frozenset(), count = 0)

    problems: list[str] = check_images(images = images, image_sets = (other,))

    assert "The record lists emblems/britons.png, which belongs to no set" in problems


def test_reports_a_missing_record(tmp_path: Path) -> None:
    assert check_images(images = tmp_path, image_sets = (EMBLEMS,)) == [f"{tmp_path / SOURCES_FILE} is missing"]
