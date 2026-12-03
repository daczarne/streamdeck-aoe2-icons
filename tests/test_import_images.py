import subprocess  # ruff: ignore[S404] git builds the clones the tests import from
lazy from pathlib import Path

from aoe2_icons.images import SOURCES_FILE, ImageSet, read_sources, sha256_of
from aoe2_icons.import_images import ImportFailedError, import_images

import pytest


EMBLEMS: ImageSet = ImageSet(
    name = "emblems",
    source = "public/emblems",
    suffix = ".png",
    excluded = frozenset({"random"}),
    count = 2,
)


def commit_files(clone: Path, files: dict[str, bytes]) -> str:
    """
    Write files into a clone and commit them, as a new commit of aoe2cm2 would bring them.

    Args:
        clone: The clone, created if it isn't a repository yet.
        files: The bytes of each file, by its path in the clone.

    Returns:
        The commit's full hash.
    """

    def git(*args: str) -> str:
        """
        Run a git command in the clone, apart from the user's name, email and signing.

        Args:
            *args: The command and its arguments.

        Returns:
            What the command wrote to its standard output, stripped.
        """

        identity: list[str] = ["-c", "user.name=Test", "-c", "user.email=test@example.com", "-c", "commit.gpgsign=0"]
        result = subprocess.run(  # ruff: ignore[S603]
            ["git", *identity, *args],  # ruff: ignore[S607]
            cwd = clone,
            capture_output = True,
            check = True,
        )
        return result.stdout.decode().strip()

    if not (clone / ".git").exists():
        clone.mkdir(parents = True, exist_ok = True)
        git("init", "--quiet")
    for path, data in files.items():
        (clone / path).parent.mkdir(parents = True, exist_ok = True)
        (clone / path).write_bytes(data)
    git("add", "--all")
    git("commit", "--quiet", "--no-verify", "--message", "Adds images")
    return git("rev-parse", "HEAD")


@pytest.fixture
def clone(tmp_path: Path) -> Path:
    """
    Make a clone of aoe2cm2 whose emblems folder holds two emblems and the random pick.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The clone.
    """

    clone: Path = tmp_path / "aoe2cm2"
    commit_files(
        clone = clone,
        files = {
            "public/emblems/britons.png": b"britons",
            "public/emblems/franks.png": b"franks",
            "public/emblems/random.png": b"random",
        },
    )
    return clone


def test_copies_the_images_of_the_commit_and_records_them(clone: Path, tmp_path: Path) -> None:
    images: Path = tmp_path / "images"
    commit: str = commit_files(clone = clone, files = {"README.md": b"A later commit"})

    sources = import_images(clone = clone, images = images, image_sets = (EMBLEMS,))

    assert (images / "emblems" / "britons.png").read_bytes() == b"britons"
    assert (images / "emblems" / "franks.png").read_bytes() == b"franks"
    assert not (images / "emblems" / "random.png").exists()
    assert sources.commit == commit
    assert read_sources(images = images) == sources
    assert sources.images["emblems/britons.png"].source == "public/emblems/britons.png"
    assert sources.images["emblems/britons.png"].sha256 == sha256_of(data = b"britons")


def test_takes_the_committed_images_not_the_clones_files(clone: Path, tmp_path: Path) -> None:
    images: Path = tmp_path / "images"
    (clone / "public/emblems/britons.png").write_bytes(b"changed, not committed")

    import_images(clone = clone, images = images, image_sets = (EMBLEMS,))

    assert (images / "emblems" / "britons.png").read_bytes() == b"britons"


def test_removes_an_image_the_source_no_longer_holds(clone: Path, tmp_path: Path) -> None:
    images: Path = tmp_path / "images"
    (images / "emblems").mkdir(parents = True)
    (images / "emblems" / "indians.png").write_bytes(b"indians")

    import_images(clone = clone, images = images, image_sets = (EMBLEMS,))

    assert sorted(file.name for file in (images / "emblems").iterdir()) == ["britons.png", "franks.png"]


def test_writes_nothing_when_a_set_takes_more_images_than_it_expects(clone: Path, tmp_path: Path) -> None:
    images: Path = tmp_path / "images"
    commit_files(clone = clone, files = {"public/emblems/goths.png": b"goths"})

    with pytest.raises(ImportFailedError, match = "takes 3 images"):
        import_images(clone = clone, images = images, image_sets = (EMBLEMS,))

    assert not images.exists()


def test_fails_when_an_image_left_out_is_no_longer_there(clone: Path, tmp_path: Path) -> None:
    excluding_more = ImageSet(
        name = "emblems",
        source = "public/emblems",
        suffix = ".png",
        excluded = frozenset({"random", "indians"}),
        count = 2,
    )

    with pytest.raises(ImportFailedError, match = "no longer holds indians"):
        import_images(clone = clone, images = tmp_path / "images", image_sets = (excluding_more,))


def test_fails_when_the_folder_holds_anything_but_the_sets_images(clone: Path, tmp_path: Path) -> None:
    commit_files(clone = clone, files = {"public/emblems/notes.txt": b"notes"})

    with pytest.raises(ImportFailedError, match = r"notes\.txt isn't a \.png image"):
        import_images(clone = clone, images = tmp_path / "images", image_sets = (EMBLEMS,))


def test_fails_when_the_source_folder_is_missing(clone: Path, tmp_path: Path) -> None:
    elsewhere = ImageSet(name = "emblems", source = "public/other", suffix = ".png", excluded = frozenset(), count = 2)

    with pytest.raises(ImportFailedError, match = "public/other isn't a folder"):
        import_images(clone = clone, images = tmp_path / "images", image_sets = (elsewhere,))


def test_fails_when_the_folder_is_inside_a_clone_rather_than_its_top(clone: Path, tmp_path: Path) -> None:
    with pytest.raises(ImportFailedError, match = "isn't the top of a git repository"):
        import_images(clone = clone / "public", images = tmp_path / "images", image_sets = (EMBLEMS,))


def test_records_the_images_sorted_by_path(clone: Path, tmp_path: Path) -> None:
    images: Path = tmp_path / "images"

    import_images(clone = clone, images = images, image_sets = (EMBLEMS,))

    text: str = (images / SOURCES_FILE).read_text(encoding = "utf-8")
    assert text.index("emblems/britons.png") < text.index("emblems/franks.png")
    assert text.endswith("}\n")
