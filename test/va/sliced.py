#!/usr/bin/env python3
"""Compares what Angiogram tells a chip about H.264 and HEVC with what FFmpeg tells it, number by number.

Usage: sliced.py PROGRAMS DRIVER [WORD]
Both decode the same films with the made-up driver, in containers without a network. PROGRAMS is a folder with the example `decode` for
Linux, and DRIVER what `build` made, both for the processor that the containers run on. IMAGE is what the one for Angiogram is made of,
and FFMPEG_IMAGE one with an FFmpeg that knows VA-API, at FFMPEG_AT in it: Jellyfin's has one. With WORD, only films with that in their names are tried.

What's shown is compared as well: the driver paints a pattern that says which picture it is, and those have to come in the order of their times.
Some of the films have headers changed here, to have what no encoder at hand does. Nobody could decode those, but the driver doesn't mind.

After that come films that aren't whole, change on the way, or that the chip can't do.
Needs Docker, and FFmpeg with x264 and x265.
"""
import json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
import coded, told as others

BIN, FAKE = map(os.path.abspath, sys.argv[1:3]); WORD = sys.argv[3] if len(sys.argv) > 3 else ""
D = tempfile.mkdtemp(prefix="sliced-"); BEGUN = time.time(); bad = []
AT = os.environ.get("FFMPEG_AT", "/usr/lib/jellyfin-ffmpeg"); PLAIN = "noise=alls=8:allf=t"; FADES = "fade=in:0:20,fade=out:25:20"

def x264(params, *more, size="640x360", n=50, filters=PLAIN, dots="yuv420p"): return ("h264", size, n, filters, dots, ["-c:v", "libx264", "-preset", "medium", "-x264-params", params, *more])
def x265(params, *more, size="640x360", n=50, filters=PLAIN, dots="yuv420p"): return ("hevc", size, n, filters, dots, ["-c:v", "libx265", "-preset", "medium", "-x265-params", "log-level=none:" + params, *more])
FILMS = {
    "H.264": x264("keyint=20"), "H.264 of the simplest kind": x264("keyint=20", "-profile:v", "baseline"), "H.264 of the main kind": x264("keyint=25:bframes=3", "-profile:v", "main"),
    "H.264 with many pictures to refer to": x264("ref=16:bframes=8:b-pyramid=normal:b-adapt=2:keyint=40", size="320x192"), "H.264 in slices": x264("slices=5:keyint=20"), "H.264 without arithmetic": x264("cabac=0:keyint=20"),
    "H.264 that fades": x264("weightp=2:weightb=1:bframes=3:keyint=60", filters=FADES), "H.264 with its own scales": x264("cqm=jvt:keyint=20"), "H.264 without softened edges": x264("no-deblock=1:keyint=20"),
    "H.264 with edges softened less": x264("deblock=-3,2:keyint=20"), "H.264 with other sizes": x264("keyint=20", size="638x346"), "H.264 that begins in between": x264("open-gop=1:keyint=15:bframes=5"),
    "H.264 without keyframes": x264("intra-refresh=1:keyint=20:bframes=0"), "H.264 with directions from later": x264("direct=temporal:bframes=4:keyint=30"), "H.264 without pictures from later": x264("bframes=0:ref=4:keyint=30"),
    "H.264 of 1080p": x264("keyint=10", size="1920x1080", n=12), "H.264 with coarser colours": x264("chroma-qp-offset=5:qp=30:keyint=20"), "H.264 with wide dots": x264("keyint=20", filters=PLAIN + ",setsar=4/3"),
    "H.264 with cut edges": x264("keyint=20:crop-rect=6,4,10,8"), "HEVC": x265("keyint=20"), "HEVC in slices": x265("slices=4:keyint=20", size="1280x720", n=24), "HEVC by rows": x265("wpp=1:keyint=20:ctu=32"), "HEVC without rows": x265("wpp=0:keyint=20"),
    "HEVC with many pictures to refer to": x265("ref=8:bframes=8:b-pyramid=1:keyint=40:max-merge=5:min-cu-size=8", size="320x192"), "HEVC that fades": x265("weightp=1:weightb=1:bframes=3:keyint=60", filters=FADES),
    "HEVC with 10 bits": x265("keyint=20", dots="yuv420p10le"), "HEVC with 10 bits that fades": x265("weightp=1:weightb=1:keyint=60", filters=FADES, dots="yuv420p10le"), "HEVC with scales": x265("scaling-list=default:keyint=20"),
    "HEVC with other sizes": x265("keyint=20", size="638x346"), "HEVC that begins in between": x265("open-gop=1:keyint=15:bframes=5"), "HEVC of keyframes": x265("keyint=1"), "HEVC without softened edges": x265("deblock=0:no-deblock=1:keyint=20"),
    "HEVC with edges softened less": x265("deblock=-3,2:keyint=20"), "HEVC without evening out": x265("sao=0:keyint=20"), "HEVC with all shapes": x265("rect=1:amp=1:tskip=1:keyint=20:rd=4"), "HEVC without loss": x265("lossless=1:keyint=10", n=20),
    "HEVC with coarser colours": x265("cbqpoffs=4:crqpoffs=-3:keyint=20"), "HEVC of 1080p": x265("keyint=10", size="1920x1080", n=12), "HEVC with small squares": x265("ctu=16:min-cu-size=8:max-tu-size=16:keyint=20"), "HEVC with the same quality": x265("qp=30:aq-mode=0:keyint=20:cutree=0"),
    "HEVC without pictures from later": x265("bframes=0:ref=4:keyint=30"), "HEVC with a lot between": x265("bframes=16:keyint=60:rc-lookahead=30:temporal-layers=3"), "HEVC with wide dots": x265("sar=4\\:3:keyint=20"), "HEVC only from inside": x265("constrained-intra=1:keyint=20"),
}


def scales():
    """A file for x265 with other numbers everywhere."""
    out = []; n = 0
    for size, many in (("4X4", 16), ("8X8", 64), ("16X16", 64), ("32X32", 64)):
        for way in ("INTRA", "INTER"):
            for part in ("LUMA", "CHROMAU", "CHROMAV"):
                n += 1; out.append(f"{way}{size}_{part} =\n" + ",".join(str(16 + (i * (n + 2) + n * 7) % 90) for i in range(many)) + ",")
                if many == 64 and size != "8X8": out.append(f"{way}{size}_{part}_DC =\n{20 + n},")
    return "\n".join(out) + "\n"

def bits(d): return "".join(f"{b:08b}" for b in d)
def packed(b): return bytes(int(b[i:i + 8].ljust(8, "0"), 2) for i in range(0, len(b), 8))
def ue(v): b = f"{v + 1:b}"; return "0" * (len(b) - 1) + b
def headers(path, codec, kind, change):
    """Changes the bits of all headers of one kind in a film. `change` gets those bits and where each number is."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", codec, "-i", path, "-c", "copy", "-bsf:v", "trace_headers", "-f", "null", "-"], capture_output=True, text=True, errors="replace"); units = []
    for l in r.stderr.splitlines():
        if not l.startswith("[trace_headers"): continue
        l = l.split("] ", 1)[1].strip(); m = re.match(r"(\d+)\s+(\S+)\s+([01]+) = (-?\d+)$", l)
        if m: units[-1][1].setdefault(m[2], (int(m[1]), len(m[3]), int(m[4])))
        elif l.startswith("Packet:"): units.append(["", {}])
        else: units.append([l, {}])
    want = [at for name, at in units if name == kind]; out = []; n = 0; types = {"Picture Parameter Set": [34 << 1], "Slice Header": [5, 1]}[kind]
    for p in coded.parts(open(path, "rb").read()):
        if (p[0] & 126 if codec == "hevc" else p[0] & 31) in types:
            # Those at the very beginning are told once more, before the first packet.
            at = want[n + (len(want) - sum((q[0] & 126 if codec == "hevc" else q[0] & 31) in types for q in coded.parts(open(path, "rb").read())))] if kind == "Picture Parameter Set" else want[n]
            n += 1; p = re.sub(rb"\x00\x00(?=[\x00-\x03])", b"\x00\x00\x03", packed(change(bits(coded.plain(p)), at)))
        out.append(b"\0\0\0\1" + p)
    open(path, "wb").write(b"".join(out))
def tiles(more):
    def change(b, at): k = at["tiles_enabled_flag"][0]; assert at["entropy_coding_sync_enabled_flag"][0] == k + 1; return b[:k] + "1" + b[k + 1] + more + b[k + 2:]
    return lambda path: headers(path, "hevc", "Picture Parameter Set", change)
def for_long(b, at): k = at.get("long_term_reference_flag"); return b[:k[0]] + "1" + b[k[0] + 1:] if k else b
SHOWN = {"H.264 with cut edges": (624, 348, (6, 4)), "H.264 with wide dots": (640, 360, (0, 0), "4:3"), "HEVC with wide dots": (640, 360, (0, 0), "4:3")}
CHANGED = {
    "HEVC in equal tiles": (x265("wpp=1:keyint=20", size="1280x720", n=12), tiles(ue(2) + ue(1) + "11")), "HEVC in tiles": (x265("wpp=1:keyint=20", size="1280x720", n=12), tiles(ue(3) + ue(2) + "0" + ue(2) + ue(4) + ue(0) + ue(3) + ue(4) + "0")),
    "H.264 with pictures kept for long": (x264("bframes=0:ref=3:weightp=0:keyint=12"), lambda path: headers(path, "h264", "Slice Header", for_long)),
}
FILMS.update({n: f for n, (f, _) in CHANGED.items()}); FILMS["HEVC with its own scales"] = x265("keyint=20:scaling-list=" + D + "/scales.txt")

def check(ok, what, more=""):
    print(("ok   " if ok else "BAD  ") + what, "" if ok else more, flush=True)
    if not ok: bad.append(what)

def make(name):
    codec, size, n, filters, dots, how = FILMS[name]; path = f"{D}/{name.replace(' ', '-')}.ts"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25,{filters}", "-frames:v", str(n), "-pix_fmt", dots, *how, path], capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr[-300:])
    if name in CHANGED:
        raw = path[:-3] + ".raw"; times = [int(p["pts"]) for p in packets(path)]; subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-c", "copy", "-f", codec, raw], check=True); CHANGED[name][1](raw)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", codec, "-i", raw, "-c", "copy", "-bsf:v", f"setts=pts={'+'.join(f'eq(N\\,{i})*{t}' for i, t in enumerate(times))}:dts=N*3600:time_base=1/90000", path], check=True); os.remove(raw)
    return path
def packets(path): return json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "packet=pts,flags", "-of", "json", path], capture_output=True, text=True).stdout)["packets"]

def inside(box, env, *what):
    r = subprocess.run(["docker", "exec", "-w", "/work", *[x for k, v in env.items() for x in ("-e", f"{k}={v}")], box, "sh", "-c", *what], capture_output=True, text=True, errors="replace"); return r.returncode, r.stdout + r.stderr

def told(log):
    """Each picture: its kind, what's said of it, its scales, and its slices, each with how long it is and a sum over it."""
    out = []
    for l in log.splitlines():
        w = l.split()
        if l.startswith("said26"): out.append([int(w[2]), bytes.fromhex(w[4]), b"" if w[5] == "-" else bytes.fromhex(w[5]), []])
        if l.startswith("piece26"): out[-1][3].append((w[2], w[3], bytes.fromhex(w[4])))
    return out

def number(d, at, n=4): return int.from_bytes(d[at:at + n], "little", signed=n == 4)
def even(p):
    """The same with pictures in an order that doesn't depend on where someone keeps them."""
    kind, pic, scales, slices = p; hevc = kind in (17, 18); step, many = (28, 15) if hevc else (36, 16); pic = bytearray(pic)
    # Without pieces that are stored as they are, how those are stored doesn't matter. FFmpeg writes 0 less 1.
    if hevc and not pic[452] & 8: pic[459:461] = pic[465:467] = bytes(2)
    refs = [bytes(pic[step + i * step:step * 2 + i * step]) for i in range(many)]; pic[step:step * (many + 1)] = b"".join(sorted(refs, key=lambda r: (number(r, 0) == 0, number(r, 0)))); out = []
    # What's left over at the end isn't always emptied.
    scales = scales[:1000 if hevc else 224]
    for size, total, s in slices:
        lists = []
        if not hevc: # Weights that aren't used, for brightness and for colours.
            s = bytearray(s)
            for at, n in ((2334, 128), (2464, 256), (2722, 128), (2852, 256)):
                if not s[at]: s[at + 2:at + 2 + n] = bytes(n)
            if not any(s[at] for at in (2334, 2464, 2722, 2852)): s[2332:2334] = bytes(2)
        if hevc and number(s, 52) >> 2 & 3 == 2: s = bytearray(s); s[53] |= 16 # Which list a slice looks in that has none.
        if hevc: s = bytearray(s); lists = [number(refs[k], 0) if k < many else None for k in s[20:50]]; s[20:50] = bytes(30)
        out.append((size, total, lists, bytes(s)))
    return bytes(pic), scales, out
def as_ours(p):
    """FFmpeg counts H.264's pictures from 65536 on if they say their order themselves. How long those numbers are, it only knows for such,
    and whether it says that the picture itself will be referred to also depends on when it's shown. That's said once more elsewhere."""
    kind, pic, scales, slices = p
    if kind in (17, 18): return p
    pic = bytearray(pic); own = pic[621] >> 4 & 3; slices = [(a, b, bytearray(s)) for a, b, s in slices]
    def less(d, at):
        if number(d, at) or number(d, at + 8) != 1:
            for k in (12, 16): d[at + k:at + k + 4] = (number(d, at + k) - 65536).to_bytes(4, "little", signed=True)
    if own == 0:
        for i in range(17): less(pic, i * 36)
        for _, _, s in slices:
            for i in range(64): less(s, 28 + i * 36)
    else: pic[621] &= 63; pic[622] &= 252
    pic[8] = 8 if pic[633] & 4 else 0
    return kind, bytes(pic), scales, [(a, b, bytes(s)) for a, b, s in slices]
def differ(a, b): return [(i, a[i], b[i]) for i in range(min(len(a), len(b))) if a[i] != b[i]] + ([("sizes", len(a), len(b))] if len(a) != len(b) else [])

def compare(name, ours, theirs):
    if len(ours) != len(theirs): return f"told of {len(ours)} pictures, and FFmpeg of {len(theirs)}"
    for i, (a, b) in enumerate(zip(ours, theirs)):
        if a[0] != b[0] and {a[0], b[0]} != {17, 18} and not {a[0], b[0]} <= {6, 7, 13}: return f"kinds {a[0]} and {b[0]}"
        (p, s, x), (q, t, y) = even(a), even(as_ours(b))
        if p != q: return f"picture {i + 1}: {differ(p, q)[:12]}"
        if s != t: return f"scales of picture {i + 1}: {differ(s, t)[:12]}"
        if len(x) != len(y): return f"slices of picture {i + 1}: {len(x)} and {len(y)}"
        for k, (u, v) in enumerate(zip(x, y)):
            if u != v: return f"slice {k + 1} of picture {i + 1}: {u[:2]} {v[:2]} lists {u[2] == v[2] or (u[2], v[2])} {differ(u[3], v[3])[:12]}"
    return ""

def shown(path, w, h, cut=(0, 0), dot="1:1"):
    """Whether the pictures come in the order of their times. `cut` is how much isn't shown at the left and at the top."""
    times = [int(p["pts"]) for p in packets(path)]; want = [k + 1 for k in sorted(range(len(times)), key=lambda k: times[k])]; n = 0; x, y = cut
    with open(path[:-3] + ".y4m", "rb") as f: head = f.readline().decode().split()
    if "A" + dot not in head: return f"dots of {head}"
    for n, (a, b, d) in enumerate(others.frames(path[:-3] + ".y4m"), 1):
        if (a, b) != (w, h): return f"{a} by {b}"
        if n > len(want): return "more pictures than there are"
        whole = others.pattern({"seen": want[n - 1], "w": w + x, "h": h + y}); parts = [(0, w + x, x, y, w, h)] + [((w + x) * (h + y) + i * ((w + x) // 2 * ((h + y) // 2)), (w + x) // 2, x // 2, y // 2, w // 2, h // 2) for i in range(2)]
        if x or y: whole = b"".join(whole[at + (r + top) * wide + left:][:across] for at, wide, left, top, across, down in parts for r in range(down))
        if d != whole: return f"picture {n} isn't the one with number {want[n - 1]}"
    return "" if n == len(want) else f"only {n} pictures of {len(want)}"

def one(name):
    path = make(name); base = os.path.basename(path)[:-3]
    code, said = inside(OURS, {"LD_LIBRARY_PATH": "/fake", "VAFAKE_LOG": f"/work/{base}.ours"}, 'exec /programs/decode <"$1.ts" >"$1.y4m"', "sh", base)
    if code or "chip: true" not in said: return check(False, name, f"{code} {said[-300:]}")
    log = open(f"{D}/{base}.ours").read(); wrong = [l for l in log.splitlines() if l.startswith("MISUSE")]
    if wrong: return check(False, name, str(wrong[:4]))
    code, said = inside(THEIRS, {"VAFAKE": "reads", "VAFAKE_LOG": f"/work/{base}.theirs"}, f'exec {AT}/ffmpeg -v error -threads 1 -init_hw_device vaapi=va:/dev/dri/renderD128 -hwaccel vaapi -hwaccel_flags allow_profile_mismatch -hwaccel_device va -hwaccel_output_format vaapi -i "$1.ts" -an -f null -', "sh", base)
    try: want = told(open(f"{D}/{base}.theirs").read())
    except OSError: want = []
    if not want: return check(False, name, f"FFmpeg: {code} {said[-400:]}")
    wrong = compare(name, told(log), want) or shown(path, *SHOWN.get(name, (*map(int, FILMS[name][1].split("x")),))); check(not wrong, name, wrong)
    if not wrong:
        for e in ("ts", "y4m", "ours", "theirs"): os.remove(f"{D}/{base}.{e}")

def ours(base, say=""):
    code, said = inside(OURS, {"LD_LIBRARY_PATH": "/fake", "VAFAKE": say, "VAFAKE_LOG": f"/work/{base}.ours"}, 'exec /programs/decode <"$1.ts" >"$1.y4m"', "sh", base); path = f"{D}/{base}.ours"; log = open(path).read() if os.path.exists(path) else ""
    return code, said, [l for l in log.splitlines() if l.startswith("MISUSE")], log
def known(base):
    """The size of each picture and the driver's number for it, or none if it's not one of the driver's."""
    out = []
    for w, h, d in others.frames(f"{D}/{base}.y4m"): out.append((w, h, next((n for n in range(1, 256) if d == others.pattern({"seen": n, "w": w, "h": h})), None)))
    return out
def film(base, codec, size, n, how, dots="yuv420p", filters=PLAIN, later=0):
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate=25,{filters}", "-frames:v", str(n), "-pix_fmt", dots, "-c:v", "libx264" if codec == "h264" else "libx265", *how, "-output_ts_offset", str(later), f"{D}/{base}.ts"], capture_output=True, text=True)
    if r.returncode: raise Exception(r.stderr[-300:])
def sums(path): r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", "-f", "framemd5", "-"], capture_output=True, text=True); return [l.split()[-1] for l in r.stdout.splitlines() if not l.startswith("#")]
def how(codec, x="keyint=10"): return ["-x264-params", x] if codec == "h264" else ["-x265-params", "log-level=none:" + x]

def here(name, base, codec, make, say=""):
    """The chip can't do it, so the decoder here does, and shows what FFmpeg does."""
    make(base); code, said, wrong, _ = ours(base, say); a, b = sums(f"{D}/{base}.y4m"), sums(f"{D}/{base}.ts"); check(not code and not wrong and "chip: false" in said and a == b and a, name, f"{code} {said[-300:]} {wrong[:3]} {len(a)} and {len(b)} pictures")
def says(name, base, make, word, say=""):
    make(base); code, said, wrong, _ = ours(base, say); check(code and not wrong and word in said, name, f"{code} {said[-300:]} {wrong[:3]}")
def two_sizes(codec):
    film("a" + codec, codec, "320x240", 12, how(codec)); film("b" + codec, codec, "500x282", 12, how(codec), later=10); open(f"{D}/two-{codec}.ts", "wb").write(open(f"{D}/a{codec}.ts", "rb").read() + open(f"{D}/b{codec}.ts", "rb").read())
    code, said, wrong, _ = ours("two-" + codec); got = known("two-" + codec); sizes = [(w, h) for w, h, _ in got]
    check(not code and not wrong and "chip: true" in said and sizes == [(320, 240)] * 12 + [(500, 282)] * 12 and sorted(n for *_, n in got) == list(range(1, 25)), f"{codec} of two sizes", f"{code} {said[-300:]} {wrong[:3]} {got}")
def torn(codec):
    """A few packets are gone, now and then. All that's shown has to be a picture that the chip made."""
    base = "torn-" + codec; film(base, codec, "640x360", 100, how(codec, "keyint=25:bframes=3")); d = open(f"{D}/{base}.ts", "rb").read(); all = [d[i:i + 188] for i in range(0, len(d), 188)]
    open(f"{D}/{base}.ts", "wb").write(b"".join(p for i, p in enumerate(all) if i < 40 or i % 97 not in (5, 6, 7) or (p[1] & 31) << 8 | p[2] != 256)); code, said, wrong, _ = ours(base); got = known(base)
    check(not code and not wrong and "chip: true" in said and 60 < len(got) <= 100 and all_there(got), f"{codec} with holes ({len(got)} pictures of 100)", f"{code} {said[-300:]} {wrong[:4]} {got[:20]}")
def in_between():
    """It begins without a keyframe, and the pictures become whole bit by bit."""
    film("late", "h264", "640x360", 60, how("h264", "intra-refresh=1:keyint=20:bframes=0:ref=1")); d = open(f"{D}/late.ts", "rb").read(); all = [d[i:i + 188] for i in range(0, len(d), 188)]; video = [i for i, p in enumerate(all) if (p[1] & 31) << 8 | p[2] == 256]; begins = [i for i in video if all[i][1] & 64]
    open(f"{D}/late.ts", "wb").write(b"".join(p for i, p in enumerate(all) if i < 8 and i not in video or i >= begins[5])); code, said, wrong, _ = ours("late"); got = known("late"); wrong = wrong[1:] if wrong[:1] == ["MISUSE: picture 0 was never made"] else ["no picture stood in"] # That's the one that nobody made.
    check(not code and not wrong and "chip: true" in said and len(got) >= 40 and all_there(got), f"H.264 that begins without a keyframe ({len(got)} pictures of 55)", f"{code} {said[-300:]} {wrong[:4]} {got[:8]}")
def all_there(got): n = [n for *_, n in got]; return None not in n and len(set(n)) == len(n)
def stops(codec, say):
    """The chip doesn't do the seventh picture. It goes on at the next keyframe."""
    base = f"{say}-{codec}"; film(base, codec, "640x360", 40, how(codec, "keyint=10:bframes=0:scenecut=0")); code, said, wrong, _ = ours(base, say); got = known(base)
    check(not code and not wrong and "chip: true" in said and all_there(got) and len(got) == 36, f"{codec}, {say}", f"{code} {said[-300:]} {wrong[:4]} {[n for *_, n in got]}")
def mixed_ways():
    """First whole pictures, then some with two moments, and then whole ones again. The chip only does the first and the last."""
    film("m1", "h264", "640x360", 10, how("h264")); film("m2", "h264", "640x360", 10, ["-flags", "+ilme+ildct", *how("h264")], filters="interlace", later=10); film("m3", "h264", "640x360", 10, how("h264"), later=20); open(f"{D}/ways.ts", "wb").write(b"".join(open(f"{D}/m{i}.ts", "rb").read() for i in (1, 2, 3)))
    code, said, wrong, _ = ours("ways"); got = known("ways"); n = [n for *_, n in got]; k = [i for i, x in enumerate(n) if x is None]; check(not code and not wrong and len(got) == 30 and k == list(range(10, 20)) and sorted(x for x in n if x) == list(range(1, 21)), "H.264 of both ways", f"{code} {said[-300:]} {wrong[:3]} {n}")
LAST = {
    **{f"{c} of two sizes": lambda c=c: two_sizes(c) for c in ("h264", "hevc")}, **{f"{c} with holes": lambda c=c: torn(c) for c in ("h264", "hevc")}, **{f"{c}, {s}": lambda c=c, s=s: stops(c, s) for c in ("h264", "hevc") for s in ("stops", "spoils")}, "H.264 of both ways": mixed_ways, "H.264 that begins without a keyframe": in_between,
    "no chip for H.264": lambda: here("no chip for H.264", "none", "h264", lambda b: film(b, "h264", "640x360", 20, how("h264")), "noh26"), "H.264 with more colours": lambda: says("H.264 with more colours", "more4", lambda b: film(b, "h264", "640x360", 5, how("h264"), "yuv422p"), "can't"),
    "H.264 that's too large for the chip": lambda: here("H.264 that's too large for the chip", "large", "h264", lambda b: film(b, "h264", "1280x720", 20, how("h264")), "small"),
    "interlaced H.264": lambda: here("interlaced H.264", "fields", "h264", lambda b: film(b, "h264", "640x360", 20, ["-flags", "+ilme+ildct", *how("h264")], filters="interlace")), "no chip for HEVC": lambda: says("no chip for HEVC", "nohevc", lambda b: film(b, "hevc", "640x360", 5, how("hevc")), "can't decode this kind", "noh26"),
    "HEVC with 10 bits without a chip for it": lambda: says("HEVC with 10 bits without a chip for it", "no10", lambda b: film(b, "hevc", "640x360", 5, how("hevc"), "yuv420p10le"), "can't decode", "no10"), "HEVC with more colours": lambda: says("HEVC with more colours", "more", lambda b: film(b, "hevc", "640x360", 5, how("hevc"), "yuv444p"), "can't decode"),
}

def box(name, image, *more):
    subprocess.run(["docker", "run", "-d", "--rm", "--pull=never", "--network", "none", "--name", name, "--entrypoint", "sh", "-v", f"{D}:/work", *more, image, "-c", "mkdir -p /dev/dri; : >/dev/dri/renderD128; exec sleep 600"], check=True, stdout=subprocess.DEVNULL); return name
OURS, THEIRS = f"angiogram-ours-{os.getpid()}", f"angiogram-theirs-{os.getpid()}"
try:
    box(OURS, os.environ.get("IMAGE", "debian:trixie-slim"), "-v", f"{BIN}:/programs:ro", "-v", f"{FAKE}:/fake:ro")
    box(THEIRS, os.environ.get("FFMPEG_IMAGE", "jellyfin/jellyfin:latest"), *[x for l in ("libva.so.2", "libva-drm.so.2") for x in ("-v", f"{FAKE}/{l}:{AT}/lib/{l}:ro")])
    open(f"{D}/scales.txt", "w").write(scales())
    with ThreadPoolExecutor(6) as pool:
        def safe(n):
            try: LAST[n]() if n in LAST else one(n)
            except Exception as e: check(False, n, repr(e)[:400])
        list(pool.map(safe, [n for n in [*FILMS, *LAST] if WORD in n]))
finally:
    subprocess.run(["docker", "kill", OURS, THEIRS], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if not os.environ.get("KEEP"): subprocess.run(["rm", "-rf", D])
    else: print(D)
print(f"\n{len(bad)} went wrong" if bad else "\nall went well", f"({time.time() - BEGUN:.0f} s)"); sys.exit(bool(bad))
