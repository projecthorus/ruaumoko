# ruaumoko-horus

Project Horus maintains this fork of [Ruaumoko](https://github.com/cuspaceflight/ruaumoko)
for fast ground elevation lookups in Tawhiri and other Python applications.
It retains the `ruaumoko` import name. Install only one of the two distributions
in a given environment.

See [AUTHORS](https://github.com/projecthorus/ruaumoko/blob/master/AUTHORS)
and [LICENCE](https://github.com/projecthorus/ruaumoko/blob/master/LICENCE)
for credits and GPL-3.0-or-later terms.

## Installation

Use 64-bit Python 3.11 or newer.

```sh
python -m pip install ruaumoko-horus
```

Pip installs NumPy and tifffile automatically. If a compatible
wheel is unavailable, pip builds the Cython extension from source. This requires
a C compiler and Python development headers.

## Downloading the dataset

The downloader reads signed 16-bit elevation samples directly from the 24
Viewfinder Panoramas TIFF tiles. No external image conversion tool is needed.

```sh
ruaumoko-download -v dataset/ruaumoko-dataset
```

Omit the path to use the default `/srv/ruaumoko-dataset`. Use `-v` or
`--verbose` to show progress for each tile.


## Usage

```python
from ruaumoko import Dataset

terrain = Dataset("dataset/ruaumoko-dataset")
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
