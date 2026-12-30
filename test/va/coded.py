"""Pictures for the made-up driver to put behind headers for H.264 and HEVC, so that decoders have something real: without their own headers.

x264 and x265 make them. Neither makes HEVC pictures from the same picture twice, which Intel's chips want, so those are written here.
"""
import random, re, struct, subprocess

def traced(path, codec):
    """What FFmpeg reads in the headers of a film: for each packet, its parts, each with a kind, its numbers, and where the last one ends."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-f", codec, "-i", path, "-c", "copy", "-bsf:v", "trace_headers", "-f", "null", "-"], capture_output=True, text=True, errors="replace")
    packets = []; now = None
    for l in r.stderr.splitlines():
        if not l.startswith("[trace_headers"): continue
        l = l.split("] ", 1)[1].strip()
        if l.startswith("Packet:"): packets.append([]); now = None; continue
        if not packets: continue
        m = re.match(r"(\d+)\s+(\S+)\s+([01]+) = (-?\d+)$", l)
        if not m: now = {"kind": l, "end": 0} if not l.startswith("Slice Data") else None; packets[-1].extend([now] if now else []); continue
        if now is not None: now.setdefault(m[2], int(m[4])); now["end"] = int(m[1]) + len(m[3])
    return packets

def plain(d): return re.sub(rb"\x00\x00\x03", b"\x00\x00", d)
def parts(d):
    """The parts of a film, without marks. None ends with a zero."""
    return [p.rstrip(b"\0") for p in re.split(rb"\x00\x00\x01", d)[1:]]

LESS = [128,176,208,240,128,167,197,227,128,158,187,216,123,150,178,205,116,142,169,195,111,135,160,185,105,128,152,175,100,122,144,166,95,116,137,158,90,110,130,150,85,104,123,142,81,99,117,135,77,94,111,128,73,89,105,122,69,85,100,116,66,80,95,110,
    62,76,90,104,59,72,86,99,56,69,81,94,53,65,77,89,51,62,73,85,48,59,69,80,46,56,66,76,43,53,63,72,41,50,59,69,39,48,56,65,37,45,54,62,35,43,51,59,33,41,48,56,32,39,46,53,30,37,43,50,29,35,41,48,
    27,33,39,45,26,31,37,43,24,30,35,41,23,28,33,39,22,27,32,37,21,26,30,35,20,24,29,33,19,23,27,31,18,22,26,30,17,21,25,28,16,20,23,27,15,19,22,25,14,18,21,24,14,17,20,23,13,16,19,22,12,15,18,21,12,14,17,20,
    11,14,16,19,11,13,15,18,10,12,15,17,10,12,14,16,9,11,13,15,9,11,12,14,8,10,12,14,8,9,11,13,7,9,11,12,7,9,10,12,7,8,10,11,6,8,9,11,6,7,9,10,6,7,8,9,2,2,2,2]
BACK = [0,0,1,2,2,4,4,5,6,7,8,9,9,11,11,12,13,13,15,15,16,16,18,18,19,19,21,21,22,22,23,24,24,25,26,26,27,27,28,29,29,30,30,30,31,32,32,33,33,33,34,34,35,35,35,36,36,36,37,37,37,38,38,63]
class Packer:
    """Packs bits as HEVC does: by their odds, which it learns."""
    def __init__(s, coarse, first):
        s.low, s.range, s.first, s.waiting, s.bits = 0, 510, True, 0, []; s.odds = {}
        for name, values in first.items():
            for i, v in enumerate(values): n = max(1, min(126, (((v >> 4) * 5 - 45) * coarse >> 4) + ((v & 15) << 3) - 16)); s.odds[name, i] = [n - 64, 1] if n > 63 else [63 - n, 0]
    def out(s, b):
        if s.first: s.first = False
        else: s.bits.append(b)
        s.bits += [1 - b] * s.waiting; s.waiting = 0
    def grow(s):
        while s.range < 256:
            if s.low < 256: s.out(0)
            elif s.low >= 512: s.low -= 512; s.out(1)
            else: s.low -= 256; s.waiting += 1
            s.range <<= 1; s.low <<= 1
    def put(s, name, i, b):
        o = s.odds[name, i]; less = LESS[o[0] * 4 + (s.range >> 6 & 3)]; s.range -= less
        if b != o[1]:
            s.low += s.range; s.range = less
            if o[0] == 0: o[1] ^= 1
            o[0] = BACK[o[0]]
        else: o[0] = min(o[0] + 1, 62)
        s.grow()
    def even(s, v, n):
        for i in range(n - 1, -1, -1):
            s.low <<= 1
            if v >> i & 1: s.low += s.range
            if s.low >= 1024: s.out(1); s.low -= 1024
            elif s.low < 512: s.out(0)
            else: s.low -= 512; s.waiting += 1
    def end(s, last):
        s.range -= 2
        if not last: s.grow(); return
        s.low += s.range; s.range = 2; s.grow(); s.out(s.low >> 9 & 1); s.bits += [s.low >> 8 & 1, 1]
    def whole(s): b = s.bits + [0] * (-len(s.bits) % 8); return bytes(int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b), 8))

def from_two(w, h, seed, coarse=30, most=6, least=3):
    """A picture of HEVC whose blocks are moved ones of one or two others. Nothing else is in it."""
    r = random.Random(seed); p = Packer(coarse, {"split": [107, 139, 126], "skip": [197, 185, 201], "alone": [134], "halves": [154], "merge": [154], "which": [137], "from": [95, 79, 63, 31, 31], "moves": [169], "more": [198], "guess": [168], "rest": [79]})
    cell = 1 << least; across, down = w // cell, h // cell; deep = [[None] * across for _ in range(down)]; still = [[0] * across for _ in range(down)]
    def near(t, x, y): return [t[b][a] for a, b in ((x // cell - 1, y // cell), (x // cell, y // cell - 1)) if a >= 0 and b >= 0 and t[b][a] is not None]
    def move():
        v = [r.choice((0, 0, 1, -1, 2, -3, 9, -17, 40)) for _ in range(2)]
        for n in v: p.put("moves", 0, int(n != 0))
        for n in v:
            if n: p.put("more", 0, int(abs(n) > 1))
        for n in v:
            if abs(n) > 1:
                m, k = abs(n) - 2, 1
                while m >= 1 << k: p.even(1, 1); m -= 1 << k; k += 1
                p.even(0, 1); p.even(m, k)
            if n: p.even(int(n < 0), 1)
        p.put("guess", 0, r.randrange(2))
    def block(x, y, size, d):
        if x >= w or y >= h: return
        n = 1 << size; split = x + n > w or y + n > h
        if not split and size > least: split = r.random() < 0.3; p.put("split", sum(v > d for v in near(deep, x, y)), int(split))
        if split:
            for b in (0, n // 2):
                for a in (0, n // 2): block(x + a, y + b, size - 1, d + 1)
            return
        skip = r.random() < 0.5; p.put("skip", sum(near(still, x, y)), int(skip))
        if not skip: p.put("alone", 0, 0); p.put("halves", 0, 1); p.put("merge", 0, 0)
        if skip:
            k = r.randrange(5); p.put("which", 0, int(k > 0))
            for i in range(1, min(k + 1, 4)): p.even(int(i < k), 1)
        else:
            way = r.randrange(3); p.put("from", d, int(way == 2))
            if way < 2: p.put("from", 4, way)
            if way != 1: move()
            if way != 0: move()
            p.put("rest", 0, 0)
        for b in range(y // cell, (y + n) // cell):
            for a in range(x // cell, (x + n) // cell): deep[b][a] = d; still[b][a] = int(skip)
    big = 1 << most; all = [(x, y) for y in range(0, h, big) for x in range(0, w, big)]
    for i, (x, y) in enumerate(all): block(x, y, most, 0); p.end(i == len(all) - 1)
    return p.whole()

def make(kind, w, h, n=9):
    """All pictures of a film: "high" and "main" are H.264, and "amd", "intel" and "old" what the made-up driver says of HEVC. The first is a key."""
    hevc = kind in ("amd", "intel", "old"); codec = "hevc" if hevc else "h264"
    args = ["-c:v", "libx264", "-profile:v", kind, "-x264-params", f"ref=1:bframes=0:weightp=0:8x8dct={int(kind == 'high')}:cabac=1:no-psy=1:deblock=0\\,0:slices=1:threads=1:keyint=600:scenecut=0:rc-lookahead=0:crf=26:chroma-qp-offset=0"] if not hevc else \
        ["-c:v", "libx265", "-x265-params", "log-level=0:ref=1:bframes=0:weightp=0:weightb=0:max-tu-size=32:rect=1:amp=1:signhide=0:strong-intra-smoothing=0:temporal-mvp=0:aq-mode=1:max-merge=5:wpp=0:frame-threads=1:pools=none:keyint=600:scenecut=0:crf=28:repeat-headers=1:info=0:"
         + ("ctu=32:min-cu-size=16:qg-size=16:tu-intra-depth=4:tu-inter-depth=4:sao=0:tskip=0" if kind == "old" else "ctu=64:min-cu-size=8:qg-size=8:tu-intra-depth=3:tu-inter-depth=3:sao=1:tskip=1")]
    d = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate=60", "-frames:v", str(1 if kind == "intel" else n), "-pix_fmt", "yuv420p", *args, "-f", codec, "-"], capture_output=True, check=True).stdout
    return codec, d

def write(folder, kind, w, h):
    """The file that the driver looks for: before each picture, whether it's a key, how coarse it is, whether its edges are softened, and its size."""
    codec, d = make(kind, w, h); film = f"{folder}/{codec}-{w}x{h}-{kind}.{codec}"; open(film, "wb").write(d); hevc = codec == "hevc"
    pictures = [plain(p) for p in parts(d) if ((p[0] >> 1 & 63) < 32 if hevc else p[0] & 31 in (1, 5))]; heads = [e for p in traced(film, codec) for e in p]; out = []; base = [e for e in heads if e["kind"] == "Picture Parameter Set"][0]
    said = [e for e in heads if "slice_type" in e]; assert len(said) == len(pictures), (len(said), len(pictures))
    for i, (e, p) in enumerate(zip(said, pictures)):
        coarse = 26 + base["init_qp_minus26" if hevc else "pic_init_qp_minus26"] + e["slice_qp_delta"]; soft = e.get("slice_sao_luma_flag", 0) << 1 | e.get("slice_sao_chroma_flag", 0)
        assert e["first_slice_segment_in_pic_flag" if hevc else "first_mb_in_slice"] == int(hevc) and not e.get("cabac_init_idc") and not e.get("disable_deblocking_filter_idc")
        out.append((i == 0, coarse, soft, p[(e["end"] + 7) // 8:]))
    if kind == "intel": out += [(False, 30, 0, from_two(w, h, i)) for i in range(8)]
    open(f"{folder}/{codec}-{w}x{h}-{kind}.bin", "wb").write(b"".join(struct.pack("<4BI", *p[:3], 0, len(p[3])) + p[3] for p in out))
