#!/usr/bin/env python3
"""Small exhaustive checks of the native pair-counting implementation."""
import ctypes
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SRC = Path(__file__).with_name("kendall.cpp")


def brute(x, y):
    discordant = comparable = tx = ty = tb = 0
    for i in range(len(x)):
        for j in range(i + 1, len(x)):
            ex, ey = x[i] == x[j], y[i] == y[j]
            tx += ex
            ty += ey
            tb += ex and ey
            if not ex and not ey:
                comparable += 1
                discordant += ((x[i] < x[j]) != (y[i] < y[j]))
    return discordant, comparable, tx, ty, tb


def main():
    cases = [
        ([1, 2, 3, 4], [1, 2, 3, 4]),
        ([1, 2, 3, 4], [4, 3, 2, 1]),
        ([1, 1, 2, 3], [2, 1, 1, 3]),
        ([1, 1, 2, 2], [3, 3, 4, 4]),
        ([1, 1, 1], [2, 2, 2]),
    ]
    with tempfile.TemporaryDirectory(prefix="e03-test-") as tmp:
        libpath = Path(tmp) / "libe03.so"
        subprocess.run(["g++", "-O3", "-std=c++17", "-shared", "-fPIC", str(SRC), "-o", str(libpath)], check=True)
        lib = ctypes.CDLL(str(libpath))
        ptr = ctypes.POINTER(ctypes.c_double)
        lib.e03_kendall.argtypes = [ptr, ptr, ctypes.c_longlong, ctypes.POINTER(ctypes.c_longlong)]
        lib.e03_kendall.restype = None
        for xs, ys in cases:
            x, y = np.array(xs, dtype=np.float64), np.array(ys, dtype=np.float64)
            result = np.zeros(5, dtype=np.int64)
            lib.e03_kendall(x.ctypes.data_as(ptr), y.ctypes.data_as(ptr), len(x),
                            result.ctypes.data_as(ctypes.POINTER(ctypes.c_longlong)))
            expected = brute(x, y)
            assert tuple(map(int, result)) == expected, (xs, ys, result, expected)
            d, comparable, tx, ty, tb = expected
            denom = np.sqrt((comparable + tx - tb) * (comparable + ty - tb))
            tau_expected = (comparable - 2 * d) / denom if denom else np.nan
            tau_native = (comparable - 2 * int(result[0])) / denom if denom else np.nan
            assert (np.isnan(tau_expected) and np.isnan(tau_native)) or np.isclose(tau_native, tau_expected)
    print(f"PASS: {len(cases)} tied/untied pair-count cases agree with exhaustive enumeration")


if __name__ == "__main__":
    main()
