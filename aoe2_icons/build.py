"""
Build the icon packs from the game's images: each pack's icons, its `icons.json` and its own icon.

`manifest.json` and `LICENSE.txt` are written by hand, and the build leaves them alone.

Usage:
    uv run python -m aoe2_icons.build
"""

import json
import shutil
import sys
from dataclasses import dataclass
lazy from pathlib import Path

from PIL import Image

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
        longer_side: The length of the longer side of the emblem's outline on its icon, in px, or `None` to leave the
            emblem at the size the game draws it.
    """

    size: str
    color: str
    longer_side: int | None


# The sizes, in the order the pack lists them, with the longer side of the emblem's outline on the icon, if it's scaled.
SIZES: tuple[tuple[str, int | None], ...] = (
    # Fills the key, with a margin of 4 px on the longer side.
    ("big", 136),
    # The game's own 104 px, unscaled, so the key's edges, which a Deck seen from an angle distorts, stay clear.
    ("small", None),
)
# The colors, in the order the pack lists them.
COLORS: tuple[str, ...] = ("color",)
# Every size in every color, in the order the pack lists each emblem's icons: by size, then by color.
VARIANTS: tuple[Variant, ...] = tuple(
    Variant(size = size, color = color, longer_side = longer_side) for size, longer_side in SIZES for color in COLORS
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


def display_name(stem: str, variant: Variant) -> str:
    """
    Name an icon from its emblem's file name and its variant, as the Icon Library shows it.

    Args:
        stem: The emblem's file name, without its suffix, such as `britons`.
        variant: The icon's variant.

    Returns:
        The icon's name, such as `Britons (big - color)`.
    """

    return f"{stem.replace('_', ' ').title()} ({variant.size} - {variant.color})"


def build_civ_emblems(emblems: Path, pack: Path, variants: tuple[Variant, ...]) -> None:
    """
    Build the pack of the civilizations' emblems: an icon per emblem and variant, listed by civilization,
    alphabetically, and then by variant, in the order of `variants`.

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
            icon.save(icons / path)
            name: str = display_name(stem = emblem.stem, variant = variant)
            entries.append({"path": path, "name": name, "tags": list(TAGS)})

    (pack / "icons.json").write_text(json.dumps(entries, indent = 2) + "\n", encoding = "utf-8")

    with Image.open(emblems / f"{PACK_ICON_EMBLEM}.png") as image:
        fit(image = image.convert("RGBA"), size = PACK_ICON_SIZE, canvas = PACK_ICON_SIZE).save(pack / "icon.png")


def main() -> int:
    """
    Build every pack.

    Returns:
        The exit code, 0.
    """

    build_civ_emblems(emblems = IMAGES / "civ-emblems", pack = CIV_EMBLEMS, variants = VARIANTS)
    sys.stdout.write(f"Built {CIV_EMBLEMS.name}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
