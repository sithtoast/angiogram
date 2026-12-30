#!/usr/bin/env python3
"""Encodes and decodes with the made-up driver for VA-API, in a container without a network. Needs Docker and FFmpeg.

Usage: check.py PROCESSOR PROGRAMS DRIVER
PROCESSOR is amd64 or arm64, PROGRAMS a folder with the examples `decode` and `encode` and with `card` from here, all for Linux, and
DRIVER what `build` made. IMAGE is what the container is made of, debian:trixie-slim if nothing is said. With "encoding" or "decoding"
after all that, it's only that half.
"""
import os, struct, subprocess, sys, tempfile, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
import coded, films, told

ARCH, BIN, FAKE = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]); HALF = sys.argv[4] if len(sys.argv) > 4 else ""
D = tempfile.mkdtemp(prefix="va-"); NAME = f"angiogram-va-{ARCH}-{os.getpid()}"; bad = []; BEGUN = time.time(); lock, count = threading.Lock(), [0]

def check(ok, what, more=""):
    print(("ok   " if ok else "BAD  ") + what, f"({time.time() - BEGUN:.0f} s)" if ok else more, flush=True)
    if not ok: bad.append(what)
def run(program, *args, given="/dev/null", to="/dev/null", say="", driver=True):
    """What the program said, how it ended, and what the driver noted. It reads and writes files, as pipes into containers are slow."""
    with lock: count[0] += 1; log = f"log{count[0]}"
    open(f"{D}/{log}", "w").close()
    env = ["-e", "LD_LIBRARY_PATH=/fake"] if driver else []
    r = subprocess.run(["docker", "exec", "-i", "-w", "/work", *env, "-e", "VAFAKE=" + say, "-e", "VAFAKE_LOG=/work/" + log, "-e", "VAFAKE_CODED=/work", NAME, "sh", "-c", 'i=$1 o=$2; shift 2; exec "$@" <"$i" >"$o"', "sh", given, to, "/programs/" + program, *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=100)
    return r.stderr.decode().strip(), r.returncode, open(f"{D}/{log}").read()
def misused(log): return [l for l in log.splitlines() if l.startswith("MISUSE")]
drawn = {}
def film(w, h, n):
    """Test pictures: a file, and what the chip should get."""
    with lock: mine = drawn.setdefault((w, h, n), {"lock": threading.Lock()})
    with mine["lock"]:
        if "sums" in mine: return mine["file"], mine["sums"]
        file = f"film-{w}-{h}-{n}.y4m"; subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate=60", "-frames:v", str(n), "-pix_fmt", "yuv420p", f"{D}/{file}"], check=True)
        sums = []; size = w * h * 3 // 2
        with open(f"{D}/{file}", "rb") as f:
            f.readline()
            for _ in range(n):
                f.read(6); p = f.read(size); mixed = bytearray(w * h // 2); mixed[0::2] = p[w * h:w * h * 5 // 4]; mixed[1::2] = p[w * h * 5 // 4:]
                sums.append("%08x" % zlib.crc32(mixed, zlib.crc32(p[:w * h])))
        mine["file"], mine["sums"] = "/work/" + file, sums; return mine["file"], sums
def ivf(data):
    """Puts what comes in one go into an IVF file, picture by picture."""
    at, begins = 0, []
    while at < len(data):
        kind = data[at] >> 3 & 15; n = k = 0; p = at + 1
        while True:
            n |= (data[p] & 127) << 7 * k; k += 1; p += 1
            if not data[p - 1] & 128: break
        if kind == 2: begins.append(at)
        at = p + n
    all = [data[a:b] for a, b in zip(begins, begins[1:] + [len(data)])]
    return struct.pack("<4sHH4sHHIIII", b"DKIF", 0, 32, b"AV01", 64, 64, 60, 1, len(all), 0) + b"".join(struct.pack("<IQ", len(p), i) + p for i, p in enumerate(all)), all
def shown(name, data, n, w, h, codec="av1"):
    """The decoder here and FFmpeg's have to show the same pictures, and as many as went in. How large they are, too."""
    if codec == "av1": file, all = ivf(data); path = f"{D}/{name}.ivf"; open(path, "wb").write(file)
    else:
        # The example wants H.264 as TV has it. It has no decoder for HEVC without a chip, so `card` does that.
        raw, path, all = f"{D}/{name}.{codec}", f"{D}/{name}.ts", range(n); open(raw, "wb").write(data)
        if codec == "hevc": path = raw
        else: subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", codec, "-i", raw, "-c", "copy", "-bsf:v", "setts=ts=N*1500:time_base=1/90000", path], check=True, capture_output=True)
    if codec == "hevc": said, code, _ = run("card", "read", f"/work/{name}.hevc", f"/work/{name}.y4m", driver=False)
    else: said, code, _ = run("decode", "nochip", given=f"/work/{os.path.basename(path)}", to=f"/work/{name}.y4m", driver=False)
    if code or len(all) != n: return f"{len(all)} packets, {code} {said[:200]}"
    if codec != "av1": path = raw
    a = subprocess.run(["ffmpeg", "-v", "error", "-i", f"{D}/{name}.y4m", "-f", "framemd5", "-"], capture_output=True)
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-f", "framemd5", "-"], capture_output=True)
    x, y = [[l.split()[-1] for l in r.stdout.decode().splitlines() if not l.startswith("#")] for r in (a, b)]
    with open(f"{D}/{name}.y4m", "rb") as f: head = f.readline().decode().split()
    os.remove(f"{D}/{name}.y4m")
    if x != y or len(x) != n or b.stderr: return f"{len(x)} and {len(y)} pictures, {sum(p == q for p, q in zip(x, y))} the same; {b.stderr.decode()[:300]}"
    if len(set(x)) < 2: return "all pictures are the same"
    return "" if (head[1], head[2]) == (f"W{w}", f"H{h}") else f"they're {head[1]} by {head[2]}, not {w} by {h}"

def encoded(name, w, h, say="", made=None, live=False, n=27, rate="6000000"):
    y4m, sums = film(w, h, n); mw, mh = made or (w, h); label = f"{name}, {w} by {h}"; file = name.replace(" ", "-") + f"-{w}"
    said, code, log = run("encode", f"/work/{file}.obu", rate, "av1", *(["live"] if live else []), given=y4m, say=say)
    if code or misused(log): check(False, label, f"{code} {said} {misused(log)[:4]}"); return
    got = [l.split()[-1] for l in log.splitlines() if l.startswith("picture")]
    if got != sums: check(False, label, f"the chip got other pictures: {len(got)} of {n}, {sum(a == b for a, b in zip(got, sums))} the same"); return
    if (made is not None) != (f"make it {mw} by {mh}" in said): check(False, label, f"it doesn't say how large it is: {said}"); return
    wrong = shown(file, open(f"{D}/{file}.obu", "rb").read(), n, mw, mh); check(not wrong, label, wrong)

placed = {}
def real(kind, w, h):
    """Has pictures from x264 or x265 ready for the driver."""
    with lock: mine = placed.setdefault((kind, w, h), [threading.Lock(), False])
    with mine[0]:
        if not mine[1]: coded.write(D, kind, w, h); mine[1] = True
def kind_of(codec, say): return ("main" if "main" in say.split() else "high") if codec == "h264" else "intel" if "intel" in say.split() else "old" if "old" in say.split() else "amd"
def up(v, n): return -(-v // n) * n
def ready(codec, w, h, say):
    kind = kind_of(codec, say); a, b = {"amd": (64, 16), "intel": (8, 8)}.get(kind, (16, 16)); real(kind, up(w, a), up(h, b)); return kind

def encoded26(name, codec, w, h, say="", live=False, n=27, rate=6000000):
    """The same for H.264 and HEVC. These always say their real size, and what's told has to be what's in the headers."""
    y4m, sums = film(w, h, n); label = f"{codec} {name}, {w} by {h}"; file = f"{codec}-{name}-{w}".replace(" ", "-"); kind = ready(codec, w, h, say)
    said, code, log = run("encode", f"/work/{file}.raw", str(rate), codec, *(["live"] if live else []), given=y4m, say=say)
    if code or misused(log) or "decoders make it" in said: check(False, label, f"{code} {said} {misused(log)[:4]}"); return
    got = [l.split()[-1] for l in log.splitlines() if l.startswith("picture")]
    if got != sums: check(False, label, f"the chip got other pictures: {len(got)} of {n}, {sum(a == b for a, b in zip(got, sums))} the same"); return
    wrong = shown(file, open(f"{D}/{file}.raw", "rb").read(), n, w, h, codec) or told.compare26(log, f"{D}/{file}.{codec}", codec, rate, kind == "amd"); check(not wrong, label, wrong)

def fails(name, words, say="", w=640, h=360, driver=True, codec="av1"):
    """It has to end by itself, say why, and leave nothing behind."""
    if codec != "av1": ready(codec, w, h, say)
    y4m, _ = film(w, h, 30); said, code, log = run("encode", "/work/none.obu", "4000000", codec, given=y4m, say=say, driver=driver)
    check(code == 1 and all(x in said for x in words) and not misused(log), name, f"{code} {said} {misused(log)[:4]}")

films_made = {}
def made(name):
    """The film from films.py, only made once."""
    with lock: mine = films_made.setdefault(name, threading.Lock())
    path = f"{D}/{name.replace(' ', '-')}.ivf"
    with mine:
        if not os.path.exists(path): d = films.make(name, path); open(path, "wb").write(d)
    return path

def decoded(name, say="", good=None, chip=True, needs=lambda all: True):
    """The chip has to be told what FFmpeg reads, and what it makes has to be shown in the right order. With `good`, it goes well for so many shown ones, and the decoder here has to go on."""
    path = made(name); codec = name[:3].lower(); base = os.path.basename(path)[:-4]; tag = base + "-" + (say.replace(" ", "-") or "well"); label = f"decoding {name}" + (f", {say}" if say else "")
    said, code, log = run("decode", given=f"/work/{base}.ivf", to=f"/work/{tag}.y4m", say=say); wrong = misused(log)
    if code or wrong or f"chip: {'true' if chip and good is None else 'false'}" not in said: check(False, label, f"{code} {said[:300]} {wrong[:4]}"); return
    want = getattr(told, codec)(path); got = list(told.frames(f"{D}/{tag}.y4m")); os.remove(f"{D}/{tag}.y4m")
    if chip and good is None:
        bad = told.compare(log, want)
        if bad: check(False, label, bad); return
        if not needs(want): check(False, label, "the film doesn't have what it's for"); return
    if len(got) != len(want.shown): check(False, label, f"{len(got)} pictures, not {len(want.shown)}"); return
    good = len(got) if chip and good is None else good or 0
    for i in range(good):
        p = want.shown[i]
        if got[i] != (p["w"], p["h"], told.pattern(p)): check(False, label, f"picture {i} isn't the one with number {p['seen']}, {p['w']} by {p['h']}"); return
    if good < len(got):
        said, code, _ = run("decode", "nochip", given=f"/work/{base}.ivf", to=f"/work/{tag}-here.y4m", driver=False); here = list(told.frames(f"{D}/{tag}-here.y4m")); os.remove(f"{D}/{tag}-here.y4m")
        if got[good:] != here[good:]: check(False, label, f"the decoder here didn't go on well: {[a == b for a, b in zip(got, here)]}"); return
    check(True, label)

def any_of(name, *values): return lambda s: any(t.get(name) in values for t in s.all)
def hidden(s): return any(not t["show_frame"] for t in s.all)

def card(name, say="", codec="av1"):
    kind = [codec] if codec != "av1" else []; end = "obu" if codec == "av1" else codec
    if kind:
        for w, h in ((1920, 1080), (1366, 768)): ready(codec, w, h, say)
        name += f" for {codec}"
    file = name.replace(" ", "-"); said, code, log = run("card", "pretend", file, *kind, say=say); wrong = [l for l in said.splitlines() if l.startswith("BAD")]
    ok = not code and not misused(log) and not wrong; more = f"{code} {wrong[:4]} {misused(log)[:4]} {said[-300:]}"
    # Both cards encode the same 60 shared pictures. Their colours are told once for each, and the bitrate is told as it changes.
    if ok and log.count("straight: 1920 by 1080" if "nostart" in say else "changed: 1920 by 1080, colours 1 1 1") != 120: ok, more = False, "shared pictures weren't changed"
    if ok and sum(log.count(f"shared: {w} by {h}") for w, h in ((1984, 1088), (1920, 1088), (1920, 1080))) != 6: ok, more = False, "shared pictures weren't kept"
    if ok and log.count("bitrate 3000 from 120, 60 a second") != 2: ok, more = False, "the bitrate wasn't changed"
    check(ok, name, more)
    if not ok: return
    for number in (128, 129):
        wrong = shown(f"{file}-{number}", open(f"{D}/{file}-{number}-shared.{end}", "rb").read(), 60, 1920, 1080 if "intel" in say or kind else 1082, codec)
        if kind and not wrong:
            # Where Intel's chip mixes the colours of pictures with blue first for HEVC, it's in the older way.
            mix = {e["matrix_coefficients"] for p in coded.traced(f"{D}/{file}-{number}.{codec}", codec) for e in p if "matrix_coefficients" in e}; want = {6 if codec == "hevc" and "nostart" in say else 1}
            if mix != want: wrong = f"it says that colours are mixed as {mix}, not {want}"
        check(not wrong, f"{name}: what card {number} made", wrong)

def refused(name, say, word):
    said, code, log = run("card", "pretend", "none", say=say); check(code == 1 and said.count("BAD ") == 2 and word in said and not misused(log), name, f"{code} {said[-500:]} {misused(log)[:4]}")

image = os.environ.get("IMAGE", "debian:trixie-slim")
subprocess.run(["docker", "run", "-d", "--rm", "--pull=never", "--platform", f"linux/{ARCH}", "--network", "none", "--name", NAME, "--entrypoint", "sh", "-v", f"{BIN}:/programs:ro", "-v", f"{FAKE}:/fake:ro", "-v", f"{D}:/work", image, "-c", "mkdir -p /dev/dri; echo > /dev/dri/renderD128; echo > /dev/dri/renderD129; sleep 1200"], check=True, stdout=subprocess.DEVNULL)
try:
    # The longest come first.
    jobs = [
        lambda: card("two cards"), lambda: card("two cards of Intel", say="intel"), lambda: card("cards that only encode them as they are", say="intel nostart"),
        *[lambda s=s, w=w, c=c: card(s, w, c) for c in ("h264", "hevc") for s, w in (("two cards", ""), ("cards that only encode them as they are", "intel nostart"))],
        lambda: refused("no sharing", "noshare", "can't use this shared picture"), lambda: refused("no change of colours", "nochange", "can't change colours"), lambda: refused("a change of colours that doesn't begin", "nostart", "can't change colours"),
        lambda: encoded("as AMD does it", 1920, 1080, made=(1920, 1082)), lambda: encoded("as AMD does it", 1280, 720), lambda: encoded("as AMD does it", 3440, 1440, made=(3456, 1440), n=8),
        lambda: encoded("as AMD does it live", 1920, 1080, made=(1920, 1082), live=True), lambda: encoded("as AMD does it", 5120, 1440, n=8), lambda: encoded("as AMD does it", 3840, 1080, made=(3840, 1082), n=8),
        lambda: encoded("as Intel does it", 1920, 1080, say="intel"), lambda: encoded("as Intel does it", 1366, 768, say="intel"), lambda: encoded("as Intel does it live", 5120, 1440, say="intel", live=True, n=8),
        lambda: encoded("with little of the chip", 1280, 720, say="intel less"), lambda: encoded("only with the same bitrate", 1280, 720, say="cbr"), lambda: encoded("with its own marks", 1280, 720, say="timed"),
        lambda: encoded("in parts", 1280, 720, say="parts"), lambda: encoded("a slow chip", 1280, 720, say="slow"), lambda: encoded("more than 256 pictures", 128, 64, n=300),
        lambda: encoded26("as AMD does it", "h264", 1920, 1080), lambda: encoded26("as Intel does it", "h264", 1366, 768, say="intel"), lambda: encoded26("live", "h264", 1280, 720, live=True), lambda: encoded26("of the lesser kind", "h264", 640, 360, say="main less"),
        lambda: encoded26("in more than 256 pictures", "h264", 128, 64, n=300), lambda: encoded26("in parts", "h264", 640, 360, say="parts"), lambda: encoded26("as it is", "h264", 3840, 1088, n=8),
        lambda: encoded26("as AMD does it", "hevc", 1920, 1080), lambda: encoded26("as AMD does it", "hevc", 1366, 768), lambda: encoded26("as Intel does it", "hevc", 1920, 1080, say="intel"), lambda: encoded26("as Intel does it", "hevc", 1366, 768, say="intel less"),
        lambda: encoded26("live", "hevc", 5120, 1440, say="intel", live=True, n=8), lambda: encoded26("with an old driver", "hevc", 640, 360, say="old"), lambda: encoded26("in more than 256 pictures", "hevc", 128, 64, n=300), lambda: encoded26("only with the same bitrate", "hevc", 1280, 720, say="cbr"),
        lambda: fails("no H.264", ["no encoder for H.264"], say="noh26", codec="h264"), lambda: fails("no HEVC", ["no encoder for HEVC"], say="noh26", codec="hevc"), lambda: fails("a chip that refuses one of HEVC", ["refused a picture"], say="refuses", codec="hevc"), lambda: fails("a chip that breaks one of H.264", ["didn't make a picture"], say="broken", codec="h264"),
        lambda: fails("no VA-API", ["libva.so.2 is missing"], driver=False), lambda: fails("no driver for the card", ["no graphics card here"], say="nodriver"), lambda: fails("no AV1", ["no encoder for AV1"], say="noav1"),
        lambda: fails("a chip for small pictures", ["can't encode pictures of 1280 by 720"], say="small", w=1280, h=720), lambda: fails("a chip that refuses one", ["refused a picture"], say="refuses"),
        lambda: fails("a chip that breaks one", ["didn't make a picture"], say="broken"),
    ]
    if HALF == "decoding": jobs = []
    if HALF != "encoding":
        needs = {"AV1": hidden, "AV1 in tiles": any_of("tile_cols", 4), "AV1 with noise": any_of("apply_grain", 1), "AV1 with 10 bits and noise": any_of("apply_grain", 1), "AV1 that's stored narrower": any_of("use_superres", 1), "AV1 with places": any_of("segmentation_enabled", 1),
                 "AV1 of a screen": any_of("using_qmatrix", 1), "AV1 that changes its size": lambda s: len({t["frame_width_minus1"] for t in s.all}) > 1, "AV1 that turns": lambda s: any(any(t["wmtypes"]) for t in s.all), "AV1 without loss": any_of("tx_mode", 0),
                 "VP9": hidden, "VP9 in tiles": any_of("log2_tile_columns", 2), "VP9 with places": any_of("segmentation_enabled", 1), "VP9 with 10 bits": any_of("bit_depth", 10), "VP9 as it happens": any_of("error_resilient_mode", 1), "VP9 without loss": any_of("lossless", 1)}
        jobs += [lambda n=n: decoded(n, needs=needs.get(n, lambda s: True)) for n in films.FILMS]
        # Chips that can't do it, or stop on the way.
        jobs += [lambda n=n, w=w, how=how: decoded(n, w, **how) for n, w, how in [
            ("AV1", "nodecode", {"chip": False}), ("AV1", "small intel", {}), ("AV1 in tiles", "small", {"chip": False}), ("AV1 with 10 bits and noise", "no10", {"chip": False}), ("VP9 with 10 bits", "no10", {"chip": False}),
            ("AV1 as it happens", "stops", {"good": 6}), ("AV1 as it happens", "spoils", {"good": 6}), ("VP9 as it happens", "stops", {"good": 6})]]
    with ThreadPoolExecutor(8) as pool:
        for r in [pool.submit(j) for j in jobs]:
            try: r.result()
            except Exception as e: check(False, "a test itself", repr(e)[:400])
finally:
    subprocess.run(["docker", "kill", NAME], stdout=subprocess.DEVNULL); subprocess.run(["rm", "-rf", D])
print(f"\n{len(bad)} went wrong" if bad else "\nall went well"); sys.exit(bool(bad))
