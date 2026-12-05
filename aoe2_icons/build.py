"""
Build the icon packs from the game's images: each pack's icons, its `icons.json` and its own icon.

`manifest.json` and `LICENSE.txt` are written by hand, and the build leaves them alone.

With `--check`, it builds every pack into a temporary folder instead, and checks that the committed pack holds the same
icons: the same files, the same `icons.json`, and the same pixels in every icon. Pixels, not bytes, since the same
pixels are compressed into different bytes on different systems.

Usage:
    uv run python -m aoe2_icons.build
    uv run python -m aoe2_icons.build --check
"""

import argparse
import json
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageMath

from aoe2_icons.images import IMAGES, REPOSITORY


CIV_EMBLEMS: Path = REPOSITORY / "com.daczarne.aoe2-civ-emblems.sdIconPack"
ICON_SIZE: int = 144
PACK_ICON_SIZE: int = 56
# The pack's own icon is the Britons' emblem, never the game's logo or icon, which would need a license of its own.
PACK_ICON_EMBLEM: str = "britons"
TAGS: tuple[str, ...] = ("aoe2", "civilization", "emblem")


@dataclass(frozen = True)
class Variant:
    """
    A version of every emblem the pack holds, such as big and in color.

    Attributes:
        size: The size's name, which the icon's name and file name carry.
        color: The color's name, which the icon's name and file name carry.
        gray: The weights the icon mixes red, green and blue by into a gray, in thousandths, or `None` to keep the
            emblem in color.
        longer_side: The length of the longer side of the emblem's outline on its icon, in px, or `None` to leave the
            emblem at the size the game draws it.
    """

    size: str
    color: str
    gray: tuple[int, int, int] | None
    longer_side: int | None


# The sizes, in the order the pack lists them, with the longer side of the emblem's outline on the icon, if it's scaled.
SIZES: tuple[tuple[str, int | None], ...] = (
    # Fills the key, with a margin of 4 px on the longer side.
    ("big", 136),
    # The game's own 104 px, unscaled, so the key's edges, which a Deck seen from an angle distorts, stay clear.
    ("small", None),
)
# The colors, in the order the pack lists them, with the weights each mixes red, green and blue by into a gray, in
# thousandths, if it's a gray (see `grayscale`). No gray suits every emblem, so the pack holds three, and whoever sets
# up a key picks the one that suits it.
COLORS: tuple[tuple[str, tuple[int, int, int] | None], ...] = (
    # As the game draws the emblem.
    ("color", None),
    # The standard luma (ITU-R 601-2, as Pillow weighs it), which weighs green the most, as the eye sees brightness,
    # such as the Britons' yellow lions on red.
    ("grayscale", (299, 587, 114)),
    # Weighs red over green and blue, so a red motif stands out of a dark field, such as the Huns' horse.
    ("grayscale-warm", (600, 300, 100)),
    # The red channel alone, as a red filter does in black-and-white photography: reds turn light, and blues and
    # greens dark, so a red and a blue that are as bright part, such as the Koreans' taegeuk, which the luma merges.
    ("grayscale-red", (1000, 0, 0)),
)
# Every size in every color, in the order the pack lists each emblem's icons: by size, then by color.
VARIANTS: tuple[Variant, ...] = tuple(
    Variant(size = size, color = color, gray = gray, longer_side = longer_side)
    for size, longer_side in SIZES
    for color, gray in COLORS
)


def fit(image: Image.Image, size: int | None, canvas: int) -> Image.Image:
    """
    Crop an image to its outline, scale it so that its longer side takes `size` px, and center it on a canvas.

    Args:
        image: The image, with an alpha channel.
        size: The length of the outline's longer side once scaled, in px, or `None` to leave the image unscaled.
        canvas: The length of the transparent square canvas's side, in px.

    Returns:
        The image on its canvas.
    """

    outline: tuple[int, int, int, int] | None = image.getchannel("A").getbbox()
    scaled: Image.Image = image.crop(outline) if outline is not None else image
    if size is not None:
        scale: float = size / max(scaled.size)
        scaled = scaled.resize(
            size = (round(scaled.width * scale), round(scaled.height * scale)),
            resample = Image.Resampling.LANCZOS,
        )
    result: Image.Image = Image.new(mode = "RGBA", size = (canvas, canvas), color = (0, 0, 0, 0))
    result.alpha_composite(scaled, dest = ((canvas - scaled.width) // 2, (canvas - scaled.height) // 2))
    return result


def grayscale(icon: Image.Image, weights: tuple[int, int, int]) -> Image.Image:
    """
    Turn an icon to grayscale, mixing each pixel's red, green and blue by their weights, and keeping its alpha.

    The mix is worked out in integers, rounded half up, rather than by Pillow's conversion with a matrix, which works
    in floating point: a mix that falls on a half could round one way on one system and the other way on another, and
    the build's check compares the icons' pixels across systems.

    Args:
        icon: The icon, with an alpha channel.
        weights: The weights of red, green and blue, in thousandths, which add up to 1000.

    Returns:
        The icon in grayscale, still with red, green and blue channels, each the gray, and its alpha.
    """

    red, green, blue = weights
    mixed: Image.Image = ImageMath.lambda_eval(
        lambda bands: (bands["r"] * red + bands["g"] * green + bands["b"] * blue + 500) / 1000,
        r = icon.getchannel("R"),
        g = icon.getchannel("G"),
        b = icon.getchannel("B"),
    )
    gray: Image.Image = mixed.convert("L")
    return Image.merge(mode = "RGBA", bands = (gray, gray, gray, icon.getchannel("A")))


def display_name(stem: str, variant: Variant) -> str:
    """
    Name an icon from its emblem's file name and its variant, as the Icon Library shows it.

    Args:
        stem: The emblem's file name, without its suffix, such as `britons`.
        variant: The icon's variant.

    Returns:
        The icon's name, such as `Britons (big - color)` or `Britons (big - grayscale warm)`.
    """

    return f"{stem.replace('_', ' ').title()} ({variant.size} - {variant.color.replace('-', ' ')})"


def build_civ_emblems(emblems: Path, pack: Path, variants: tuple[Variant, ...]) -> None:
    """
    Build the pack of the civilizations' emblems: an icon per emblem and variant, listed by civilization,
    alphabetically, and then by variant, in the order of `variants`. The pack's own icon is in color.

    The pack's `icons/` folder is replaced, so an icon whose emblem or variant is gone goes too.

    Args:
        emblems: The folder of the emblems taken from aoe2cm2.
        pack: The pack's folder.
        variants: The variants of every emblem.
    """

    icons: Path = pack / "icons"
    if icons.exists():
        shutil.rmtree(icons)
    icons.mkdir(parents = True)

    entries: list[dict[str, object]] = []
    for emblem in sorted(emblems.glob("*.png")):
        for variant in variants:
            path: str = f"{emblem.stem}-{variant.size}-{variant.color}.png"
            with Image.open(emblem) as image:
                icon: Image.Image = fit(image = image.convert("RGBA"), size = variant.longer_side, canvas = ICON_SIZE)
            if variant.gray is not None:
                icon = grayscale(icon = icon, weights = variant.gray)
            icon.save(icons / path)
            name: str = display_name(stem = emblem.stem, variant = variant)
            entries.append({"path": path, "name": name, "tags": list(TAGS)})

    (pack / "icons.json").write_text(json.dumps(entries, indent = 2) + "\n", encoding = "utf-8")

    with Image.open(emblems / f"{PACK_ICON_EMBLEM}.png") as image:
        fit(image = image.convert("RGBA"), size = PACK_ICON_SIZE, canvas = PACK_ICON_SIZE).save(pack / "icon.png")


def compare_icons(built: Path, committed: Path) -> str | None:
    """
    Compare an icon as built with the one committed, by their pixels.

    Args:
        built: The icon as built.
        committed: The icon committed.

    Returns:
        How the committed icon differs, or `None` if it shows the same pixels.
    """

    with Image.open(built) as new, Image.open(committed) as old:
        if (new.mode, new.size) != (old.mode, old.size):
            return f"{old.mode} {old.size[0]} x {old.size[1]} px, not {new.mode} {new.size[0]} x {new.size[1]} px"
        if new.tobytes() == old.tobytes():
            return None
        difference: Image.Image = ImageChops.difference(new, old)
        largest: int = max(difference.tobytes())
        return f"pixels differ, by up to {largest} levels of a channel, within {difference.getbbox()}"


def compare_packs(built: Path, committed: Path) -> list[str]:
    """
    Compare a pack as built with the one committed: its icons' files, its `icons.json`, and every icon's pixels.

    Args:
        built: The pack's folder as built.
        committed: The pack's folder committed.

    Returns:
        How the committed pack differs from the build, if it does.
    """

    problems: list[str] = []
    if not (committed / "icons.json").is_file():
        problems.append(f"{committed.name}/icons.json: missing")
    elif (built / "icons.json").read_bytes() != (committed / "icons.json").read_bytes():
        problems.append(f"{committed.name}/icons.json: differs from the build")

    built_icons: set[str] = {path.name for path in (built / "icons").iterdir()}
    committed_folder: Path = committed / "icons"
    committed_icons: set[str] = (
        {path.name for path in committed_folder.iterdir() if not path.name.startswith(".")}
        if committed_folder.is_dir() else set()
    )
    problems.extend(f"{committed.name}/icons/{name}: missing" for name in sorted(built_icons - committed_icons))
    problems.extend(f"{committed.name}/icons/{name}: not built" for name in sorted(committed_icons - built_icons))

    icons: list[str] = ["icon.png", *(f"icons/{name}" for name in sorted(built_icons & committed_icons))]
    for icon in icons:
        if not (committed / icon).is_file():
            problems.append(f"{committed.name}/{icon}: missing")
        elif (problem := compare_icons(built = built / icon, committed = committed / icon)) is not None:
            problems.append(f"{committed.name}/{icon}: {problem}")
    return problems


def main(argv: list[str] | None = None) -> int:
    """
    Build every pack, or check that the committed packs are what the build makes.

    Args:
        argv: The command line's arguments, or `None` to read them from `sys.argv`.

    Returns:
        The exit code: 0 when every pack was built, or matches its build, 1 otherwise.
    """

    parser = argparse.ArgumentParser(description = "Build the icon packs from the game's images.")
    parser.add_argument("--check", action = "store_true", help = "check the committed packs against a build instead")
    arguments: argparse.Namespace = parser.parse_args(argv)

    if not arguments.check:
        build_civ_emblems(emblems = IMAGES / "civ-emblems", pack = CIV_EMBLEMS, variants = VARIANTS)
        sys.stdout.write(f"Built {CIV_EMBLEMS.name}\n")
        return 0

    with tempfile.TemporaryDirectory() as folder:
        built: Path = Path(folder) / CIV_EMBLEMS.name
        build_civ_emblems(emblems = IMAGES / "civ-emblems", pack = built, variants = VARIANTS)
        problems: list[str] = compare_packs(built = built, committed = CIV_EMBLEMS)
    for problem in problems:
        sys.stderr.write(f"{problem}\n")
    if problems:
        return 1

    sys.stdout.write(f"{CIV_EMBLEMS.name} matches its build\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
