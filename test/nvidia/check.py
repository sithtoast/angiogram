#!/usr/bin/env python3
"""Decodes and encodes with the made-up NVIDIA driver, in a container without a network. Needs Docker and FFmpeg.

Usage: check.py PROCESSOR PROGRAMS DRIVER
PROCESSOR is amd64 or arm64, PROGRAMS a folder with the examples `decode` and `encode` for Linux, and DRIVER what `build` made.
"""
import os, re, subprocess, sys, tempfile

ARCH, BIN, FAKE = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
D = tempfile.mkdtemp(prefix="nvidia-"); LOG = D + "/log"; NAME = f"angiogram-nvidia-{ARCH}-{os.getpid()}"; bad = []

def check(ok, what, more=""):
    print(("ok   " if ok else "BAD  ") + what, "" if ok else more, flush=True)
    if not ok: bad.append(what)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
def run(program, *args, data=b"", say="", driver=True):
    """What the program wrote, what it said, how it ended, and what the driver noted."""
    open(LOG, "w").close()
    env = ["-e", "LD_LIBRARY_PATH=/fake"] if driver else []
    r = subprocess.run(["docker", "exec", "-i", *env, "-e", "NVFAKE=" + say, "-e", "NVFAKE_LOG=/work/log", NAME, "/programs/" + program, *args], input=data, capture_output=True, timeout=120)
    return r.stdout, r.stderr.decode().strip(), r.returncode, open(LOG).read()
def sample(name, source, *args):
    ff("-f", "lavfi", "-i", source, "-frames:v", "40", *args, f"{D}/{name}.ts"); return open(f"{D}/{name}.ts", "rb").read()
def times(name):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts", "-of", "csv=p=0", f"{D}/{name}.ts"], capture_output=True, text=True).stdout
    return sorted(int(x.strip(",")) for x in out.split())
def frames(y4m, w, h, deep=False):
    """The pictures without their marks."""
    at = y4m.index(b"\n") + 1; size = w * h * 3 // 2 * (2 if deep else 1); out = []
    while at < len(y4m): assert y4m[at:at + 6] == b"FRAME\n"; out.append(y4m[at + 6:at + 6 + size]); at += 6 + size
    return out
def painted(w, h, t):
    """What the driver paints for the time `t`."""
    n = t // 100
    y = b"".join(bytes(16 + (x + 2 * r + n) % 200 for x in range(w)) for r in range(h))
    return y + bytes(16 + (x + n) % 200 for x in range(w // 2)) * (h // 2) + b"".join(bytes([16 + (r + n) % 200]) * (w // 2) for r in range(h // 2))
def misused(log): return [l for l in log.splitlines() if l.startswith("MISUSE")]

def decoded(name, w, h, data, *args, scan="p", deep=False, wide=False):
    out, said, code, log = run("decode", *args, data=data)
    if code or not out: check(False, name, f"{said} {log}"); return
    want, got = times(name), frames(out, w, h, deep)
    head = out[:out.index(b"\n")].decode()
    right = []
    for t, g in zip(want, got):
        p = painted(w, h, t)
        if deep:
            # With 10 bits, the driver puts the lowest two of a number below it. From 8 bits, there's nothing there.
            q = b"".join(((v << 2) | (0 if wide else v & 3)).to_bytes(2, "little") for v in p); right.append(q == g)
        else: right.append(p == g)
    check(len(got) == len(want) and all(right) and f"I{scan}" in head and "chip: true" in said and " 0 skipped, 0 damaged" in said and not misused(log), f"decodes {name}", f"{len(got)} of {len(want)}, {right.count(False)} wrong, {head}, {said}, {misused(log)[:4]}")

try:
    subprocess.run(["docker", "run", "-d", "--rm", "--network", "none", "--platform", "linux/" + ARCH, "--name", NAME, "-v", f"{BIN}:/programs:ro", "-v", f"{FAKE}:/fake:ro", "-v", f"{D}:/work", "debian:trixie-slim", "sleep", "600"], check=True, capture_output=True)
    pic = "testsrc2=size=320x240:rate=30"
    x264 = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
    mpeg2 = sample("mpeg2", pic, "-c:v", "mpeg2video", "-bf", "2", "-g", "12"); decoded("mpeg2", 320, 240, mpeg2)
    decoded("mpeg2-interlaced", 320, 240, sample("mpeg2-interlaced", pic + ",interlace", "-c:v", "mpeg2video", "-flags", "+ilme+ildct", "-bf", "2"), scan="t")
    h264 = sample("h264", pic, *x264, "-bf", "3", "-g", "15"); decoded("h264", 320, 240, h264)
    # 180 rows aren't a multiple of 16, so some are cut off, and 260 dots need gaps after each row.
    decoded("h264-cut", 260, 180, sample("h264-cut", "testsrc2=size=260x180:rate=30,setsar=4/3", *x264))
    decoded("h264-interlaced", 320, 240, sample("h264-interlaced", pic + ",interlace", *x264, "-flags", "+ilme+ildct", "-x264-params", "tff=1"), scan="t")
    here = os.path.dirname(os.path.abspath(__file__))
    for seed in ("1", "2", "3", "4"):
        subprocess.run([sys.executable, here + "/../h264_made_up.py", seed, f"{D}/halves.ts"], check=True, capture_output=True); halves = open(f"{D}/halves.ts", "rb").read()
        out, said, code, log = run("decode", data=halves); check("14 pictures, 0 skipped, 0 damaged, chip: true" in said and not misused(log), f"H.264 in halves, {seed}", f"{said} {misused(log)[:3]}")
    x265 = ["-c:v", "libx265", "-preset", "ultrafast", "-x265-params", "log-level=error:bframes=3"]
    hevc = sample("hevc", pic, *x265, "-pix_fmt", "yuv420p"); decoded("hevc", 320, 240, hevc); decoded("hevc", 320, 240, hevc, "deep", deep=True, wide=True)
    ten = sample("hevc10", pic, *x265, "-pix_fmt", "yuv420p10le"); decoded("hevc10", 320, 240, ten); decoded("hevc10", 320, 240, ten, "deep", deep=True)

    # Two sizes in one stream: the decoder begins anew. Y4M can't have that, so only what the driver says counts.
    ff("-f", "lavfi", "-i", "testsrc2=size=192x128:rate=30", "-frames:v", "20", *x264, "-output_ts_offset", "10", f"{D}/small.ts")
    out, said, code, log = run("decode", data=h264 + open(D + "/small.ts", "rb").read())
    check("changed to 192x128" in said and log.count("header:") == 2 and not misused(log), "goes on with another size", f"{said} {log}")
    # The same again is a step back in time, as when a source begins again.
    out, said, code, log = run("decode", data=h264 + h264)
    check(len(frames(out, 320, 240)) == 80 and "0 skipped, 0 damaged" in said and not misused(log), "goes on when times begin again", f"{said} {misused(log)}")
    out, said, code, log = run("decode", data=h264, say="damage")
    check(len(frames(out, 320, 240)) == 40 and "4 damaged" in said, "counts damaged pictures and shows them", said)
    broken = bytearray(h264)
    for i in range(20, len(broken) // 188 - 5, 23): broken[i * 188 + 4:i * 188 + 188] = os.urandom(184)
    out, said, code, log = run("decode", data=bytes(broken))
    check(code in (0, 1) and "pictures" in said + "pictures" and not [m for m in misused(log) if "with 0 pictures" not in m], "takes broken data", f"{code} {said} {misused(log)[:3]}")

    # Without the chip, or with one that can't do it all.
    own, said, code, log = run("decode", "nochip", data=h264)
    check(code == 0 and "chip: false" in said and log == "", "H.264 without the chip", f"{code} {said} {log}")
    for how, say, driver in [("there's no driver", "", False), ("the driver has no chip", "nochip", True), ("the driver is too old", "old", True)]:
        out, said, code, log = run("decode", data=h264, say=say, driver=driver)
        check(code == 0 and out == own and "chip: false" in said and not misused(log), f"H.264 is decoded here if {how}", f"{code} {said}")
        out, said, code, log = run("decode", data=mpeg2, say=say, driver=driver)
        check(code == 1 and said.startswith("decode: ") and not misused(log), f"MPEG-2 says why it can't be if {how}: {said}", f"{code} {said}")
    out, said, code, log = run("decode", data=mpeg2, say="nompeg2"); check(code == 1 and "can't decode this kind" in said and not misused(log), f"and if the chip can't: {said}", said)
    big = sample("big", "testsrc2=size=1280x720:rate=30", *x264)
    out, said, code, log = run("decode", data=big, say="small"); check(code == 0 and "chip: false" in said and "40 pictures" in said and not misused(log), "H.264 that's too big for the chip is decoded here", f"{said} {misused(log)}")
    ten = sample("h264-10", pic, "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p10le")
    out, said, code, log = run("decode", data=ten); check(code == 1 and not misused(log) and said.count("decode") >= 1, f"H.264 with 10 bits says why it can't be: {said}", f"{code} {misused(log)}")

    def encoded(name, size, args, filters="", want=(), count=40, say=""):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=30{filters}", "-frames:v", str(count), "-pix_fmt", "yuv420p", "-f", "yuv4mpegpipe", "-"], capture_output=True).stdout
        out, said, code, log = run("encode", "/work/out", "4000000", *args, data=raw, say=say)
        w, h = map(int, size.split("x"))
        if code: check(False, f"encodes {name}", f"{said} {misused(log)}"); return b"", log
        back = subprocess.run(["ffmpeg", "-v", "error", "-f", "h264", "-i", D + "/out", "-f", "yuv4mpegpipe", "-"], capture_output=True)
        same = frames(back.stdout, w, h) == frames(raw, w, h) if back.stdout else False
        about = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=color_space,color_primaries,sample_aspect_ratio,has_b_frames,profile", "-of", "csv=p=0", "-f", "h264", D + "/out"], capture_output=True, text=True).stdout.strip()
        check(same and "0 missing" in said and not misused(log) and all(x in about for x in want) and not back.stderr, f"encodes {name}: {about}", f"{same} {said} {misused(log)[:4]} {about} {back.stderr[:300]}")
        return open(D + "/out", "rb").read(), log
    out, log = encoded("H.264", "320x240", [], want=["smpte170m", "1:1"]); check(out[:5] == b"\0\0\0\1\x67" and "every 60" in log, "with the headers first", log)
    encoded("a size that needs cutting", "260x180", []); encoded("a size for HD", "1280x720", [], want=["bt709"], count=20)
    out, log = encoded("in another order", "320x240", ["h264", "reorder"], count=75); check("2 between" in log, "which the chip was told", log)
    out, log = encoded("in the same order if the chip can't", "320x240", ["h264", "reorder"], say="nob"); check("0 between" in log, "which it was told", log)
    encoded("slowly", "320x240", [], say="slow")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", pic, "-frames:v", "20", "-pix_fmt", "yuv420p", "-f", "yuv4mpegpipe", "-"], capture_output=True).stdout
    out, said, code, log = run("encode", "/work/out", "4000000", "hevc", data=raw); check(code == 0 and "20 pictures" in said and "0 missing" in said and "HEVC, 320x240" in log and not misused(log), "encodes HEVC", f"{said} {log}")
    for say, driver, part in [("", False, "isn't there"), ("nochip", True, "none is there"), ("old", True, "471"), ("noencoder", True, "no encoder for H.264"), ("nosession", True, "as much at once"), ("small", True, "")]:
        big_raw = raw if say != "small" else subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720", "-frames:v", "2", "-pix_fmt", "yuv420p", "-f", "yuv4mpegpipe", "-"], capture_output=True).stdout
        out, said, code, log = run("encode", "/work/out", data=big_raw, say=say, driver=driver)
        check(code == 1 and part in said and not misused(log), f"encoding says why it can't be: {said}", f"{code} {said} {misused(log)}")
finally:
    subprocess.run(["docker", "rm", "-f", NAME], capture_output=True)
    subprocess.run(["rm", "-rf", D])
print("PASS" if not bad else f"FAILED: {bad}"); sys.exit(bool(bad))
