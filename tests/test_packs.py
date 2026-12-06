import json
lazy from pathlib import Path

from PIL import Image

from aoe2_icons.packs import check_packs, find_packs, read_version

import pytest


PACK: str = "com.example.emblems.sdIconPack"


def write_icon(file: Path, size: int = 144) -> None:
    """
    Write a transparent square PNG.

    Args:
        file: The file.
        size: The length of the image's side, in px.
    """

    Image.new(mode = "RGBA", size = (size, size), color = (0, 0, 0, 0)).save(file)


def write_json(file: Path, content: object) -> None:
    """
    Write a JSON file.

    Args:
        file: The file.
        content: What it holds.
    """

    file.write_text(json.dumps(content, indent = 2) + "\n", encoding = "utf-8")


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    """
    Make a repository at version 0.1.0 with one sound pack of two icons.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The repository's root.
    """

    (tmp_path / "pyproject.toml").write_text('[project]\nname = "example"\nversion = "0.1.0"\n', encoding = "utf-8")
    pack: Path = tmp_path / PACK
    (pack / "icons").mkdir(parents = True)
    write_json(
        file = pack / "manifest.json",
        content = {
            "Name": "Emblems",
            "Version": "0.1.0",
            "Author": "Someone",
            "Icon": "icon.png",
            "License": "LICENSE.txt",
        },
    )
    write_icon(file = pack / "icon.png", size = 56)
    (pack / "LICENSE.txt").write_text("The notice\n", encoding = "utf-8")
    write_icon(file = pack / "icons" / "britons-big-color.png")
    write_icon(file = pack / "icons" / "britons-small-color.png")
    write_json(
        file = pack / "icons.json",
        content = [
            {"path": "britons-big-color.png", "name": "Britons (big - color)", "tags": ["emblem"]},
            {"path": "britons-small-color.png", "name": "Britons (small - color)", "tags": ["emblem"]},
        ],
    )
    return tmp_path


def read_entries(repository: Path) -> list[dict[str, object]]:
    """
    Read the pack's `icons.json`.

    Args:
        repository: The repository's root.

    Returns:
        Its entries.
    """

    return json.loads((repository / PACK / "icons.json").read_text(encoding = "utf-8"))


def read_manifest(repository: Path) -> dict[str, object]:
    """
    Read the pack's `manifest.json`.

    Args:
        repository: The repository's root.

    Returns:
        Its members.
    """

    return json.loads((repository / PACK / "manifest.json").read_text(encoding = "utf-8"))


def test_finds_the_packs_at_the_root_of_the_repository(repository: Path) -> None:
    (repository / "docs").mkdir()
    (repository / "notes.sdIconPack").write_text("not a folder", encoding = "utf-8")

    assert find_packs(repository = repository) == [repository / PACK]


def test_reads_the_version_from_pyproject(repository: Path) -> None:
    assert read_version(repository = repository) == "0.1.0"


def test_finds_nothing_wrong_with_a_sound_pack(repository: Path) -> None:
    (repository / PACK / "icons" / ".DS_Store").write_bytes(b"finder")

    assert check_packs(repository = repository) == []


def test_finds_no_pack(tmp_path: Path) -> None:
    assert check_packs(repository = tmp_path) == ["no *.sdIconPack folder found"]


def test_requires_the_manifests_members(repository: Path) -> None:
    manifest: dict[str, object] = read_manifest(repository = repository)
    del manifest["Author"]
    manifest["License"] = " "
    write_json(file = repository / PACK / "manifest.json", content = manifest)

    assert check_packs(repository = repository) == [
        f"{PACK}/manifest.json: Author is required",
        f"{PACK}/manifest.json: License is required",
    ]


def test_requires_the_files_the_manifest_names(repository: Path) -> None:
    (repository / PACK / "icon.png").unlink()
    (repository / PACK / "LICENSE.txt").unlink()

    assert check_packs(repository = repository) == [
        f"{PACK}/manifest.json: Icon icon.png does not exist",
        f"{PACK}/manifest.json: License LICENSE.txt does not exist",
    ]


def test_holds_the_manifests_version_to_the_repository_version(repository: Path) -> None:
    write_json(file = repository / PACK / "manifest.json", content = read_manifest(repository = repository) | {
        "Version": "0.2.0",
    })

    assert check_packs(repository = repository) == [
        f"{PACK}/manifest.json: Version 0.2.0 is not pyproject.toml's 0.1.0",
    ]


def test_reports_a_file_that_is_not_json(repository: Path) -> None:
    (repository / PACK / "icons.json").write_text("[", encoding = "utf-8")

    problems: list[str] = check_packs(repository = repository)

    assert len(problems) == 1
    assert problems[0].startswith(f"{PACK}/icons.json: ")


def test_requires_a_path_a_name_and_tags_in_each_entry(repository: Path) -> None:
    entries: list[dict[str, object]] = read_entries(repository = repository)
    entries[0]["name"] = ""
    entries[1]["tags"] = []
    write_json(file = repository / PACK / "icons.json", content = [*entries, {"name": "No path", "tags": ["emblem"]}])

    assert check_packs(repository = repository) == [
        f"{PACK}/icons.json[0] (britons-big-color.png): name is required",
        f"{PACK}/icons.json[1] (britons-small-color.png): tags must be a non-empty list of strings",
        f"{PACK}/icons.json[2]: path is required",
    ]


def test_requires_every_icon_listed_to_be_there_at_its_size(repository: Path) -> None:
    (repository / PACK / "icons" / "britons-big-color.png").unlink()
    write_icon(file = repository / PACK / "icons" / "britons-small-color.png", size = 72)
    entries: list[dict[str, object]] = read_entries(repository = repository)
    write_json(file = repository / PACK / "icons.json", content = [*entries, entries[1]])

    assert check_packs(repository = repository) == [
        f"{PACK}/icons.json[0]: icons/britons-big-color.png does not exist",
        f"{PACK}/icons/britons-small-color.png: 72 x 72 px, not 144 x 144 px",
        f"{PACK}/icons/britons-small-color.png: 72 x 72 px, not 144 x 144 px",
        f"{PACK}/icons.json[2]: britons-small-color.png is listed twice",
    ]


def test_reports_an_icon_that_is_not_an_image(repository: Path) -> None:
    (repository / PACK / "icons" / "britons-big-color.png").write_bytes(b"not an image")

    problems: list[str] = check_packs(repository = repository)

    assert len(problems) == 1
    assert problems[0].startswith(f"{PACK}/icons/britons-big-color.png: ")


def test_requires_every_icon_to_be_listed_with_a_short_name(repository: Path) -> None:
    long_name: str = f"{'a' * 77}.png"
    write_icon(file = repository / PACK / "icons" / long_name)
    write_icon(file = repository / PACK / "icons" / "franks-big-color.png")
    write_json(file = repository / PACK / "icons.json", content = [
        *read_entries(repository = repository),
        {"path": long_name, "name": "Long", "tags": ["emblem"]},
    ])

    assert check_packs(repository = repository) == [
        f"{PACK}/icons/{long_name}: file name longer than 80 characters",
        f"{PACK}/icons/franks-big-color.png: not listed in icons.json",
    ]


def write_animated_icon(file: Path) -> None:
    """
    Write a transparent square GIF of two frames, and its still, a PNG of the same name next to it.

    Args:
        file: The GIF's file.
    """

    frames: list[Image.Image] = [Image.new(mode = "P", size = (144, 144), color = index) for index in range(2)]
    frames[0].save(file, save_all = True, append_images = frames[1:], duration = 40, loop = 0)
    write_icon(file = file.with_suffix(".png"))


def test_takes_an_animated_icon_with_its_still_unlisted(repository: Path) -> None:
    write_animated_icon(file = repository / PACK / "icons" / "britons-left-big.gif")
    write_json(file = repository / PACK / "icons.json", content = [
        *read_entries(repository = repository),
        {"path": "britons-left-big.gif", "name": "Britons (left - big)", "tags": ["unit"]},
    ])

    assert check_packs(repository = repository) == []


def test_requires_an_animated_icons_still_and_its_animation(repository: Path) -> None:
    write_animated_icon(file = repository / PACK / "icons" / "britons-left-big.gif")
    (repository / PACK / "icons" / "britons-left-big.png").unlink()
    write_icon(file = repository / PACK / "icons" / "franks-left-big.png")
    write_json(file = repository / PACK / "icons.json", content = [
        *read_entries(repository = repository),
        {"path": "britons-left-big.gif", "name": "Britons (left - big)", "tags": ["unit"]},
    ])

    assert check_packs(repository = repository) == [
        f"{PACK}/icons.json[2]: icons/britons-left-big.png, the still of britons-left-big.gif, does not exist",
        f"{PACK}/icons/franks-left-big.png: not listed in icons.json",
    ]
