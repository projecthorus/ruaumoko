# Simplified Ruaumoko fork for Tawhiri
This is a fork of the original [Ruaumoko](https://github.com/cuspaceflight/ruaumoko) elevation data python module, intended to enable Tawhiri to be used with more modern Python versions. It's been stripped back to just being a python module, so no more web API (we added that in Tawhiri).

The pypi package has been named ruaumoko-horus, though the import names are the same, so it should be a 'drop in' replacement in Tawhiri.

See [AUTHORS](AUTHORS) and [LICENCE](LICENCE) for credits and GPL-3.0-or-later terms.

## Installation

Use 64-bit Python 3.11 or newer. Building from source requires a C compiler and
Python development headers. Pip installs Cython and setuptools for the build.
The installed library has no third-party runtime dependencies.

```sh
python -m venv venv
source .env/bin/activate
python -m pip install .
```

## Downloading the dataset

Install ImageMagick (for example, `brew install imagemagick` on macOS or
`sudo apt install imagemagick` on Ubuntu). Only the downloader needs it.

```sh
ruaumoko-download dataset/ruaumoko-dataset
```

The default save location is /srv/ruaumoko-dataset , but you can specify a different save location as an argument.


## Usage

```python
from ruaumoko import Dataset

terrain = Dataset("/srv/ruaumoko-dataset")
print(terrain.get(-34.0, 138.0))
```

Latitude ranges from -90 to 90 degrees inclusive. Longitude ranges from 0
inclusive to 360 exclusive. Use `longitude % 360` for signed longitudes.
The lookup returns the nearest grid sample as an integer. Invalid coordinates
or an unexpected file size raise ValueError.


## Dataset Format

Throughout Ruaumoko, data is indexed latitude-first/row-first

The 15-arcsecond (i.e., dividing a degree into 240 points) data comes from [Viewfinder Panoramas](https://www.viewfinderpanoramas.org/) as a
grid of 24 TIFs, named A-X (C layout).
Each TIF is a 10801 by 14401 array of 16 bit signed integers.
The download script concatenates the arrays (after unpacking the TIFs) to get
a single binary file, which is cast to an array with dimensions
`(4, 6, 10801, 14401)`.

Note that `4 * 10800 = 180 * 240` and `6 * 14400 = 360 * 240`.

Each TIF overlaps with the ones on each side by one row, that is, the 10801th
row of 'A' is the same as the 1st row of chunk 'G'.

The top left corner of chunk A is at (lat) 90 (lng) -180. Latitude decreases
down the rows; longitude increases along the columns.

The complete dataset file occupies 7,466,169,648 bytes, but compresses well (there's a lot of 0 values over the ocean...) with filesystem compression, so will likely take up much less space on disk.


## Development

```sh
python -m pip install -e '.[test]'
python -m pytest
```

Repeat the install after editing the Cython source. Tests use a small fixture
and also check the full dataset when present at `dataset/ruaumoko-dataset`.
