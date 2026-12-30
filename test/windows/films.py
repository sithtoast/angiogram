#!/usr/bin/env python3
"""The films from ../va/films.py as files for `films`, and more: of odd sizes, and interlaced ones. It needs FFmpeg.

Usage: films.py FOLDER [WORD...]
With words, only the films that have one of them in their name. Those with "10 bits" in their names are for `films CARD deep`."""
import os, sys
from concurrent.futures import ThreadPoolExecutor
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "va"))
import films

films.FILMS.update({
    "AV1, 65 by 67": ("65x67", 20, [], {}), "AV1, 639 by 361": ("639x361", 20, [], {}), "AV1 with 10 bits, 201 by 399": ("201x399", 20, [], {"deep": True}),
    "VP9, 35 by 33": ("35x33", 20, [], {}), "VP9, 639 by 361": ("639x361", 20, [], {}), "VP9 with 10 bits, 201 by 399": ("201x399", 20, [], {"deep": True}),
})
films.SLICED.update({
    "H.264, 34 by 50": ("34x50", 24, "bframes=3", {}), "H.264, 130 by 98": ("130x98", 24, "bframes=3", {}), "H.264, 1366 by 770": ("1366x770", 24, "bframes=3", {}), "H.264, 402 by 718": ("402x718", 24, "bframes=3", {}),
    "HEVC, 66 by 50": ("66x50", 24, "bframes=3", {}), "HEVC, 130 by 98": ("130x98", 24, "bframes=3", {}), "HEVC, 1366 by 770": ("1366x770", 24, "bframes=3", {}), "HEVC with 10 bits, 402 by 718": ("402x718", 24, "bframes=3", {"deep": True}),
    "H.264, interlaced": ("720x576", 24, "tff=1:bframes=3", {}), "H.264, interlaced, 1920 by 1080": ("1920x1080", 24, "bff=1:bframes=3", {}), "H.264 with 10 bits": ("640x360", 16, "bframes=3", {"deep": True}),
})

if __name__ == "__main__":
    folder, words = sys.argv[1], sys.argv[2:]
    names = [n for n in [*films.FILMS, *films.SLICED, *films.LARGE] if not words or any(w in n for w in words)]
    def one(name):
        to = os.path.join(folder, name.replace(", ", "-").replace(" ", "-").replace("'", "") + ".ivf")
        d = (films.sliced if name in films.SLICED else films.make)(name, to)
        with open(to, "wb") as f: f.write(d)
        return len(d)
    with ThreadPoolExecutor(4) as pool: sizes = list(pool.map(one, names))
    print(f"{len(names)} films, {sum(sizes) >> 10} KB")
