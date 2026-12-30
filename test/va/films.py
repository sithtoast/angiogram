#!/usr/bin/env python3
"""Films in AV1, VP9, H.264 and HEVC to try decoders with, made by FFmpeg. Each has something that the others don't.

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
FADES = "fade=in:0:10,fade=out:12:12"
# H.264 and HEVC: `sliced.py` has more of them, and compares what's told. These are only for real cards.
SLICED = {
    "H.264": ("640x360", 40, "bframes=3:keyint=20", {}), "H.264 in slices": ("640x360", 24, "slices=4:keyint=12", {}), "H.264 with many pictures to refer to": ("320x192", 40, "ref=16:bframes=8:b-pyramid=normal:keyint=40", {}), "H.264 that fades": ("638x346", 24, "weightp=2:weightb=1:bframes=3", {"filters": FADES}),
    "H.264 with its own scales": ("640x360", 16, "cqm=jvt", {}), "H.264 with directions from later": ("640x360", 24, "direct=temporal:bframes=4:cabac=0", {}),
    "HEVC": ("640x360", 40, "bframes=4:keyint=20", {}), "HEVC in slices": ("1280x720", 12, "slices=3:keyint=12", {}), "HEVC with many pictures to refer to": ("320x192", 40, "ref=8:bframes=8:b-pyramid=1:keyint=40", {}), "HEVC that fades": ("638x346", 24, "weightp=1:weightb=1:bframes=3", {"filters": FADES}),
    "HEVC with scales": ("640x360", 16, "scaling-list=default", {}), "HEVC with 10 bits": ("640x360", 40, "bframes=4:keyint=20", {"deep": True}), "HEVC with 10 bits that fades": ("638x346", 24, "weightp=1:weightb=1", {"deep": True, "filters": FADES}), "HEVC with all shapes": ("640x360", 16, "rect=1:amp=1:tskip=1:rd=4", {}),
    "H.264, 1920 by 1080": ("1920x1080", 60, "bframes=3", {}), "HEVC, 1920 by 1080": ("1920x1080", 60, "bframes=4", {}), "HEVC with 10 bits, 3840 by 2160": ("3840x2160", 20, "bframes=4", {"deep": True}),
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
        w, h = map(int, size.split("x")); dots = "yuv420p10le" if more.get("deep") else "yuv420p"; filters = more.get("filters", PLAIN)
        # FFmpeg's test pictures only come in even sizes with these colours, so for an odd one, they're a dot larger and get cut.
        if w % 2 or h % 2: filters += f",format={dots},crop={w}:{h}:0:0:exact=1"
        film = ["-f", "lavfi", "-i", f"testsrc2=size={w + w % 2}x{h + h % 2}:rate=30,{filters}", "-frames:v", str(n), "-pix_fmt", dots]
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

def sliced(name, path):
    """The same for H.264 and HEVC. Each packet has its turn to be shown as its time."""
    size, n, x, more = SLICED[name]; hevc = name.startswith("HEVC"); ts, raw = path + ".ts", path + ".raw"
    how = ["-c:v", "libx265", "-preset", "fast", "-x265-params", "log-level=none:aud=1:" + x] if hevc else ["-c:v", "libx264", "-preset", "fast", "-x264-params", "aud=1:" + x]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=30,{more.get('filters', PLAIN)}", "-frames:v", str(n), "-pix_fmt", "yuv420p10le" if more.get("deep") else "yuv420p", *how, ts], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ts, "-c", "copy", "-f", "hevc" if hevc else "h264", raw], check=True)
    times = [int(t.strip(",")) for t in subprocess.run(["ffprobe", "-v", "error", "-show_entries", "packet=pts", "-of", "csv=p=0", ts], capture_output=True, text=True, check=True).stdout.split()]; order = sorted(times)
    d = open(raw, "rb").read(); os.remove(ts); os.remove(raw); mark = b"\0\0\0\1" + (b"\x46\x01" if hevc else b"\x09"); all = [mark + p for p in d.split(mark)[1:]]
    if len(all) != n or len(times) != n: raise Exception(f"{name}: {len(all)} packets and {len(times)} times")
    w, h = map(int, size.split("x")); return struct.pack("<4sHH4sHHIIII", b"DKIF", 0, 32, b"HEVC" if hevc else b"H264", w, h, 30, 1, n, 0) + b"".join(struct.pack("<IQ", len(p), order.index(t)) + p for p, t in zip(all, times))

if __name__ == "__main__":
    program = sys.argv[1]; names = [*FILMS, *SLICED, *LARGE]
    with ThreadPoolExecutor(4) as pool: all = list(pool.map(lambda i: (sliced if names[i] in SLICED else make)(names[i], f"{program}.{i}"), range(len(names))))
    # Each has its name and size before it. The last 16 bytes say how long all of it is.
    d = b"".join(struct.pack("<II", len(n.encode()), len(f)) + n.encode() + f for n, f in zip(names, all))
    with open(program, "ab") as f: f.write(d + struct.pack("<Q8s", len(d), b"THEFILMS"))
    print(f"{len(all)} films, {len(d) >> 10} KB")
