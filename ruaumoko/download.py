"""Build a Ruaumoko dataset from Viewfinder Panoramas elevation tiles."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from . import Dataset

SOURCE = "https://www.viewfinderpanoramas.org/DEM/TIF15"
TILES = "ABCDEFGHIJKLMNOPQRSTUVWX"


def _append_tile(directory, tile, output, resolution, converter):
    archive = directory / "tile.zip"
    image = directory / "tile.tif"
    with urlopen(f"{SOURCE}/15-{tile}.zip", timeout=120) as response:
        with archive.open("wb") as target:
            shutil.copyfileobj(response, target)

    with ZipFile(archive) as bundle:
        with bundle.open(f"15-{tile}.tif") as source, image.open("wb") as target:
            shutil.copyfileobj(source, target)

    start = output.tell()
    endian = "LSB" if sys.byteorder == "little" else "MSB"
    subprocess.run(
        [converter, "-quiet", str(image), "-depth", "16", "-endian", endian, "GRAY:-"],
        stdout=output, check=True,
    )
    if output.tell() - start != resolution[0] * resolution[1] * 2:
        raise ValueError(f"Unexpected converted size for tile {tile}")


def download(destination, *, force=False):
    """Publish the completed file only after all 24 tiles have converted."""
    destination = Path(destination)
    if destination.exists() and not force:
        raise FileExistsError(f"{destination} already exists. Use --force to replace it.")
    converter = shutil.which("magick") or shutil.which("convert")
    if not converter:
        raise FileNotFoundError("Install ImageMagick to convert elevation tiles")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as work:
        directory = Path(work)
        pending = directory / "dataset"
        with pending.open("wb") as output:
            for number, tile in enumerate(TILES, 1):
                print(f"Downloading tile {tile} ({number}/{len(TILES)})", file=sys.stderr)
                _append_tile(directory, tile, output, Dataset.default_res, converter)
        if force:
            pending.replace(destination)
        else:
            destination.hardlink_to(pending)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", default=Dataset.default_location,
                        help="Output file (default: %(default)s)")
    parser.add_argument("--force", action="store_true", help="Replace an existing dataset")
    args = parser.parse_args()
    try:
        download(args.destination, force=args.force)
    except (OSError, BadZipFile, KeyError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Download failed: {exc}\n")


if __name__ == "__main__":
    main()
