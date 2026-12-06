import json
lazy from pathlib import Path

from PIL import Image

from aoe2_icons.build import (
    TRANSPARENT_INDEX,
    build_unique_units,
    compare_packs,
    drop_shadow,
    in_hundredths,
    outline,
    to_palette,
    write_gif,
)

import pytest


BIG_SIDE: int = 114
ORIENTATIONS: tuple[str, ...] = ("left", "right")
SIZES: tuple[tuple[str, int | None], ...] = (("big", BIG_SIDE), ("small", None))
UNIT: tuple[int, int, int, int] = (200, 30, 30, 255)
SHADOW: tuple[int, int, int, int] = (10, 10, 10, 100)
FRAMES: int = 3
PALETTE_SIZE: int = 256


def unit_frame(step: int) -> Image.Image:
    """
    Draw a frame of a unit as the game's are drawn: an opaque unit on a transparent 96 px canvas, with a soft dark
    shadow reaching far to its left, and a faint edge on its right.

    Args:
        step: How far the unit has moved down from the first frame, in px.

    Returns:
        The frame.
    """

    frame: Image.Image = Image.new(mode = "RGBA", size = (96, 96), color = (0, 0, 0, 0))
    frame.paste(Image.new(mode = "RGBA", size = (20, 40), color = UNIT), box = (40, 20 + step))
    frame.paste(Image.new(mode = "RGBA", size = (40, 6), color = SHADOW), box = (0, 60 + step))
    frame.paste(Image.new(mode = "RGBA", size = (2, 40), color = (200, 30, 30, 60)), box = (60, 20 + step))
    return frame


def write_animation(file: Path) -> None:
    """
    Write a unit's animation as an APNG of three frames, at the game's 33 ms a frame.

    Args:
        file: The animation's file.
    """

    frames: list[Image.Image] = [unit_frame(step = step) for step in range(FRAMES)]
    frames[0].save(file, format = "PNG", save_all = True, append_images = frames[1:], duration = 33, loop = 0)


@pytest.fixture
def units(tmp_path: Path) -> Path:
    """
    Make a folder of the Britons' and the Franks' units, each facing left and right.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The folder.
    """

    units: Path = tmp_path / "units-animated"
    units.mkdir()
    for civilization in ("britons", "franks"):
        for orientation in ORIENTATIONS:
            write_animation(file = units / f"{civilization}-{orientation}.apng")
    return units


@pytest.fixture
def pack(units: Path, tmp_path: Path) -> Path:
    """
    Build the units pack from the folder of units.

    Args:
        units: The folder of units.
        tmp_path: The test's temporary folder.

    Returns:
        The pack's folder.
    """

    pack: Path = tmp_path / "pack"
    build_unique_units(units = units, pack = pack, orientations = ORIENTATIONS, sizes = SIZES)
    return pack


def frames_of(gif: Path) -> tuple[list[Image.Image], list[int]]:
    """
    Read every frame of a GIF, as it shows, and how long each one shows.

    Args:
        gif: The GIF's file.

    Returns:
        The frames, as RGBA, and their delays, in ms.
    """

    frames: list[Image.Image] = []
    delays: list[int] = []
    with Image.open(gif) as image:
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            frames.append(image.convert("RGBA"))
            delays.append(image.info["duration"])
    return frames, delays


def test_delays_keep_the_animations_pace_in_hundredths_of_a_second() -> None:
    assert in_hundredths(durations = [100 / 3] * 6) == [30, 40, 30, 30, 40, 30]
    assert sum(in_hundredths(durations = [100 / 3] * 60)) == round(100 / 3 * 60)


def test_drops_only_the_dark_pixels_that_are_not_fully_opaque() -> None:
    frame: Image.Image = Image.new(mode = "RGBA", size = (3, 1))
    frame.putpixel((0, 0), (10, 10, 10, 100))
    frame.putpixel((1, 0), (10, 10, 10, 255))
    frame.putpixel((2, 0), (200, 30, 30, 100))

    dropped: Image.Image = drop_shadow(frame = frame)

    assert [dropped.getchannel("A").getpixel((x, 0)) for x in range(3)] == [0, 255, 100]


def test_finds_the_outline_of_every_frame_without_the_shadow_or_faint_edges() -> None:
    frames: list[Image.Image] = [drop_shadow(frame = unit_frame(step = step)) for step in range(FRAMES)]

    assert outline(frames = frames) == (40, 20, 60, 62)


def test_lists_an_animated_icon_per_unit_by_civilization_then_orientation_then_size(pack: Path) -> None:
    entries = json.loads((pack / "icons.json").read_text(encoding = "utf-8"))

    assert [entry["path"] for entry in entries] == [
        "britons-left-big.gif",
        "britons-left-small.gif",
        "britons-right-big.gif",
        "britons-right-small.gif",
        "franks-left-big.gif",
        "franks-left-small.gif",
        "franks-right-big.gif",
        "franks-right-small.gif",
    ]
    assert entries[0]["name"] == "Britons (left - big)"
    assert entries[3]["name"] == "Britons (right - small)"
    assert all(entry["tags"] == ["aoe2", "civilization", "unit", "animated"] for entry in entries)


def test_writes_each_icon_as_a_looping_gif_at_the_games_pace_with_its_still(pack: Path) -> None:
    gif: Path = pack / "icons" / "britons-left-small.gif"

    frames, delays = frames_of(gif = gif)

    assert len(frames) == FRAMES
    assert delays == [30, 40, 30]
    with Image.open(gif) as image:
        assert image.size == (144, 144)
        assert image.info["loop"] == 0
    with Image.open(gif.with_suffix(".png")) as still:
        assert still.size == (144, 144)
        assert still.convert("RGBA").tobytes() == frames[0].tobytes()


def test_keeps_every_frames_background_transparent_and_its_pixels_opaque_or_not(pack: Path) -> None:
    for gif in (pack / "icons").glob("*.gif"):
        frames, _delays = frames_of(gif = gif)
        for frame in frames:
            assert frame.getchannel("A").getpixel((0, 0)) == 0
            assert set(frame.getchannel("A").getextrema()) <= {0, 255}


def test_keeps_the_background_transparent_in_a_frame_of_many_colors() -> None:
    frame: Image.Image = Image.new(mode = "RGBA", size = (144, 144), color = (0, 0, 0, 0))
    for x in range(20, 124):
        for y in range(20, 124):
            frame.putpixel((x, y), (x * 2, y * 2, (x + y) % 256, 255))

    indexed: list[Image.Image] = to_palette(frames = [frame, frame])

    assert len(set(frame.convert("RGB").get_flattened_data())) > PALETTE_SIZE
    assert all(image.getpixel((0, 0)) == TRANSPARENT_INDEX for image in indexed)


def test_centers_the_unit_without_its_shadow_and_scales_the_big_size(pack: Path) -> None:
    small, _delays = frames_of(gif = pack / "icons" / "britons-left-small.gif")
    big, _delays = frames_of(gif = pack / "icons" / "britons-left-big.gif")

    left, top, right, bottom = outline(frames = small) or (0, 0, 0, 0)
    assert (right - left, bottom - top) == (20, 42)
    assert abs(left - (144 - right)) <= 1
    assert abs(top - (144 - bottom)) <= 1
    left, top, right, bottom = outline(frames = big) or (0, 0, 0, 0)
    assert bottom - top == BIG_SIDE
    assert abs(left - (144 - right)) <= 1


def test_builds_the_packs_own_icon(pack: Path) -> None:
    with Image.open(pack / "icon.png") as icon:
        assert icon.size == (56, 56)


def test_writes_the_same_gif_every_time(units: Path, tmp_path: Path) -> None:
    build_unique_units(units = units, pack = tmp_path / "first", orientations = ORIENTATIONS, sizes = SIZES)
    build_unique_units(units = units, pack = tmp_path / "second", orientations = ORIENTATIONS, sizes = SIZES)

    for name in ("icons/franks-right-big.gif", "icons/franks-right-big.png", "icon.png", "icons.json"):
        assert (tmp_path / "first" / name).read_bytes() == (tmp_path / "second" / name).read_bytes()


def test_reports_a_frame_whose_pixels_or_delay_differ(units: Path, pack: Path, tmp_path: Path) -> None:
    built: Path = tmp_path / "built" / "pack"
    build_unique_units(units = units, pack = built, orientations = ORIENTATIONS, sizes = SIZES)
    frames, delays = frames_of(gif = pack / "icons" / "franks-left-small.gif")
    frames[1].putpixel((0, 0), UNIT)
    write_gif(frames = to_palette(frames = frames), delays = delays, file = pack / "icons" / "franks-left-small.gif")
    frames, _delays = frames_of(gif = pack / "icons" / "franks-right-small.gif")
    write_gif(
        frames = to_palette(frames = frames),
        delays = [30, 30, 40],
        file = pack / "icons" / "franks-right-small.gif",
    )

    assert compare_packs(built = built, committed = pack) == [
        (
            "pack/icons/franks-left-small.gif: frame 1: pixels differ, by up to 255 levels of a channel, "
            "within (0, 0, 1, 1)"
        ),
        "pack/icons/franks-right-small.gif: frame 1: shows for 30 ms, not 40",
    ]
