from io import BytesIO
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import numpy as np
import pytest
import tifffile

from ruaumoko import download

DATA = Path(__file__).parent / "mock-data"


@pytest.mark.parametrize("flag", ["-v", "--verbose"])
def test_compose_restart(tmp_path, monkeypatch, capsys, flag):
    target = tmp_path / "dataset"
    target.write_bytes((DATA / "dem-dataset").read_bytes())
    monkeypatch.setattr(download, "Dataset", SimpleNamespace(
        default_location=str(target), default_res=(20, 10)))
    monkeypatch.setattr(download, "urlopen", lambda *a, **kw: pytest.fail("Unexpected download"))
    monkeypatch.setattr("sys.argv", ["ruaumoko-download", flag])
    assert download.main() is None
    assert "Skipping download" in capsys.readouterr().err


def test_incomplete_dataset(tmp_path, monkeypatch, capsys):
    target = tmp_path / "dataset"
    target.write_bytes(b"original")
    monkeypatch.setattr("sys.argv", ["ruaumoko-download", "-v", str(target)])
    with pytest.raises(SystemExit) as exc:
        download.main()
    assert exc.value.code == 1
    assert "--force" in capsys.readouterr().err
    assert target.read_bytes() == b"original"


def test_failed_replacement(tmp_path, monkeypatch):
    target = tmp_path / "dataset"
    target.write_bytes(b"original")
    monkeypatch.setattr(download, "urlopen", lambda *a, **kw: BytesIO(b"bad zip"))
    with pytest.raises(download.BadZipFile):
        download.download(target, force=True)
    assert target.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.parametrize("force", [False, True])
def test_download_all_tiles(tmp_path, monkeypatch, capsys, force):
    target = tmp_path / "new" / "dataset"
    monkeypatch.setattr(download, "Dataset", SimpleNamespace(default_res=(20, 10)))
    with ZipFile(DATA / "dem-chunks.zip") as tiles:
        def fetch(url, timeout):
            return BytesIO(tiles.read(url.rsplit("/", 1)[1]))

        monkeypatch.setattr(download, "urlopen", fetch)
        if force:
            target.parent.mkdir()
            target.write_bytes(b"original")
        download.download(target, force=force, verbose=True)
    assert "Downloading tile X (24/24)" in capsys.readouterr().err
    assert target.read_bytes() == (DATA / "dem-dataset").read_bytes()


@pytest.mark.parametrize("byteorder", ["<", ">"])
def test_signed_elevations(tmp_path, byteorder):
    image = tmp_path / "tile.tif"
    samples = np.array([[-32768, -100, 0], [59, 8848, 32767]], dtype=np.int16)
    tifffile.imwrite(image, samples, byteorder=byteorder)
    with (tmp_path / "raw").open("wb") as output:
        download._write_tile(image, output, (3, 2))
    assert (tmp_path / "raw").read_bytes() == samples.tobytes()


@pytest.mark.parametrize("dtype, shape, pages", [
    ("uint16", (2, 3), 1),
    ("int32", (2, 3), 1),
    ("int16", (3, 2), 1),
    ("int16", (2, 3), 2),
])
def test_reject_invalid_tile(tmp_path, dtype, shape, pages):
    image = tmp_path / "tile.tif"
    with tifffile.TiffWriter(image) as tif:
        for _ in range(pages):
            tif.write(np.zeros(shape, dtype=dtype))
    with (tmp_path / "raw").open("wb") as output:
        with pytest.raises(ValueError):
            download._write_tile(image, output, (3, 2))
        assert output.tell() == 0
