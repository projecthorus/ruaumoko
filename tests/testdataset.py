from array import array
from pathlib import Path

import pytest

from ruaumoko import Dataset

MOCK = Path(__file__).parent / "mock-data" / "dem-dataset"
FULL = Path(__file__).resolve().parents[1] / "dataset" / "ruaumoko-dataset"


def test_mock_elevations():
    ds = Dataset(MOCK, expected_res=(20, 10))
    assert ds.get(-34.93, 138.6) == 177
    assert ds.get(27.988, 86.925) == 4543
    assert ds.get(51.5, 359.88) == 28


def test_grid_edges(tmp_path):
    # Unique signed samples distinguish overlapping tile edges.
    path = tmp_path / "grid"
    path.write_bytes(array("h", range(-100, 188)).tobytes())
    ds = Dataset(path, (4, 3))
    assert ds.get(90, 180) == -100
    assert ds.get(90, 179.9999) == -100
    assert ds.get(90, 190) == -99  # Half a column rounds up.
    assert ds.get(45, 240) == -100 + 7 * 12
    assert ds.get(0, 0) == -100 + 15 * 12
    assert ds.get(-90, 180) == -100 + 18 * 12 + 8
    assert ds.get(-89.9999, 179.9999) == ds.get(-90, 180)


@pytest.mark.parametrize("lat,lng", [
    (-91, 0), (91, 0), (0, -1), (0, 360), (float("nan"), 0),
    (0, float("nan")), (float("inf"), 0),
])
def test_invalid_coordinates(lat, lng):
    with pytest.raises(ValueError):
        Dataset(MOCK, (20, 10)).get(lat, lng)


@pytest.mark.parametrize("resolution", [(1, 10), (20, 0), (20.0, 10), (21, 10), (19, 10)])
def test_invalid_dimensions_or_size(resolution):
    with pytest.raises(ValueError):
        Dataset(MOCK, resolution)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        Dataset(tmp_path / "missing")


@pytest.mark.skipif(not FULL.is_file(), reason="Local elevation dataset unavailable")
def test_full_dataset():
    ds = Dataset(FULL)
    assert ds.get(-34.93, 138.6) == 59
    assert ds.get(27.988, 86.925) == 8703
    assert ds.get(51.5, 359.88) == 7
    assert ds.get(-90, 180) == 2772
