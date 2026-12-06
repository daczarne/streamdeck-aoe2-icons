"""
Build the icon packs from the game's images: each pack's icons, its `icons.json`, its own icon and its `LICENSE.txt`.

`manifest.json` is written by hand, and the build leaves it alone, but reads the pack's name, author and address from
it for the license.

With `--check`, it builds every pack into a temporary folder instead, and checks that each committed pack holds the
same icons: the same files, the same `icons.json` and `LICENSE.txt`, and the same pixels in every frame of every icon,
shown for as long. Pixels, not bytes, since the same pixels are compressed into different bytes on different systems.

Usage:
    uv run python -m aoe2_icons.build
    uv run python -m aoe2_icons.build --check
"""

import argparse
import json
import shutil
import sys
import tempfile
import textwrap
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageChops, ImageMath

from aoe2_icons.images import IMAGES, REPOSITORY


CIV_EMBLEMS: Path = REPOSITORY / "com.daczarne.aoe2-civ-emblems.sdIconPack"
UNIQUE_UNITS: Path = REPOSITORY / "com.daczarne.aoe2-unique-units.sdIconPack"
ICON_SIZE: int = 144
PACK_ICON_SIZE: int = 56
# The pack's own icon is the Britons' emblem, never the game's logo or icon, which would need a license of its own.
PACK_ICON_EMBLEM: str = "britons"
TAGS: tuple[str, ...] = ("aoe2", "civilization", "emblem")
UNIT_TAGS: tuple[str, ...] = ("aoe2", "civilization", "unit", "animated")
# The pack's own icon is the Britons' unit, facing left, as the emblems pack's is the Britons' emblem.
PACK_ICON_UNIT: str = "britons-left"
# The repository's license, which covers the code that builds the packs, and the packs' files that hold none of the
# game's images. Each pack's license repeats it, next to the notice the Game Content Usage Rules require.
CODE_LICENSE: Path = REPOSITORY / "LICENSE"
# The files the build writes as text, which the check compares byte for byte.
TEXT_FILES: tuple[str, ...] = ("icons.json", "LICENSE.txt")
# A license's paragraphs are wrapped at the width of the MIT license's lines.
LICENSE_WIDTH: int = 80
# The paragraphs of a pack's license before the MIT license, and after it, filled in with the pack's manifest.
LICENSE_BEFORE: tuple[str, ...] = (
    "This pack holds work under two sets of terms.",
    "== The pack ==",
    (
        "{author} made this pack, building its icons from the game's images with code published at the address "
        "above. That code, and the files of the pack that hold none of the game's images, such as its manifest, are "
        "MIT licensed, as follows. This license covers none of the game's images, nor the icons made from them."
    ),
)
LICENSE_AFTER: tuple[str, ...] = (
    "== The icons ==",
    (
        "Age of Empires II: Definitive Edition © Microsoft Corporation. {name} was created under Microsoft's \"Game "
        "Content Usage Rules\" using assets from Age of Empires II: Definitive Edition, and it is not endorsed by or "
        "affiliated with Microsoft."
    ),
    "Game Content Usage Rules: https://www.xbox.com/en-us/developers/rules",
    (
        "The {artwork} are Microsoft's, used under those rules, which keep this pack free: it isn't sold, and nothing "
        "is charged for it. Microsoft can revoke that permission at any time."
    ),
)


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


# The orientations of each unit, in the order the pack lists them.
ORIENTATIONS: tuple[str, ...] = ("left", "right")
# The sizes of each unit, in the order the pack lists them, with the longer side of the unit's outline on the icon, if
# it's scaled. The game draws the units at about 96 px: scaled to fill the key, they look pixelated, so the big size
# takes them only about a quarter further.
UNIT_SIZES: tuple[tuple[str, int | None], ...] = (
    ("big", 114),
    # The game's own pixels, unscaled.
    ("small", None),
)
# A GIF's pixels are transparent or opaque, nothing in between: a pixel at least this opaque is kept, and any other
# dropped.
VISIBLE_ALPHA: int = 128
OPAQUE: int = 255
# A pixel darker than this that isn't fully opaque is the unit's shadow. A key is too small to show it, and it would
# pull the unit off the icon's center, so it's dropped.
SHADOW_BRIGHTNESS: int = 40
# A GIF's palette holds 256 colors: the frames take 255, and the last is kept for transparency.
GIF_COLORS: int = 255
TRANSPARENT_INDEX: int = 255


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


def civilization_name(stem: str) -> str:
    """
    Name a civilization from its image's file name, as the Icon Library shows it.

    Args:
        stem: The image's file name, without its suffix, such as `britons` or `britons-left`.

    Returns:
        The civilization's name, such as `Britons`.
    """

    return stem.split("-", maxsplit = 1)[0].replace("_", " ").title()


def display_name(stem: str, variant: Variant) -> str:
    """
    Name an icon from its emblem's file name and its variant, as the Icon Library shows it.

    Args:
        stem: The emblem's file name, without its suffix, such as `britons`.
        variant: The icon's variant.

    Returns:
        The icon's name, such as `Britons (big - color)` or `Britons (big - grayscale warm)`.
    """

    return f"{civilization_name(stem = stem)} ({variant.size} - {variant.color.replace('-', ' ')})"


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


def read_frames(animation: Path) -> tuple[list[Image.Image], list[float]]:
    """
    Read every frame of an animation, and how long each one shows.

    Args:
        animation: The animation's file, such as an APNG.

    Returns:
        The frames, each as RGBA, and their durations, in ms.
    """

    frames: list[Image.Image] = []
    durations: list[float] = []
    with Image.open(animation) as image:
        for index in range(getattr(image, "n_frames", 1)):
            image.seek(index)
            frames.append(image.convert("RGBA"))
            durations.append(float(image.info.get("duration", 0)))
    return frames, durations


def drop_shadow(frame: Image.Image) -> Image.Image:
    """
    Make the unit's shadow transparent: every pixel darker than `SHADOW_BRIGHTNESS` that isn't fully opaque.

    Args:
        frame: The frame, as RGBA.

    Returns:
        The frame without the shadow.
    """

    dark: Image.Image = frame.convert("L").point([255 if level < SHADOW_BRIGHTNESS else 0 for level in range(256)])
    alpha: Image.Image = frame.getchannel("A")
    soft: Image.Image = alpha.point([255 if level < OPAQUE else 0 for level in range(256)])
    result: Image.Image = frame.copy()
    result.putalpha(ImageChops.subtract(alpha, ImageChops.multiply(dark, soft)))
    return result


def visible(frame: Image.Image) -> Image.Image:
    """
    Find the pixels of a frame a GIF keeps: those at least `VISIBLE_ALPHA` opaque.

    Args:
        frame: The frame, as RGBA.

    Returns:
        A mask, 255 where a pixel is kept and 0 where it's dropped.
    """

    return frame.getchannel("A").point([255 if level >= VISIBLE_ALPHA else 0 for level in range(256)])


def outline(frames: list[Image.Image]) -> tuple[int, int, int, int] | None:
    """
    Find the outline of an animation: the box around every frame's visible pixels.

    Args:
        frames: The frames, as RGBA.

    Returns:
        The box, as left, top, right and bottom, or `None` if no frame has a visible pixel.
    """

    boxes: list[tuple[int, int, int, int]] = [
        box for box in (visible(frame = frame).getbbox() for frame in frames) if box is not None
    ]
    if not boxes:
        return None
    return (
        min(box[0] for box in boxes),
        min(box[1] for box in boxes),
        max(box[2] for box in boxes),
        max(box[3] for box in boxes),
    )


def place(frames: list[Image.Image], size: int | None, canvas: int) -> list[Image.Image]:
    """
    Crop every frame of an animation to its outline, scale it so that the outline's longer side takes `size` px, and
    center it on a canvas. Every frame is cropped and placed alike, so the unit doesn't move from one to the next.

    Args:
        frames: The frames, as RGBA.
        size: The length of the outline's longer side once scaled, in px, or `None` to leave the frames unscaled.
        canvas: The length of the transparent square canvas's side, in px.

    Returns:
        The frames on their canvas.
    """

    box: tuple[int, int, int, int] = outline(frames = frames) or (0, 0, *frames[0].size)
    width, height = box[2] - box[0], box[3] - box[1]
    scale: float = 1 if size is None else size / max(width, height)
    scaled: tuple[int, int] = (round(width * scale), round(height * scale))
    placed: list[Image.Image] = []
    for frame in frames:
        unit: Image.Image = frame.crop(box)
        if size is not None:
            unit = unit.resize(size = scaled, resample = Image.Resampling.LANCZOS)
        result: Image.Image = Image.new(mode = "RGBA", size = (canvas, canvas), color = (0, 0, 0, 0))
        result.alpha_composite(unit, dest = ((canvas - scaled[0]) // 2, (canvas - scaled[1]) // 2))
        placed.append(result)
    return placed


def in_hundredths(durations: list[float]) -> list[int]:
    """
    Turn an animation's frame durations into a GIF's, which counts them in hundredths of a second.

    Each frame ends at its end in the animation, rounded to 10 ms, so the delays alternate where a duration falls
    between two, such as 30 and 40 ms for the game's 33.3, and every loop lasts as long as the animation's.

    Args:
        durations: How long each frame shows, in ms.

    Returns:
        The delays, in ms, each a multiple of 10.
    """

    delays: list[int] = []
    shown: int = 0
    end: float = 0
    for duration in durations:
        end += duration
        delays.append(round(end / 10) * 10 - shown)
        shown += delays[-1]
    return delays


def to_palette(frames: list[Image.Image]) -> list[Image.Image]:
    """
    Turn an animation's frames into a GIF's: one palette of `GIF_COLORS` colors, chosen from every frame, with
    `TRANSPARENT_INDEX` kept transparent, and no dithering.

    One palette keeps a color from changing between frames, the index kept for transparency keeps a frame with many
    colors from losing it, as a palette chosen for each frame would, and its background from flashing on the key, and
    without dithering, the unit doesn't shimmer.

    Args:
        frames: The frames, as RGBA, all of one size.

    Returns:
        The frames, in palette mode.
    """

    width, height = frames[0].size
    strip: Image.Image = Image.new(mode = "RGB", size = (width, height * len(frames)))
    for index, frame in enumerate(frames):
        strip.paste(frame.convert("RGB"), box = (0, index * height), mask = visible(frame = frame))
    palette: Image.Image = strip.quantize(
        colors = GIF_COLORS,
        method = Image.Quantize.MEDIANCUT,
        dither = Image.Dither.NONE,
    )
    colors: list[int] = (palette.getpalette() or [])[: GIF_COLORS * 3]
    palette.putpalette(colors + [0] * (256 * 3 - len(colors)))

    result: list[Image.Image] = []
    for frame in frames:
        indexed: Image.Image = frame.convert("RGB").quantize(palette = palette, dither = Image.Dither.NONE)
        indexed.paste(TRANSPARENT_INDEX, box = (0, 0, width, height), mask = ImageChops.invert(visible(frame = frame)))
        result.append(indexed)
    return result


def write_gif(frames: list[Image.Image], delays: list[int], file: Path) -> None:
    """
    Write an animation as a GIF that loops forever, and its first frame as the PNG of the same name next to it, which
    Stream Deck shows until the GIF plays.

    Args:
        frames: The frames, in palette mode, with `TRANSPARENT_INDEX` transparent.
        delays: How long each frame shows, in ms, each a multiple of 10.
        file: The GIF's file.
    """

    frames[0].save(
        file,
        save_all = True,
        append_images = frames[1:],
        duration = delays,
        loop = 0,
        disposal = 2,
        transparency = TRANSPARENT_INDEX,
        optimize = False,
    )
    still: Image.Image = frames[0].copy()
    still.info["transparency"] = TRANSPARENT_INDEX
    still.convert("RGBA").save(file.with_suffix(".png"))


def build_unique_units(
    units: Path,
    pack: Path,
    orientations: tuple[str, ...],
    sizes: tuple[tuple[str, int | None], ...],
) -> None:
    """
    Build the pack of the civilizations' unique units: an animated icon per unit, orientation and size, listed by
    civilization, alphabetically, then by orientation, in the order of `orientations`, then by size, in the order of
    `sizes`.

    Each icon is a GIF, with its first frame as a PNG of the same name next to it, which `icons.json` doesn't list. The
    pack's `icons/` folder is replaced, so an icon whose unit is gone goes too.

    Args:
        units: The folder of the animations taken from aoe2cm2, named after their civilization and orientation.
        pack: The pack's folder.
        orientations: The orientations of every unit.
        sizes: The sizes of every unit, each with the longer side of the unit's outline on the icon, if it's scaled.
    """

    icons: Path = pack / "icons"
    if icons.exists():
        shutil.rmtree(icons)
    icons.mkdir(parents = True)

    civilizations: list[str] = sorted(
        {animation.stem.rsplit("-", maxsplit = 1)[0] for animation in units.glob("*.apng")},
    )
    entries: list[dict[str, object]] = []
    for civilization in civilizations:
        for orientation in orientations:
            frames, durations = read_frames(animation = units / f"{civilization}-{orientation}.apng")
            unit: list[Image.Image] = [drop_shadow(frame = frame) for frame in frames]
            delays: list[int] = in_hundredths(durations = durations)
            for size, longer_side in sizes:
                path: str = f"{civilization}-{orientation}-{size}.gif"
                placed: list[Image.Image] = place(frames = unit, size = longer_side, canvas = ICON_SIZE)
                write_gif(frames = to_palette(frames = placed), delays = delays, file = icons / path)
                name: str = f"{civilization_name(stem = civilization)} ({orientation} - {size})"
                entries.append({"path": path, "name": name, "tags": list(UNIT_TAGS)})

    (pack / "icons.json").write_text(json.dumps(entries, indent = 2) + "\n", encoding = "utf-8")

    frames, _durations = read_frames(animation = units / f"{PACK_ICON_UNIT}.apng")
    first: Image.Image = drop_shadow(frame = frames[0])
    place(frames = [first], size = PACK_ICON_SIZE, canvas = PACK_ICON_SIZE)[0].save(pack / "icon.png")


def write_license(manifest: Path, code_license: Path, pack: Path, artwork: str) -> None:
    """
    Write a pack's `LICENSE.txt`: the repository's MIT license, for the code that builds the pack and the pack's files
    that hold none of the game's images, then the notice of the Game Content Usage Rules, for the game's images in its
    icons.

    Args:
        manifest: The pack's `manifest.json`, which names the pack, its author and its address.
        code_license: The repository's license.
        pack: The pack's folder.
        artwork: What the pack's icons show of the game, such as `emblems`.
    """

    members: dict[str, str] = json.loads(manifest.read_text(encoding = "utf-8"))

    def paragraphs(texts: tuple[str, ...]) -> str:
        """
        Fill in the paragraphs with the pack's manifest, and wrap each one.

        Args:
            texts: The paragraphs.

        Returns:
            The paragraphs, each followed by a blank line.
        """

        return "".join(
            textwrap.fill(
                text.format(name = members["Name"], author = members["Author"], artwork = artwork),
                width = LICENSE_WIDTH,
                break_long_words = False,
                break_on_hyphens = False,
            ) + "\n\n"
            for text in texts
        )

    text: str = (
        f"{members['Name']}\n{members['URL']}\n\n"
        + paragraphs(texts = LICENSE_BEFORE)
        + code_license.read_text(encoding = "utf-8")
        + "\n"
        + paragraphs(texts = LICENSE_AFTER).removesuffix("\n")
    )
    pack.mkdir(parents = True, exist_ok = True)
    (pack / "LICENSE.txt").write_text(text, encoding = "utf-8")


def compare_icons(built: Path, committed: Path) -> str | None:
    """
    Compare an icon as built with the one committed, by their pixels: every frame of an animated icon, and how long
    each one shows.

    Args:
        built: The icon as built.
        committed: The icon committed.

    Returns:
        How the committed icon differs, or `None` if it shows the same pixels.
    """

    with Image.open(built) as new, Image.open(committed) as old:
        if (new.mode, new.size) != (old.mode, old.size):
            return f"{old.mode} {old.size[0]} x {old.size[1]} px, not {new.mode} {new.size[0]} x {new.size[1]} px"
        new_frames: int = getattr(new, "n_frames", 1)
        old_frames: int = getattr(old, "n_frames", 1)
        if new_frames != old_frames:
            return f"{old_frames} frames, not {new_frames}"
        for index in range(new_frames):
            new.seek(index)
            old.seek(index)
            where: str = f"frame {index}: " if new_frames > 1 else ""
            if new.info.get("duration") != old.info.get("duration"):
                return f"{where}shows for {old.info.get('duration')} ms, not {new.info.get('duration')}"
            # An animation's frames are compared as they show, since their palettes can differ.
            new_frame: Image.Image = new.convert("RGBA") if new_frames > 1 else new
            old_frame: Image.Image = old.convert("RGBA") if new_frames > 1 else old
            if new_frame.tobytes() == old_frame.tobytes():
                continue
            difference: Image.Image = ImageChops.difference(new_frame, old_frame)
            largest: int = max(difference.tobytes())
            return f"{where}pixels differ, by up to {largest} levels of a channel, within {difference.getbbox()}"
        return None


def compare_packs(built: Path, committed: Path) -> list[str]:
    """
    Compare a pack as built with the one committed: its icons' files, the text files the build wrote, such as its
    `icons.json`, and every icon's pixels.

    Args:
        built: The pack's folder as built.
        committed: The pack's folder committed.

    Returns:
        How the committed pack differs from the build, if it does.
    """

    problems: list[str] = []
    for name in TEXT_FILES:
        if not (built / name).is_file():
            continue
        if not (committed / name).is_file():
            problems.append(f"{committed.name}/{name}: missing")
        elif (built / name).read_bytes() != (committed / name).read_bytes():
            problems.append(f"{committed.name}/{name}: differs from the build")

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


def build_packs(root: Path) -> list[str]:
    """
    Build every pack into a folder: the repository's root, or a temporary folder to check the committed packs against.

    Args:
        root: The folder each pack's folder is built in.

    Returns:
        The packs' folders' names.
    """

    build_civ_emblems(emblems = IMAGES / "civ-emblems", pack = root / CIV_EMBLEMS.name, variants = VARIANTS)
    build_unique_units(
        units = IMAGES / "units-animated",
        pack = root / UNIQUE_UNITS.name,
        orientations = ORIENTATIONS,
        sizes = UNIT_SIZES,
    )
    for pack, artwork in ((CIV_EMBLEMS, "emblems"), (UNIQUE_UNITS, "units")):
        write_license(
            manifest = pack / "manifest.json",
            code_license = CODE_LICENSE,
            pack = root / pack.name,
            artwork = artwork,
        )
    return [CIV_EMBLEMS.name, UNIQUE_UNITS.name]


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
        for name in build_packs(root = REPOSITORY):
            sys.stdout.write(f"Built {name}\n")
        return 0

    problems: list[str] = []
    with tempfile.TemporaryDirectory() as folder:
        names: list[str] = build_packs(root = Path(folder))
        for name in names:
            problems.extend(compare_packs(built = Path(folder) / name, committed = REPOSITORY / name))
    for problem in problems:
        sys.stderr.write(f"{problem}\n")
    if problems:
        return 1

    for name in names:
        sys.stdout.write(f"{name} matches its build\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
