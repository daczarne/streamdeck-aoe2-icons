import json
lazy from pathlib import Path

from PIL import Image

from aoe2_icons.build import VARIANTS, Variant, build_civ_emblems, display_name, fit

import pytest


BIG: Variant = Variant(size = "big", color = "color", longer_side = 136)
SMALL: Variant = Variant(size = "small", color = "color", longer_side = None)


def emblem(width: int, height: int, left: int, top: int) -> Image.Image:
    """
    Draw an emblem as the game's are drawn: an opaque shape on a transparent 104 px canvas.

    Args:
        width: The shape's width, in px.
        height: The shape's height, in px.
        left: The shape's distance from the canvas's left edge, in px.
        top: The shape's distance from the canvas's top edge, in px.

    Returns:
        The emblem.
    """

    image: Image.Image = Image.new(mode = "RGBA", size = (104, 104), color = (0, 0, 0, 0))
    image.paste(Image.new(mode = "RGBA", size = (width, height), color = (200, 30, 30, 255)), box = (left, top))
    return image


@pytest.fixture
def emblems(tmp_path: Path) -> Path:
    """
    Make a folder of two emblems, the Britons' and the Franks'.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The folder.
    """

    emblems: Path = tmp_path / "civ-emblems"
    emblems.mkdir()
    emblem(width = 60, height = 90, left = 20, top = 5).save(emblems / "britons.png")
    emblem(width = 80, height = 80, left = 12, top = 12).save(emblems / "franks.png")
    return emblems


def test_fit_scales_the_outlines_longer_side_and_centers_it() -> None:
    icon: Image.Image = fit(image = emblem(width = 20, height = 40, left = 3, top = 50), size = 136, canvas = 144)

    assert icon.size == (144, 144)
    assert icon.getchannel("A").getbbox() == (38, 4, 106, 140)


def test_fit_scales_a_wide_outline_by_its_width() -> None:
    icon: Image.Image = fit(image = emblem(width = 50, height = 25, left = 0, top = 0), size = 136, canvas = 144)

    assert icon.getchannel("A").getbbox() == (4, 38, 140, 106)


def test_fit_leaves_an_image_unscaled_without_a_size() -> None:
    icon: Image.Image = fit(image = emblem(width = 20, height = 40, left = 3, top = 50), size = None, canvas = 144)

    assert icon.getchannel("A").getbbox() == (62, 52, 82, 92)


def test_names_an_icon_from_its_emblems_file_name_and_its_variant() -> None:
    assert display_name(stem = "britons", variant = SMALL) == "Britons (small - color)"


def test_lists_the_variants_by_size_then_by_color() -> None:
    assert [(variant.size, variant.color) for variant in VARIANTS] == [("big", "color"), ("small", "color")]


def test_builds_an_icon_per_emblem_and_variant_and_lists_them_by_civilization(emblems: Path, tmp_path: Path) -> None:
    pack: Path = tmp_path / "pack"

    build_civ_emblems(emblems = emblems, pack = pack, variants = (BIG, SMALL))

    entries = json.loads((pack / "icons.json").read_text(encoding = "utf-8"))
    assert [entry["path"] for entry in entries] == [
        "britons-big-color.png",
        "britons-small-color.png",
        "franks-big-color.png",
        "franks-small-color.png",
    ]
    assert [entry["name"] for entry in entries] == [
        "Britons (big - color)",
        "Britons (small - color)",
        "Franks (big - color)",
        "Franks (small - color)",
    ]
    assert all(entry["tags"] == ["aoe2", "civilization", "emblem"] for entry in entries)
    assert sorted(file.name for file in (pack / "icons").iterdir()) == sorted(entry["path"] for entry in entries)
    for entry in entries:
        with Image.open(pack / "icons" / entry["path"]) as icon:
            assert icon.size == (144, 144)


def test_scales_each_variant_as_it_says(emblems: Path, tmp_path: Path) -> None:
    pack: Path = tmp_path / "pack"

    build_civ_emblems(emblems = emblems, pack = pack, variants = (BIG, SMALL))

    with Image.open(pack / "icons" / "britons-big-color.png") as icon:
        assert icon.getchannel("A").getbbox() == (26, 4, 117, 140)
    with Image.open(pack / "icons" / "britons-small-color.png") as icon:
        assert icon.getchannel("A").getbbox() == (42, 27, 102, 117)


def test_builds_the_packs_own_icon(emblems: Path, tmp_path: Path) -> None:
    pack: Path = tmp_path / "pack"

    build_civ_emblems(emblems = emblems, pack = pack, variants = (BIG, SMALL))

    with Image.open(pack / "icon.png") as icon:
        assert icon.size == (56, 56)


def test_removes_an_icon_whose_emblem_is_gone_and_keeps_the_manifest(emblems: Path, tmp_path: Path) -> None:
    pack: Path = tmp_path / "pack"
    (pack / "icons").mkdir(parents = True)
    (pack / "icons" / "indians-big-color.png").write_bytes(b"indians")
    (pack / "manifest.json").write_text("{}\n", encoding = "utf-8")

    build_civ_emblems(emblems = emblems, pack = pack, variants = (BIG, SMALL))

    assert not (pack / "icons" / "indians-big-color.png").exists()
    assert (pack / "manifest.json").read_text(encoding = "utf-8") == "{}\n"


def test_builds_the_same_bytes_every_time(emblems: Path, tmp_path: Path) -> None:
    build_civ_emblems(emblems = emblems, pack = tmp_path / "first", variants = (BIG, SMALL))
    build_civ_emblems(emblems = emblems, pack = tmp_path / "second", variants = (BIG, SMALL))

    for name in ("icons/britons-big-color.png", "icons/franks-small-color.png", "icon.png", "icons.json"):
        assert (tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()
