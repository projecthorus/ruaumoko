from io import BytesIO
from pathlib import Path
import shutil
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from ruaumoko import download

DATA = Path(__file__).parent / "mock-data"


def test_existing_dataset(tmp_path):
    target = tmp_path / "dataset"
    target.write_bytes(b"original")
    with pytest.raises(FileExistsError):
        download.download(target)
    assert target.read_bytes() == b"original"


def test_failed_replacement(tmp_path, monkeypatch):
    target = tmp_path / "dataset"
    target.write_bytes(b"original")
    monkeypatch.setattr(shutil, "which", lambda name: name)
    monkeypatch.setattr(download, "urlopen", lambda *a, **kw: BytesIO(b"bad zip"))
    with pytest.raises(download.BadZipFile):
        download.download(target, force=True)
    assert target.read_bytes() == b"original"
    assert list(tmp_path.iterdir()) == [target]


@pytest.mark.skipif(not (shutil.which("magick") or shutil.which("convert")),
                    reason="ImageMagick required for TIFF conversion")
def test_download_all_tiles(tmp_path, monkeypatch):
    target = tmp_path / "new" / "dataset"
    monkeypatch.setattr(download, "Dataset", SimpleNamespace(default_res=(20, 10)))
    with ZipFile(DATA / "dem-chunks.zip") as tiles:
        def fetch(url, timeout):
            return BytesIO(tiles.read(url.rsplit("/", 1)[1]))

        monkeypatch.setattr(download, "urlopen", fetch)
        download.download(target)
    assert target.read_bytes() == (DATA / "dem-dataset").read_bytes()
