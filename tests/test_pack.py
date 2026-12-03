import zipfile
lazy from pathlib import Path

from aoe2_icons.pack import write_package

import pytest


@pytest.fixture
def pack(tmp_path: Path) -> Path:
    """
    Make a pack's folder, with a manifest, an icon and a hidden file Finder leaves.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The pack's folder.
    """

    pack: Path = tmp_path / "repository" / "com.example.emblems.sdIconPack"
    (pack / "icons").mkdir(parents = True)
    (pack / "manifest.json").write_text('{"Name": "Emblems"}\n', encoding = "utf-8")
    (pack / "icons" / "britons-big-color.png").write_bytes(b"britons")
    (pack / "icons" / ".DS_Store").write_bytes(b"finder")
    return pack


@pytest.fixture
def release(tmp_path: Path) -> Path:
    """
    Make an empty release folder.

    Args:
        tmp_path: The test's temporary folder.

    Returns:
        The folder.
    """

    release: Path = tmp_path / "release"
    release.mkdir()
    return release


def test_names_the_package_after_the_pack(pack: Path, release: Path) -> None:
    assert write_package(pack = pack, release = release) == release / "com.example.emblems.streamDeckIconPack"


def test_holds_the_packs_folder_sorted_without_hidden_files(pack: Path, release: Path) -> None:
    with zipfile.ZipFile(write_package(pack = pack, release = release)) as archive:
        assert archive.testzip() is None
        assert archive.namelist() == [
            "com.example.emblems.sdIconPack/",
            "com.example.emblems.sdIconPack/icons/",
            "com.example.emblems.sdIconPack/icons/britons-big-color.png",
            "com.example.emblems.sdIconPack/manifest.json",
        ]
        assert archive.read("com.example.emblems.sdIconPack/manifest.json") == b'{"Name": "Emblems"}\n'


def test_dates_every_entry_alike_with_unix_permissions(pack: Path, release: Path) -> None:
    with zipfile.ZipFile(write_package(pack = pack, release = release)) as archive:
        infos: list[zipfile.ZipInfo] = archive.infolist()

    assert all(info.date_time == (1980, 1, 1, 0, 0, 0) for info in infos)
    assert [info.external_attr >> 16 for info in infos] == [0o040755, 0o040755, 0o100644, 0o100644]


def test_writes_the_same_bytes_every_time(pack: Path, release: Path) -> None:
    first: bytes = write_package(pack = pack, release = release).read_bytes()
    (pack / "manifest.json").touch()

    assert write_package(pack = pack, release = release).read_bytes() == first
