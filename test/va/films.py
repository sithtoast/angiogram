#!/usr/bin/env python3
"""Films in AV1 and VP9 to try decoders with, made by FFmpeg. Each has something that the others don't.

Usage: films.py PROGRAM
It puts all of them behind the end of PROGRAM, where `card` looks for them."""
import os, struct, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

def svt(x): return ["-svtav1-params", x]
PLAIN = "noise=alls=6:allf=t"
TURNS = "noise=alls=20:allf=p,zoompan=z='1+0.02*on':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s=640x360:fps=30,rotate=0.01*n"
LIVE = ["-deadline", "realtime", "-error-resilient", "1", "-aq-mode", "3"]
# The size, how many pictures, how it's encoded, and what else is different.
FILMS = {
    "AV1": ("640x360", 40, [], {}), "AV1 in tiles": ("1280x720", 12, svt("tile-columns=2:tile-rows=1"), {}), "AV1 with noise": ("640x360", 20, svt("film-grain=25"), {}),
    "AV1 with 10 bits and noise": ("638x357", 20, svt("film-grain=10"), {"deep": True}), "AV1 that's stored narrower": ("640x360", 16, svt("superres-mode=1:superres-denom=12:superres-kf-denom=12"), {}),
    "AV1 with places": ("640x360", 16, svt("aq-mode=1"), {}), "AV1 of a screen": ("640x360", 16, svt("scm=1:enable-qm=1:qm-min=2"), {}), "AV1 as it happens": ("640x360", 20, svt("pred-struct=1:keyint=8"), {}),
    "AV1 that changes its size": ("640x360", 16, svt("resize-mode=1:resize-denom=12:resize-kf-denom=10:pred-struct=1"), {}), "AV1 that turns": ("1280x720", 12, ["-preset", "2", "-crf", "30"], {"filters": TURNS}),
    "AV1 of two sizes": ("320x240", 8, [], {"joined": "500x282"}), "AV1 without loss": ("320x200", 4, svt("lossless=1"), {}),
    "VP9": ("640x360", 40, ["-auto-alt-ref", "1", "-lag-in-frames", "16"], {}), "VP9 in tiles": ("1280x720", 10, ["-tile-columns", "2", "-tile-rows", "1"], {}), "VP9 with places": ("640x360", 20, ["-aq-mode", "2", "-g", "12"], {}),
    "VP9 with 10 bits": ("638x357", 16, [], {"deep": True}), "VP9 as it happens": ("640x360", 20, LIVE, {}), "VP9 of two sizes": ("320x240", 8, [], {"joined": "500x282"}), "VP9 without loss": ("320x200", 4, ["-lossless", "1"], {}),
}
# Only for real cards, to see how fast they are.
LARGE = {
    "AV1, 1920 by 1080": ("1920x1080", 60, ["-preset", "10"], {}), "AV1, 3840 by 2160": ("3840x2160", 30, ["-preset", "10", *svt("tile-columns=1")], {}), "AV1 with 10 bits, 3840 by 2160": ("3840x2160", 30, ["-preset", "10", *svt("tile-columns=1")], {"deep": True}),
    "VP9, 1920 by 1080": ("1920x1080", 60, ["-deadline", "realtime", "-cpu-used", "8", "-b:v", "4M"], {}), "VP9, 3840 by 2160": ("3840x2160", 30, ["-deadline", "realtime", "-cpu-used", "8", "-b:v", "12M", "-row-mt", "1", "-tile-columns", "2"], {}),
}

def make(name, path):
    """The film as an IVF file, made next to `path`."""
    size, n, how, more = {**FILMS, **LARGE}[name]
    def one(size, to):
        film = ["-f", "lavfi", "-i", f"testsrc2=size={size}:rate=30,{more.get('filters', PLAIN)}", "-frames:v", str(n), "-pix_fmt", "yuv420p10le" if more.get("deep") else "yuv420p"]
        if name.startswith("AV1"): todo = [["-c:v", "libsvtav1", "-preset", "8", "-crf", "40", *how]]
        else: rest = ["-c:v", "libvpx-vp9", "-b:v", "600k", "-cpu-used", "4", *how]; todo = [rest] if "-deadline" in how else [rest + ["-passlogfile", to, "-pass", str(k)] for k in (1, 2)]
        for t in todo: subprocess.run(["ffmpeg", "-v", "error", "-y", *film, *t, "-f", "ivf", to], check=True, stderr=subprocess.DEVNULL, env={**os.environ, "SVT_LOG": "1"})
        d = open(to, "rb").read(); os.remove(to)
        if os.path.exists(to + "-0.log"): os.remove(to + "-0.log")
        return d
    d = one(size, path + ".1")
    if "joined" in more:
        b = one(more["joined"], path + ".2"); at = 32
        while at < len(b): m, t = struct.unpack_from("<IQ", b, at); d += struct.pack("<IQ", m, t + n) + b[at + 12:at + 12 + m]; at += 12 + m
    return d

if __name__ == "__main__":
    program = sys.argv[1]; names = [*FILMS, *LARGE]
    with ThreadPoolExecutor(4) as pool: all = list(pool.map(lambda i: make(names[i], f"{program}.{i}"), range(len(names))))
    # Each has its name and size before it. The last 16 bytes say how long all of it is.
    d = b"".join(struct.pack("<II", len(n.encode()), len(f)) + n.encode() + f for n, f in zip(names, all))
    with open(program, "ab") as f: f.write(d + struct.pack("<Q8s", len(d), b"THEFILMS"))
    print(f"{len(all)} films, {len(d) >> 10} KB")
