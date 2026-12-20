# Copyright 2014 (C) Adam Greig, Daniel Richman
#
# This file is part of Ruaumoko. 
# https://github.com/cuspaceflight/ruaumoko
#
# Ruaumoko is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# Ruaumoko is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with Ruaumoko. If not, see <http://www.gnu.org/licenses/>.

# cython: language_level=3
# cython: boundscheck=False
# cython: wraparound=False
# cython: cdivision=True

"""
Fast Elevation Dataset storage

Note that this module is compiled with Cython to enable fast
memory access.
"""

import mmap
import os

from libc.math cimport round

# In this module, everything is indexed [row][col] (or, [lat][lon]).

cdef class Dataset:
    """Read a memory-mapped elevation grid with tile resolution (width, height)."""

    default_location = "/srv/ruaumoko-dataset"
    default_res = (14401, 10801)

    cdef const short[:, :, :, ::1] data
    cdef size_t block_rows
    cdef size_t block_cols
    cdef double lng_resolution, lat_resolution

    def __init__(self, filename=default_location, expected_res=default_res):
        width, height = expected_res
        if any(type(n) is not int or n < 2 for n in (width, height)):
            raise ValueError("Tile dimensions must be integers of at least 2")
        shape = (4, 6, height, width)
        size = 4 * 6 * width * height * 2
        with open(filename, "rb") as f:
            actual = os.fstat(f.fileno()).st_size
            if actual != size:
                raise ValueError(f"Expected {size} bytes, found {actual}")
            mapping = mmap.mmap(f.fileno(), size, access=mmap.ACCESS_READ)
            self.data = memoryview(mapping).cast("h", shape)

        self.block_rows = height - 1
        self.block_cols = width - 1
        self.lng_resolution = self.block_cols / 60.0
        self.lat_resolution = self.block_rows / 45.0

    cdef short get_cell(self, size_t row, size_t col) noexcept:
        # The last sample at the South Pole belongs to the final tile.
        cdef size_t block_r = min(row // self.block_rows, 3)
        # Rounding just west of 180 degrees can reach the first column again.
        cdef size_t block_c = (col // self.block_cols) % 6
        return self.data[block_r, block_c, row - block_r * self.block_rows,
                         col % self.block_cols]

    def get(self, double lat, double lng):
        """Return elevation in metres at latitude [-90, 90] and longitude [0, 360)."""
        if self.block_rows == 0:
            raise ValueError("Uninitialised dataset")
        if not -90 <= lat <= 90:
            raise ValueError("Bad latitude {0}".format(lat))
        if not 0 <= lng < 360:
            raise ValueError("Bad longitude {0}".format(lng))

        cdef double i_f, j_f

        i_f = 90 - lat
        j_f = (lng + 180) % 360

        cdef size_t i, j

        i = <size_t> round(i_f * self.lat_resolution)
        j = <size_t> round(j_f * self.lng_resolution)

        return self.get_cell(i, j)
