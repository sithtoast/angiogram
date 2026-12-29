#!/usr/bin/env python3
"""Decodes and encodes with the made-up NVIDIA driver, in a container without a network. Needs Docker and FFmpeg.

Usage: check.py PROCESSOR PROGRAMS DRIVER
PROCESSOR is amd64 or arm64, PROGRAMS a folder with the examples `decode` and `encode` for Linux, and DRIVER what `build` made.
"""
import os, struct, subprocess, sys, tempfile, threading, traceback

ARCH, BIN, FAKE = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
EMPTY = bytes([0, 0, 1, 0xb6, 0x50, 0x4f]); spread = []; lock, count = threading.Lock(), [0]
D = tempfile.mkdtemp(prefix="nvidia-"); NAME = f"angiogram-nvidia-{ARCH}-{os.getpid()}"; bad = []

def check(ok, what, more=""):
    print(("ok   " if ok else "BAD  ") + what, "" if ok else more, flush=True)
    if not ok: bad.append(what)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
def run(program, *args, data=b"", say="", driver=True):
    """What the program wrote, what it said, how it ended, and what the driver noted."""
    with lock: count[0] += 1; log = f"log{count[0]}"
    open(f"{D}/{log}", "w").close()
    env = ["-e", "LD_LIBRARY_PATH=/fake"] if driver else []
    r = subprocess.run(["docker", "exec", "-i", *env, "-e", "NVFAKE=" + say, "-e", "NVFAKE_LOG=/work/" + log, NAME, "/programs/" + program, *args], input=data, capture_output=True, timeout=120)
    return r.stdout, r.stderr.decode().strip(), r.returncode, open(f"{D}/{log}").read()
def sample(name, source, *args):
    ff("-f", "lavfi", "-i", source, "-frames:v", "40", *args, f"{D}/{name}.ts"); return open(f"{D}/{name}.ts", "rb").read()
def times(name):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts", "-of", "csv=p=0", f"{D}/{name}.ts"], capture_output=True, text=True).stdout
    return sorted(int(x.strip(",")) for x in out.split())
def frames(y4m, w, h, deep=False):
    """The pictures without their marks."""
    at = 0; out = []
    while at < len(y4m):
        # When the size changes, there's another header.
        if y4m[at:at + 3] == b"YUV":
            end = y4m.index(b"\n", at); parts = y4m[at:end].split(); w, h = int(parts[1][1:]), int(parts[2][1:]); size = (w * h + (w + 1) // 2 * ((h + 1) // 2) * 2) * (2 if deep else 1); at = end + 1
        assert y4m[at:at + 6] == b"FRAME\n"; out.append(y4m[at + 6:at + 6 + size]); at += 6 + size
    return out
def painted(w, h, t):
    """What the driver paints for the time `t`."""
    n = t // 100
    y = b"".join(bytes(16 + (x + 2 * r + n) % 200 for x in range(w)) for r in range(h))
    a, b = (w + 1) // 2, (h + 1) // 2
    return y + bytes(16 + (x + n) % 200 for x in range(a)) * b + b"".join(bytes([16 + (r + n) % 200]) * a for r in range(b))
def misused(log): return [l for l in log.splitlines() if l.startswith("MISUSE")]

def ivf(name, source, *args):
    ff("-f", "lavfi", "-i", source, "-frames:v", "40", *args, f"{D}/{name}.ivf"); return open(f"{D}/{name}.ivf", "rb").read()
def packets(film):
    """The packets of an IVF file, with their times."""
    at, out = 32, []
    while at < len(film): n, t = struct.unpack("<IQ", film[at:at + 12]); out.append((film[at + 12:at + 12 + n], t)); at += 12 + n
    return out
def film_of(head, all): return head[:32] + b"".join(struct.pack("<IQ", len(p), t) + p for p, t in all)
def alone(key):
    """A VP9 keyframe as a hidden picture that only needs itself, and what shows it, in one packet. So the size can change without a keyframe."""
    b = "".join(format(x, "08b") for x in key); assert b[:7] == "1000001", "that's no keyframe"
    # Where the first header ends is only known by reading it.
    at = 8 + 24 + 4 + 32
    at += 33 if b[at] == "1" else 1
    first = at; sturdy = b[7]
    if sturdy == "0": at += 2
    at += 2 + 6 + 3
    on = b[at]; at += 1
    if on == "1":
        change = b[at]; at += 1
        if change == "1":
            for _ in range(6): at += 8 if b[at] == "1" else 1
    at += 8
    for _ in range(3): at += 6 if b[at] == "1" else 1
    assert b[at] == "0", "the picture has parts of its own"
    at += 1
    across = (int(b[36:52], 2) + 64) // 64; least, most = 0, 1
    while 64 << least < across: least += 1
    while across >> most >= 4: most += 1
    most -= 1
    while least < most and b[at] == "1": at += 1; least += 1
    if least < most: at += 1
    at += 2 if b[at] == "1" else 1
    at += 16; body = (at + 7) // 8
    # Not a keyframe, not shown, only itself, all is as at the beginning, and it takes all eight places.
    new = "10" + "00" + "0" + "1" + "0" + sturdy + "1" + ("" if sturdy == "1" else "11") + b[8:32] + "1" * 8 + b[36:first] + b[first:at]
    new += "0" * (-len(new) % 8)
    hidden = int(new, 2).to_bytes(len(new) // 8, "big") + key[body:]; show = b"\x88"
    mark = bytes([0xc0 | 3 << 3 | 1]); return hidden + show + mark + struct.pack("<II", len(hidden), len(show)) + mark

def went_over(name, film, args=(), say="", most=None):
    """If the chip can't do it, the decoder here does. If it only stops on the way, both have a part, and no picture is missing or there twice."""
    own, _, code, log = run("decode", "nochip", *args, data=film); w = h = 0
    if code or log: check(False, name, f"without the chip: {code} {log[:300]}"); return
    out, said, code, log = run("decode", *args, data=film, say=say); mine, all = frames(own, w, h), frames(out, w, h)
    k = 0
    while k < len(all) and k < len(mine) and all[k] != mine[k]: k += 1
    # What the chip gave are the first pictures, each with its own time.
    when = [] if most is None else [t * 3000 for _, t in packets(film)] if film[:4] == b"DKIF" else times("mpeg4")
    right = all[:k] == [painted(320, 240, t) for t in when[:k]]
    good = code == 0 and right and "chip: false" in said and len(all) == len(mine) and all[k:] == mine[k:] and not misused(log)
    check(good and (k == 0 if most is None else 0 < k <= most), f"{name} ({k} of {len(all)} from the chip)", f"{code} {said}, {len(all)} of {len(mine)}, {k} from the chip, {right}, {misused(log)[:3]}, {log[-300:]}")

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

pic = "testsrc2=size=320x240:rate=30"
x264 = ["-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p"]
here = os.path.dirname(os.path.abspath(__file__))
odd = "testsrc2=size=322x242:rate=30,format=yuv420p,crop=321:241:exact=1"

def usual():
    """MPEG-2, H.264 and HEVC."""
    mpeg2 = sample("mpeg2", pic, "-c:v", "mpeg2video", "-bf", "2", "-g", "12"); decoded("mpeg2", 320, 240, mpeg2)
    decoded("mpeg2-interlaced", 320, 240, sample("mpeg2-interlaced", pic + ",interlace", "-c:v", "mpeg2video", "-flags", "+ilme+ildct", "-bf", "2"), scan="t")
    h264 = sample("h264", pic, *x264, "-bf", "3", "-g", "15"); decoded("h264", 320, 240, h264)
    # 180 rows aren't a multiple of 16, so some are cut off, and 260 dots need gaps after each row.
    decoded("h264-cut", 260, 180, sample("h264-cut", "testsrc2=size=260x180:rate=30,setsar=4/3", *x264))
    decoded("h264-interlaced", 320, 240, sample("h264-interlaced", pic + ",interlace", *x264, "-flags", "+ilme+ildct", "-x264-params", "tff=1"), scan="t")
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

def films():
    """MPEG-4 and VC-1."""
    # MPEG-4. The chip isn't told what's in it, so whether it's interlaced and what shape its dots have comes from the headers read here.
    four = ["-c:v", "mpeg4", "-b:v", "900k"]
    mpeg4 = sample("mpeg4", pic, *four, "-bf", "2", "-g", "12"); decoded("mpeg4", 320, 240, mpeg4)
    decoded("mpeg4-interlaced", 320, 240, sample("mpeg4-interlaced", pic + ",interlace", *four, "-flags", "+ildct+ilme"), scan="t")
    decoded("mpeg4-odd", 321, 241, sample("mpeg4-odd", odd, *four))
    for say in ("nochip", "older", "nomemory"): went_over(f"MPEG-4 is decoded here with '{say}'", mpeg4, say=say)
    went_over("MPEG-4 goes on here if the chip stops decoding", mpeg4, say="dies", most=25); went_over("or stops showing", mpeg4, say="blind", most=25)
    for seed in ("1", "2", "3", "5"):
        subprocess.run([sys.executable, here + "/../mpeg4_made_up.py", seed, f"{D}/made.ts"], check=True, capture_output=True); film = open(f"{D}/made.ts", "rb").read()
        pans = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {here + '/..'!r}); import mpeg4_made_up as m; print(m.Film({seed}).pans)"], capture_output=True, text=True).stdout.strip()
        if pans == "True": went_over(f"MPEG-4 that moves as a whole is decoded here, {seed}", film)
        else:
            out, said, code, log = run("decode", data=film); check("chip: true" in said and "0 damaged" in said and not misused(log), f"made-up MPEG-4, {seed}", f"{said} {misused(log)[:3]}")
    # Two in one packet, as DivX has them: a picture, and the one that's shown before it.
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/mpeg4.ts", "-c", "copy", "-f", "m4v", "-"], capture_output=True).stdout
    sys.path.insert(0, here + "/.."); import mpeg4_made_up
    marks = [i for i in range(len(raw) - 4) if raw[i:i + 4] == b"\0\0\1\xb6"]
    begins = [i for i in range(len(raw) - 4) if raw[i:i + 3] == b"\0\0\1" and raw[i + 3] in (0xb0, 0xb3, 0xb6)]
    parts, k = [], 0
    for m in marks:
        end = next((b for b in begins if b > m), len(raw)); parts.append((raw[k:end], raw[m + 4] >> 6)); k = end
    together, i, t = [], 0, 0
    while i < len(parts):
        # An empty one takes the place of the one that came early.
        if i + 1 < len(parts) and parts[i + 1][1] == 2: together += [(parts[i][0] + parts[i + 1][0], t), (EMPTY, t + 1)]; i += 2; t += 2
        else: together.append((parts[i][0], t)); i += 1; t += 1
    film = mpeg4_made_up.stream([(t, d) for d, t in together])
    went_over("MPEG-4 with two pictures in a packet is decoded here", film)

    # VC-1, as a file that has nothing else.
    for f in sorted(os.listdir(here + "/../vc1")):
        film = open(f"{here}/../vc1/{f}", "rb").read(); own = run("decode", "nochip", data=film)[0]; out, said, code, log = run("decode", data=film)
        same_head = own[:own.index(b"\n")] == out[:out.index(b"\n")] if out else False
        if "chip: true" in said: right = frames(out, 128, 96) == [painted(128, 96, t * 3000) for t in range(6)]; how = "by the chip"
        else: right = out == own; how = "here"
        check(code == 0 and right and same_head and " 0 damaged" in said and not misused(log), f"decodes {f} {how}", f"{code} {said} {out[:40]} {misused(log)[:3]}")
        spread.append(how)
    check(spread.count("by the chip") >= 8, f"the chip did {spread.count('by the chip')} of {len(spread)} in VC-1")
    film = open(f"{here}/../vc1/halves1.vc1", "rb").read()
    for say in ("nochip", "older", "nomemory"): went_over(f"VC-1 is decoded here with '{say}'", film, say=say)

def free_ones():
    # VP8, VP9 and AV1, in packets as files have them.
    def free(name, w, h, film, *args, note=""):
        out, said, code, log = run("decode", *args, data=film); got = frames(out, w, h); want = [painted(w, h, t * 3000) for _, t in packets(film)]
        near = len(got) == len(want) and all(max(abs(a - b) for a, b in zip(x, y)) <= 1 for x, y in zip(got, want))
        check(code == 0 and near and "chip: true" in said and note in log and not misused(log), f"decodes {name}" + ("" if got == want else ", give or take 1"), f"{code} {len(got)} of {len(want)}, {said}, {misused(log)[:3]}")
    vp8 = ivf("vp8", pic, "-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8", "-g", "12"); free("VP8", 320, 240, vp8)
    free("VP8 of an odd size", 321, 241, ivf("vp8-odd", odd, "-c:v", "libvpx", "-deadline", "realtime", "-cpu-used", "8"))
    nine = ["-c:v", "libvpx-vp9", "-deadline", "good", "-cpu-used", "5", "-g", "15", "-tile-columns", "0"]
    # Only an encoder that saw it all before makes hidden pictures.
    twice = [*nine, "-b:v", "300k", "-lag-in-frames", "16", "-auto-alt-ref", "1", "-passlogfile", D + "/pass"]
    ivf("vp9", pic, *twice, "-pass", "1"); vp9 = ivf("vp9", pic, *twice, "-pass", "2"); free("VP9 with hidden pictures", 320, 240, vp9, note="a hidden picture")
    free("VP9 of an odd size", 321, 241, ivf("vp9-odd", odd, *nine)); vp9_10 = ivf("vp9-10", odd, *nine, "-pix_fmt", "yuv420p10le", "-profile:v", "2"); free("VP9 with 10 bits", 321, 241, vp9_10)
    one = ["-c:v", "libsvtav1", "-preset", "12", "-g", "15", "-svtav1-params", "lookahead=0"]; os.environ["SVT_LOG"] = "0"
    av1 = ivf("av1", pic, *one, "-pix_fmt", "yuv420p"); free("AV1", 320, 240, av1); free("AV1 with 10 bits", 320, 240, ivf("av1-10", pic, *one, "-pix_fmt", "yuv420p10le"))
    for name, film in [("VP8", vp8), ("VP9", vp9), ("AV1", av1)]:
        for say in ("nochip", "older", "nomemory"): went_over(f"{name} is decoded here with '{say}'", film, say=say)
        went_over(f"{name} goes on here if the chip stops decoding", film, say="dies", most=25); went_over("or stops showing", film, say="blind", most=25)
    went_over("VP9 with 10 bits is decoded here if the chip can only do 8", vp9_10, say="eight")
    # HDR is another matter here: the same is done with what the chip gives.
    out, said, code, log = run("decode", "16", "9", data=vp9_10); check(code == 0 and "chip: true" in said and len(frames(out, 0, 0)) == 40 and not misused(log), "VP9 for HDR", f"{said} {misused(log)[:3]}")
    went_over("and without the chip", vp9_10, args=("16", "9"), say="nochip")
    tiny = ivf("tiny", "testsrc2=size=96x64:rate=30", *nine); went_over("VP9 that's too small for the chip is decoded here", tiny)
    big = ivf("big", "testsrc2=size=1280x720:rate=30", *nine); went_over("and what's too big", big, say="small")
    # Another size: with a keyframe the chip begins anew, and without one it can't.
    small = ivf("small", "testsrc2=size=192x128:rate=30", *nine, "-lag-in-frames", "0", "-error-resilient", "1"); a, b = packets(vp9), packets(small)
    film = film_of(vp9, a + [(p, t + 40) for p, t in b]); out, said, code, log = run("decode", data=film); got = frames(out, 0, 0)
    check(code == 0 and "changed to 192x128" in said and "chip: true" in said and got == [painted(320, 240, t * 3000) for t in range(40)] + [painted(192, 128, t * 3000) for t in range(40, 80)] and not misused(log), "VP9 goes on with another size from a keyframe", f"{len(got)} {said} {misused(log)[:3]}")
    went_over("and here without one", film_of(vp9, a + [(alone(b[0][0]), 40)] + [(p, t + 40) for p, t in b[1:14]]), most=40)
    for name, film in [("VP8", vp8), ("VP9", vp9), ("AV1", av1)]:
        broken = [(p if i % 7 else p[:len(p) // 2] + os.urandom(len(p) - len(p) // 2), t) for i, (p, t) in enumerate(packets(film), 1)]
        out, said, code, log = run("decode", data=film_of(film, broken)); check(code == 0 and "pictures" in said, f"takes broken {name}: {said}", f"{code} {said}")

def encoders():
    # What the chip says of itself.
    for say, want in [("", "decodes: Mpeg2 H264 Hevc Mpeg4 Vc1 Vp8 Vp9 Av1\nencodes: H264 Hevc"), ("newchip", "Vp9 Av1\nencodes: H264 Hevc Av1"), ("older", "decodes: Mpeg2 H264 Hevc\n"), ("noencoder", "encodes: (it has no encoder)")]:
        out, said, code, log = run("decode", "chip", say=say); check(code == 0 and out.startswith(b"Quadro Made-Up\n") and want in out.decode().replace("Codec.", "") and not misused(log), f"the chip says what it can do{say and f' with {say!r}'}", f"{code} {out} {said} {misused(log)}")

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
    # AV1 needs a newer chip and driver.
    out, said, code, log = run("encode", "/work/out", "4000000", "av1", "reorder", data=raw, say="newchip"); got = open(D + "/out", "rb").read(); units = [got[i:i + 5] for i in range(0, len(got), 5)]
    check(code == 0 and "20 pictures" in said and "0 missing" in said and "AV1, 320x240" in log and "0 between" in log and len(units) == 20 and all(u[:4] == b"\x12\0\x7a\1" for u in units) and not misused(log), "encodes AV1", f"{said} {log} {got[:40]}")
    out, said, code, log = run("encode", "/work/out", "4000000", "av1", data=raw); check(code == 1 and "no encoder for AV1" in said and not misused(log), f"or says why not: {said}", f"{said} {misused(log)}")

def run_part(part):
    try: part()
    except Exception: check(False, f"{part.__name__} went on to the end", traceback.format_exc())

try:
    subprocess.run(["docker", "run", "-d", "--rm", "--network", "none", "--platform", "linux/" + ARCH, "--name", NAME, "-v", f"{BIN}:/programs:ro", "-v", f"{FAKE}:/fake:ro", "-v", f"{D}:/work", "debian:trixie-slim", "sleep", "600"], check=True, capture_output=True)
    parts = [threading.Thread(target=run_part, args=(p,)) for p in (usual, films, free_ones, encoders)]
    for p in parts: p.start()
    for p in parts: p.join()
finally:
    subprocess.run(["docker", "rm", "-f", NAME], capture_output=True)
    subprocess.run(["rm", "-rf", D])
print("PASS" if not bad else f"FAILED: {bad}"); sys.exit(bool(bad))
