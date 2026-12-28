#!/usr/bin/env python3
"""Makes up interlaced H.264 as no encoder here does: with the two halves of a picture as pictures of their own, next to
whole ones and woven ones. What's in them is random. Usage: h264_made_up.py SEED OUT.ts. It says what it made: for each
picture in the order they're shown, whether it holds two moments, and which rows come first."""
import random, sys
from mpeg4_made_up import stream

TOKENS = (["1", "01", "001", "00011"], ["11", "10", "011", "0101"], ["1111", "1110", "1101", "1100"], ["000011", "000000", "000101", "001010"])
ZEROS = {1: "1 011 010 0011 0010 00011 00010 000011 000010 0000011 0000010 00000011 00000010 000000011 000000010 000000001".split(),
         2: "111 110 101 100 011 0101 0100 0011 0010 00011 00010 000011 000010 000001 000000".split(),
         3: "0101 111 110 101 0100 0011 100 011 0010 00011 00010 000001 00001 000000".split()}
FEW_ZEROS = {1: "1 01 001 000".split(), 2: "1 01 00".split(), 3: "1 0".split()}
RUNS = [None, "1 0", "1 01 00", "11 10 01 00", "11 10 01 001 000", "11 10 011 010 001 000", "11 000 001 011 010 101 100",
        "111 110 101 100 011 010 001 0001 00001 000001 0000001 00000001 000000001 0000000001 00000000001"]

class Bits:
    def __init__(b): b.s = []
    def u(b, n, v): b.s.append(format(v, f"0{n}b") if n else "")
    def ue(b, v): x = format(v + 1, "b"); b.s.append("0" * (len(x) - 1) + x)
    def se(b, v): b.ue(2 * v - 1 if v > 0 else -2 * v)
    def raw(b, s): b.s.append(s)
    def align(b, x="0"):
        s = "".join(b.s); b.s = [s + x * (-len(s) % 8)]
    def nal(b, head):
        b.raw("1"); b.align(); s = b.s[0]; out, zeros = bytearray([head]), 0
        for x in int(s, 2).to_bytes(len(s) // 8, "big"):
            if zeros >= 2 and x <= 3: out.append(3); zeros = 0
            out.append(x); zeros = zeros + 1 if x == 0 else 0
        return b"\0\0\0\1" + bytes(out)

class Film:
    def __init__(f, seed, frames=14, across=6, down=6):
        f.r = r = random.Random(seed); f.w, f.h = across, down
        f.woven = r.random() < 0.5; f.tells = r.random() < 0.6; f.low = r.random() < 0.4
        f.weighted, f.both, f.arithmetic = r.random() < 0.4, r.choice([0, 2]), False
        # In the order of decoding: the kind, and where it's shown.
        plan, t = [("I", 0)], 1
        while t < frames:
            n = min(r.choice([0, 1, 2]), frames - 1 - t); plan += [(r.choice("PPPI"), t + n)] + [("B", t + k) for k in range(n)]; t += n + 1
        # Broadcasters may put each half in a packet of its own.
        f.units, f.shown, number, f.kept, split = [], {}, 0, 0, r.random() < 0.4
        f.packets = []
        for i, (kind, t) in enumerate(plan):
            halves = r.random() < 0.65; what = r.choice(["whole", "two"]) if f.tells else "two" if f.woven or halves or any(x for x, _ in f.shown.values()) else "whole"
            out = b""
            if i == 0: out += f.sps() + f.pps()
            if f.tells: out += f.time(what, halves and i % 2 == 0)
            if halves:
                for n, low in enumerate((f.low, not f.low)):
                    if n and split: f.packets.append((t, out, i)); early = len(out)
                    out += f.slice(kind if n == 0 or kind == "B" else r.choice("PPI"), t, number, i == 0 and n == 0, low, n, kind != "B")
            else: out += f.slice(kind, t, number, i == 0, None, 0, kind != "B")
            f.packets.append((t + 0.5, out[early:], i + 0.5) if halves and split else (t, out, i))
            f.units.append((out, t, i == 0)); f.shown[t] = (what == "two", not f.low)
            if kind != "B": number = (number + 1) % 16; f.kept = min(f.kept + 1, 4)

    def sps(f):
        b = Bits(); b.u(8, 77); b.u(8, 0); b.u(8, 31); b.ue(0); b.ue(0); b.ue(0); b.ue(4); b.ue(4); b.u(1, 0); b.ue(f.w - 1); b.ue(f.h // 2 - 1); b.u(1, 0); b.u(1, f.woven); b.u(1, 1); b.u(1, 0)
        # How it's to be shown: 25 pictures a second, and whether messages say what each one holds.
        b.u(1, 1); b.raw("0000"); b.u(1, 1); b.u(32, 1); b.u(32, 50); b.u(1, 1); b.raw("00"); b.u(1, f.tells); b.u(1, 1); b.u(1, 1); b.ue(0); b.ue(0); b.ue(10); b.ue(10); b.ue(2); b.ue(4)
        return b.nal(0x67)
    def pps(f):
        b = Bits(); b.ue(0); b.ue(0); b.u(1, 0); b.u(1, 1); b.ue(0); b.ue(0); b.ue(0); b.u(1, f.weighted); b.u(2, f.both); b.se(0); b.se(0); b.se(0); b.u(1, 1); b.u(1, 0); b.u(1, 0)
        return b.nal(0x68)
    def time(f, what, clocks):
        # Either the order says so, or a clock says it of what was there before.
        two = what == "two"; b = Bits()
        if clocks or f.r.random() < 0.5: b.u(4, 4 if f.low else 3); b.raw("".join("1" + ("01" if two else "00") + "0" + "00000" + "1" + "00" + "0" * 8 + "0" * 17 for _ in range(2)) + "")
        else: b.u(4, (4 if f.low else 3) if two else 0); b.raw("0" * (2 if two else 1))
        b.raw("1") if sum(map(len, b.s)) % 8 else None; b.align(); s = b.s[0]; m = Bits(); m.u(8, 1); m.u(8, len(s) // 8); m.raw(s)
        return m.nal(6)

    def slice(f, kind, t, number, key, low, second, keep):
        r, b = f.r, Bits(); half = low is not None; b.ue(0); b.ue({"P": 5, "B": 6, "I": 7}[kind]); b.ue(0); b.u(4, number); b.u(1, half)
        if half: b.u(1, low)
        if key: b.ue(0)
        first, last = 2 * t + (1 if f.low else 0), 2 * t + (0 if f.low else 1)
        b.u(8, (last if low else first) % 256 if half else first % 256)
        if not half: b.se(last - first)
        f.refs = [0, 0]
        if kind != "I":
            if kind == "B": b.u(1, r.random() < 0.5)
            # Never the oldest, as the pictures between others may need to know where these went.
            n = f.kept if kind == "B" else min(f.kept, 3 - (1 if half and second else 0)); n = n * 2 + (second if kind == "P" else 0) if half else n
            f.refs = [n, n if kind == "B" else 0]; b.u(1, 1); b.ue(n - 1)
            if kind == "B": b.ue(n - 1)
            b.u(1, 0)
            if kind == "B": b.u(1, 0)
            if kind == "P" and f.weighted:
                b.ue(5); b.ue(5)
                for _ in range(n):
                    if r.random() < 0.5: b.u(1, 1); b.se(r.randint(24, 40)); b.se(r.randint(-10, 10))
                    else: b.u(1, 0)
                    if r.random() < 0.5: b.u(1, 1); [(b.se(r.randint(24, 40)), b.se(r.randint(-10, 10))) for _ in range(2)]
                    else: b.u(1, 0)
        if keep: b.raw("00" if key else "0")
        b.se(r.randint(0, 8)); k = r.choice([0, 0, 0, 1]); b.ue(k)
        if k != 1: b.se(r.randint(-2, 2)); b.se(r.randint(-2, 2))
        f.b, f.kind, f.weave = b, kind, f.woven and not half; f.blocks(f.h // 2 if half else f.h)
        return b.nal((0x60 if keep else 0) | (5 if key else 1))

    def blocks(f, down):
        b, r = f.b, f.r; f.count = [{}, {}, {}]; run, told = 0, False; f.field = False
        for n in range(f.w * down):
            f.x, f.y = n % f.w, n // f.w
            if f.kind != "I" and r.random() < 0.2:
                run += 1
                for plane, size in ((0, 4), (1, 2), (2, 2)): f.count[plane].update({(f.x * size + i % size, f.y * size + i // size): 0 for i in range(size * size)})
                continue
            if f.kind != "I": b.ue(run)
            if f.weave and (n % 2 == 0 or run > 0): f.field = r.random() < 0.5; b.u(1, f.field)
            run = 0; f.block()
        if run: b.ue(run)

    def block(f):
        b, r = f.b, f.r; way = r.random(); extra = {"I": 0, "P": 5, "B": 23}[f.kind]
        if way < 0.12 or f.kind == "I" and (f.weave or way < 0.4):
            # Dots as they are, some smooth and some not.
            b.ue(extra + 25); b.align()
            for size in (16, 8, 8):
                a, dx, dy, noise = r.randint(40, 200), r.randint(-4, 4), r.randint(-4, 4), r.choice([0, 3, 30])
                for y in range(size):
                    for x in range(size): b.u(8, max(1, min(254, a + dx * x + dy * y + r.randint(-noise, noise))))
            for plane, size in ((0, 4), (1, 2), (2, 2)):
                for y in range(size):
                    for x in range(size): f.count[plane][f.x * size + x, f.y * size + y] = 16
            return
        if f.kind == "I" or way < 0.2 and not f.weave:
            if r.random() < 0.5:
                luma, colour = r.choice([0, 1]), r.choice([0, 1, 2]); b.ue(extra + 1 + 2 + 4 * colour + 12 * luma); b.ue(0); b.se(r.randint(-2, 2)); f.some(0, f.x * 4, f.y * 4, 16, False); f.rest(luma, colour, 15)
            else:
                cbp = r.choice([47, 15, 0]); b.ue(extra); b.raw("1" * 16); b.ue(0); b.ue({47: 0, 15: 2, 0: 3}[cbp])
                if cbp: b.se(r.randint(-2, 2))
                f.rest(cbp & 15, cbp >> 4, 16)
            return
        parts = f.moves()
        cbp = 0 if f.weave else r.choice([0, 0, 15, 47, 16]); b.ue({0: 0, 15: 11, 47: 12, 16: 1}[cbp])
        if cbp: b.se(r.randint(-2, 2))
        f.rest(cbp & 15, cbp >> 4, 16)

    def moves(f):
        b, r = f.b, f.r; most = [n * (2 if f.weave and f.field else 1) for n in f.refs]
        def ref(l):
            if most[l] == 2: b.u(1, r.randint(0, 1))
            elif most[l] > 2: b.ue(r.randrange(most[l]))
        def move(): b.se(r.choice([0, 0, r.randint(-9, 9), r.randint(-40, 40)])); b.se(r.choice([0, 0, r.randint(-9, 9), r.randint(-24, 24)]))
        if f.kind == "P":
            t = r.randint(0, 3); b.ue(t)
            if t < 3: n = 1 if t == 0 else 2; [ref(0) for _ in range(n)]; [move() for _ in range(n)]
            else: s = [r.randint(0, 3) for _ in range(4)]; [b.ue(x) for x in s]; [ref(0) for _ in range(4)]; [move() for x in s for _ in range((1, 2, 2, 4)[x])]
            return
        t = r.choice([0, 0, 1, 2, 3, *range(4, 22), 22, 22]); b.ue(t)
        if t == 0: return
        if t < 22:
            # Which lists each part uses.
            use = [[(0,)], [(1,)], [(0, 1)]][t - 1] if t < 4 else [((0,), (0,)), ((1,), (1,)), ((0,), (1,)), ((1,), (0,)), ((0,), (0, 1)), ((1,), (0, 1)), ((0, 1), (0,)), ((0, 1), (1,)), ((0, 1), (0, 1))][(t - 4) // 2]
            for l in (0, 1): [ref(l) for u in use if l in u]
            for l in (0, 1): [move() for u in use if l in u]
            return
        s = [r.randint(0, 12) for _ in range(4)]; [b.ue(x) for x in s]
        use = [(), (0,), (1,), (0, 1), (0,), (0,), (1,), (1,), (0, 1), (0, 1), (0,), (1,), (0, 1)]; parts = [0, 1, 1, 1, 2, 2, 2, 2, 2, 2, 4, 4, 4]
        for l in (0, 1): [ref(l) for x in s if l in use[x]]
        for l in (0, 1): [move() for x in s if l in use[x] for _ in range(parts[x])]

    def some(f, plane, x, y, most, note=True):
        """Up to three waves, each of one step, for a piece of 4 by 4."""
        c, b, r = f.count[plane], f.b, f.r; near = [c[k] for k in ((x - 1, y), (x, y - 1)) if k in c]; n = sum(near) if len(near) < 2 else (sum(near) + 1) // 2
        total = r.choice([0, 0, 1, 2, 3]); b.raw(TOKENS[0 if n < 2 else 1 if n < 4 else 2 if n < 8 else 3][total] if n < 8 else ["000011", "000001", "000110", "001011"][total])
        if note: c[x, y] = total
        f.waves(total, most, ZEROS)
    def waves(f, total, most, tables):
        b, r = f.b, f.r
        if not total: return
        b.raw("".join(r.choice("01") for _ in range(total)))
        left = r.randint(0, min(most - total, r.choice([2, 15]))); b.raw(tables[total][left])
        for _ in range(total - 1):
            if left == 0: break
            n = r.randint(0, left); b.raw(RUNS[min(left, 7)].split()[n]); left -= n
    def rest(f, luma, colour, most):
        b, r = f.b, f.r
        for i in range(16):
            x, y = f.x * 4 + (i & 1) + (i >> 1 & 2), f.y * 4 + (i >> 1 & 1) + (i >> 2 & 2)
            if luma: f.some(0, x, y, most)
            else: f.count[0][x, y] = 0
        if colour:
            for _ in range(2): n = r.randint(0, 3); b.raw(["01", "1", "001", "000101"][n]); f.waves(n, 4, FEW_ZEROS)
        for plane in (1, 2):
            for i in range(4):
                x, y = f.x * 2 + (i & 1), f.y * 2 + (i >> 1)
                if colour == 2: f.some(plane, x, y, 15)
                else: f.count[plane][x, y] = 0

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    f = Film(int(sys.argv[1]))
    with open(sys.argv[2], "wb") as o: o.write(stream(f.packets, 27))
    print(*("%d%d" % f.shown[t] for t in sorted(f.shown)))
