"""Build a Ruaumoko dataset from Viewfinder Panoramas elevation tiles."""

import argparse
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

import numpy as np
import tifffile

from . import Dataset

SOURCE = "https://www.viewfinderpanoramas.org/DEM/TIF15"
TILES = "ABCDEFGHIJKLMNOPQRSTUVWX"


def _append_tile(directory, tile, output, resolution):
    archive = directory / "tile.zip"
    image = directory / "tile.tif"
    with urlopen(f"{SOURCE}/15-{tile}.zip", timeout=120) as response:
        with archive.open("wb") as target:
            shutil.copyfileobj(response, target)

    with ZipFile(archive) as bundle:
        with bundle.open(f"15-{tile}.tif") as source, image.open("wb") as target:
            shutil.copyfileobj(source, target)

    _write_tile(image, output, resolution)


def _write_tile(image, output, resolution):
    width, height = resolution
    with tifffile.TiffFile(image) as tif:
        if len(tif.pages) != 1:
            raise ValueError(f"Expected a single image in {image}")
        page = tif.pages[0]
        if page.shape != (height, width):
            raise ValueError(f"Unexpected tile shape {page.shape} in {image}")
        if page.dtype is None or page.dtype.kind != "i" or page.dtype.itemsize != 2:
            raise ValueError(f"Expected signed 16-bit elevations in {image}, got {page.dtype}")

        # Preserve signed metres and match Dataset's native-endian short view.
        samples = page.asarray().astype(np.int16, copy=False)
        samples.tofile(output)


def download(destination, *, force=False, verbose=False):
    """Publish the completed file only after all 24 tiles have converted."""
    destination = Path(destination)
    if destination.exists() and not force:
        width, height = Dataset.default_res
        expected = len(TILES) * width * height * np.dtype(np.int16).itemsize
        actual = destination.stat().st_size
        if not destination.is_file() or actual != expected:
            raise ValueError(
                f"Expected a {expected}-byte dataset at {destination}, found {actual} bytes. "
                "Use --force to replace it."
            )
        print(f"Skipping download: {destination} already has {expected} bytes.", file=sys.stderr)
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        directory = Path(work)
        pending = directory / "dataset"
        with pending.open("wb") as output:
            for number, tile in enumerate(TILES, 1):
                if verbose:
                    print(f"Downloading tile {tile} ({number}/{len(TILES)})", file=sys.stderr)
                _append_tile(directory, tile, output, Dataset.default_res)
        if force:
            pending.replace(destination)
        else:
            destination.hardlink_to(pending)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", default=Dataset.default_location,
                        help="Output file (default: %(default)s)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show tile progress")
    parser.add_argument("--force", action="store_true", help="Replace an existing dataset")
    args = parser.parse_args()
    try:
        download(args.destination, force=args.force, verbose=args.verbose)
    except (OSError, BadZipFile, KeyError, ValueError) as exc:
        parser.exit(1, f"Download failed: {exc}\n")


if __name__ == "__main__":
    main()
