lazy from pathlib import Path

from aoe2_icons.link import NotALinkError, find_packs, link_pack

import pytest


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    """
    Make a pack's folder in a repository.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The pack's folder.
    """

    pack: Path = tmp_path / "repository" / "com.example.emblems.sdIconPack"
    pack.mkdir(parents = True)
    return pack


@pytest.fixture
def icon_packs(tmp_path: Path) -> Path:
    """
    Make an empty icon packs folder, as Stream Deck's.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The folder.
    """

    icon_packs: Path = tmp_path / "IconPacks"
    icon_packs.mkdir()
    return icon_packs


def test_finds_the_packs_at_the_root_of_the_repository(pack: Path) -> None:
    (pack.parent / "docs").mkdir()
    (pack.parent / "notes.sdIconPack").write_text("not a folder", encoding = "utf-8")

    assert find_packs(repository = pack.parent) == [pack]


def test_links_a_pack(pack: Path, icon_packs: Path) -> None:
    link_pack(pack = pack, icon_packs = icon_packs, unlink = False)

    assert (icon_packs / pack.name).readlink() == pack.resolve()


def test_replaces_a_link_whose_folder_is_gone(pack: Path, icon_packs: Path) -> None:
    (icon_packs / pack.name).symlink_to(pack.parent / "gone", target_is_directory = True)

    link_pack(pack = pack, icon_packs = icon_packs, unlink = False)

    assert (icon_packs / pack.name).readlink() == pack.resolve()


def test_never_replaces_an_installed_pack(pack: Path, icon_packs: Path) -> None:
    (icon_packs / pack.name).mkdir()
    (icon_packs / pack.name / "manifest.json").write_text("{}\n", encoding = "utf-8")

    with pytest.raises(NotALinkError, match = "is not a link"):
        link_pack(pack = pack, icon_packs = icon_packs, unlink = False)

    assert (icon_packs / pack.name / "manifest.json").exists()


def test_unlinks_a_pack_and_leaves_its_folder(pack: Path, icon_packs: Path) -> None:
    link_pack(pack = pack, icon_packs = icon_packs, unlink = False)

    message: str = link_pack(pack = pack, icon_packs = icon_packs, unlink = True)

    assert message == f"Unlinked {pack.name}"
    assert not (icon_packs / pack.name).is_symlink()
    assert pack.is_dir()


def test_says_so_when_unlinking_a_pack_that_was_not_linked(pack: Path, icon_packs: Path) -> None:
    assert link_pack(pack = pack, icon_packs = icon_packs, unlink = True) == f"{pack.name} was not linked"
