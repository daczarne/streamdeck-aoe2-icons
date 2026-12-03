"""
Check the game's images against the record of where each one came from.

Usage:
    uv run python -m aoe2_icons.check
"""

import sys

from aoe2_icons.images import IMAGE_SETS, IMAGES, check_images


def main() -> int:
    """
    Check the images, and report what's wrong.

    Returns:
        The exit code: 0 when the images match their record, 1 otherwise.
    """

    problems: list[str] = check_images(images = IMAGES, image_sets = IMAGE_SETS)
    for problem in problems:
        sys.stderr.write(f"{problem}\n")
    if problems:
        return 1

    sys.stdout.write("The images match their record\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
