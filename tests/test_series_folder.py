import os

import pytest

import mylar
from mylar import series_folder


@pytest.fixture(autouse=True)
def quiet_logger(monkeypatch):
    # Mylar's logger needs a level, which only a running Mylar sets
    monkeypatch.setattr(mylar, 'LOG_LEVEL', 0)


FORMAT = '$Year/$Series $VolumeN ($Year) [$Type]'


def target(location, old='2026', new='2026', folder_format=FORMAT, space=' '):
    return series_folder.year_move_target(location, '/c', folder_format, old, new, space)


@pytest.mark.unit
def test_moves_placeholder_folder_after_earlier_year_fix():
    assert target('/c/2099/Babylon Cove (2099)') == '/c/2026/Babylon Cove (2026)'


@pytest.mark.unit
def test_moves_folder_when_year_changes():
    assert target('/c/2025/Babylon Cove (2025)', old='2025') == '/c/2026/Babylon Cove (2026)'


@pytest.mark.unit
def test_keeps_older_mismatch():
    assert target('/c/2024/Babylon Cove (2024)', old='2025') is None


@pytest.mark.unit
@pytest.mark.parametrize('new', ['2099', '', None, '0000-', '26'])
def test_keeps_folder_without_real_new_year(new):
    assert target('/c/2025/Babylon Cove (2025)', old='2025', new=new) is None


@pytest.mark.unit
def test_keeps_folder_already_at_new_year():
    assert target('/c/2026/Babylon Cove (2026)', old='2025') is None


@pytest.mark.unit
def test_finishes_half_moved_folder():
    # The top folder already has Mylar's year, and the name still has an older one
    assert target('/c/2012/Avengers v5 (2013)', old='2012', new='2012') == '/c/2012/Avengers v5 (2012)'
    assert target('/c/2022/Wonder Woman Historia The Amazons (2021)', old='2022', new='2022') == \
        '/c/2022/Wonder Woman Historia The Amazons (2022)'


@pytest.mark.unit
def test_moves_split_folder_when_year_changes():
    assert target('/c/2024/Babylon Cove (2023)', old='2024', new='2025') == '/c/2025/Babylon Cove (2025)'


@pytest.mark.unit
def test_keeps_split_folder_without_a_known_year():
    assert target('/c/2013/Babylon Cove (2014)', old='2012', new='2012') is None


@pytest.mark.unit
def test_keeps_folder_that_does_not_match():
    assert target('/c/Babylon Cove (2099)') is None
    assert target('/c/2099/Babylon Cove') is None
    assert target('/elsewhere/2099/Babylon Cove (2099)') is None
    assert target('/c/2099/Babylon Cove (2099)', folder_format='$Series') is None


@pytest.mark.unit
@pytest.mark.parametrize('name', [
    'Dread the Hall H 2026',
    'Grimm Fairy Tales 2026 Swimsuit Special',
    'Rocket Raccoon & Groot',
    'Street Fighter Masters Akuma vs. Ryu',
    'C++ (Annual) [One-Shot]',
])
def test_handles_special_names(name):
    location = '/c/2099/%s (2099)' % name
    assert target(location) == '/c/2026/%s (2026)' % name


@pytest.mark.unit
def test_accepts_trailing_slash_and_spaced_year():
    assert target('/c/2025/Babylon Cove (2025)/', old=' 2025') == '/c/2026/Babylon Cove (2026)'


@pytest.mark.unit
def test_moves_folder_with_files(tmp_path):
    source = tmp_path / '2099' / 'Babylon Cove (2099)'
    source.mkdir(parents=True)
    (source / 'Babylon Cove 001 (2026).cbz').write_bytes(b'comic')
    new = tmp_path / '2026' / 'Babylon Cove (2026)'
    assert series_folder.move_series_folder(str(source), str(new)) == str(new)
    assert (new / 'Babylon Cove 001 (2026).cbz').read_bytes() == b'comic'
    assert not source.exists()


@pytest.mark.unit
def test_refuses_existing_target(tmp_path):
    source = tmp_path / 'old'
    source.mkdir()
    (source / 'a.cbz').write_bytes(b'a')
    new = tmp_path / 'new'
    new.mkdir()
    (new / 'b.cbz').write_bytes(b'b')
    assert series_folder.move_series_folder(str(source), str(new)) is None
    assert sorted(os.listdir(source)) == ['a.cbz']
    assert sorted(os.listdir(new)) == ['b.cbz']


@pytest.mark.unit
def test_missing_source_only_changes_path(tmp_path):
    new = tmp_path / '2026' / 'Babylon Cove (2026)'
    result = series_folder.move_series_folder(str(tmp_path / 'gone'), str(new))
    assert result == str(new)
    assert not new.exists()


@pytest.mark.unit
def test_failed_move_keeps_old_path(tmp_path):
    source = tmp_path / 'old'
    source.mkdir()
    # A file where the new year folder should be
    (tmp_path / '2026').write_bytes(b'')
    new = tmp_path / '2026' / 'Babylon Cove (2026)'
    assert series_folder.move_series_folder(str(source), str(new)) is None
    assert source.exists()


@pytest.mark.unit
@pytest.mark.parametrize('folder', [
    'Iron Man v4 (2025)',
    'The Sandman Special (2025)',
    'Watchmen Annotated (2025) [HC]',
    'Love Unlimited Infinity Comic (2025) [Digital]',
])
def test_ignores_other_fields_and_keeps_them(folder):
    # Type and volume in old folders often differ from what the format gives today
    assert target('/c/2025/' + folder, old='2025') == '/c/2026/' + folder.replace('2025', '2026')


@pytest.mark.unit
def test_moves_with_default_format():
    assert target('/c/Babylon Cove (2025)', old='2025', folder_format='$Series ($Year)') == '/c/Babylon Cove (2026)'


@pytest.mark.unit
def test_moves_with_volume_year():
    assert target('/c/Babylon Cove V2025', old='2025', folder_format='$Series $VolumeY') == '/c/Babylon Cove V2026'


@pytest.mark.unit
def test_moves_with_replaced_spaces():
    assert target('/c/2025/Babylon_Cove_(2025)', old='2025', space='_') == '/c/2026/Babylon_Cove_(2026)'


@pytest.mark.unit
def test_refuses_target_that_differs_only_in_case(tmp_path, monkeypatch):
    source = tmp_path / '2015' / 'Dark Horse Presents v2 (2015)'
    source.mkdir(parents=True)
    year = tmp_path / '2016'
    year.mkdir()
    new = year / 'Dark Horse Presents v2 (2016)'
    # A case-sensitive filesystem, as on the NAS, where only the case differs
    monkeypatch.setattr(series_folder.os.path, 'lexists', lambda path: False)
    monkeypatch.setattr(series_folder.os, 'listdir', lambda path: ['Dark Horse Presents V2 (2016)'])
    assert series_folder.move_series_folder(str(source), str(new)) is None
    assert source.exists()
