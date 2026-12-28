#!/usr/bin/env python3
"""Writes MPEG-4 video that no encoder here makes: pictures that move as a whole (GMC), and blocks of every kind at random.

  mpeg4_made_up.py SEED OUT.ts

It means nothing to look at, but two decoders have to make the same pictures of it.
"""
import random, struct, sys

PIECES = [(3, 4), (5, 5), (4, 5), (9, 4), (3, 5), (7, 4), (2, 6), (11, 4), (2, 5), (3, 6), (5, 4), (10, 4), (4, 4), (8, 4), (6, 4), (3, 2)]
STORED = [(1, 1), (1, 3), (2, 3), (3, 3), (1, 4), (1, 6), (2, 6), (3, 6)]
MOVED = {0: [(1, 1), (3, 4), (2, 4), (5, 6)], 1: [(3, 5), (4, 8), (3, 8), (3, 7)], 2: [(3, 3), (7, 7), (6, 7), (5, 9)], 3: [(4, 6), (4, 9), (3, 9), (2, 9)], 4: [(2, 3), (5, 7), (4, 7), (5, 8)]}
MOVES = [(1, 1), (1, 2), (1, 3), (1, 4), (3, 6), (5, 7), (4, 7), (3, 7), (11, 9), (10, 9), (9, 9)]
LEVELS = [(3, 3), (3, 2), (2, 2), (2, 3), (1, 3), (1, 4), (1, 5), (1, 6)]
COLOURS = [(3, 2), (2, 2), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7)]
PANS = [(0, 2), (2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (14, 4), (30, 5), (62, 6)]


class Bits:
    def __init__(self): self.s = []
    def put(self, value, n):
        if n: self.s.append(format(value, "0%db" % n))
    def code(self, c): self.put(*c)
    def done(self):
        s = "".join(self.s) + "0"
        s += "1" * (-len(s) % 8)
        return int(s, 2).to_bytes(len(s) // 8, "big")


class Film:
    def __init__(self, seed):
        r = self.r = random.Random(seed)
        self.across, self.down = r.randint(3, 9), r.randint(3, 7)
        # With other sizes, FFmpeg goes on a bit differently far outside the picture.
        self.w, self.h = self.across * 16, self.down * 16
        self.pans, self.points, self.fine = r.random() < 0.8, r.randint(1, 3), r.randint(0, 3)
        self.quarters, self.matrices, self.interlaced = r.random() < 0.4, r.random() < 0.3, r.random() < 0.3
        self.between = r.choice([0, 1, 2])
        self.kinds = []

    def header(self):
        b = Bits()
        for v, n in [(0, 1), (17, 8), (1, 1), (5, 4), (1, 3), (1, 4), (1, 1), (1, 2), (not self.between, 1), (0, 1), (0, 2), (1, 1), (25, 16), (1, 1), (0, 1), (1, 1), (self.w, 13), (1, 1), (self.h, 13), (1, 1),
                     (self.interlaced, 1), (1, 1), (2 if self.pans else 0, 2)]: b.put(v, n)
        if self.pans: b.put(self.points, 6); b.put(self.fine, 2); b.put(0, 1)
        b.put(0, 1); b.put(self.matrices, 1)
        if self.matrices: b.put(0, 2)
        for v in (self.quarters, 1, 1, 0, 0, 0, 0): b.put(v, 1)
        return b"\0\0\1\xb0\xf5\0\0\1\xb5\xa9\0\0\1\0\0\0\1\x20" + b.done()

    def waves(self, b, first):
        i = first
        while True:
            i += self.r.choice([0, 0, 1, 2, 5])
            last = i >= 63 or self.r.random() < 0.3
            i = min(i, 63)
            run = i - first
            # What comes of it has to stay in the range that there is.
            level = self.r.choice([-1, 1]) * self.r.randint(1, max(1, min(self.r.choice([2, 8, 40]), 150 // self.qp)))
            b.put(3, 7); b.put(3, 2); b.put(last, 1); b.put(run, 6); b.put(1, 1); b.put(level & 4095, 12); b.put(1, 1)
            if last: return
            i += 1; first = i

    def move(self, b, reach):
        for _ in range(2):
            c = min(self.r.randint(0, 10), self.r.randint(0, 10))
            b.code(MOVES[c])
            if c: b.put(self.r.randint(0, 1), 1); b.put(self.r.getrandbits(reach - 1) if reach > 1 else 0, reach - 1)

    def average(self, n, i, dx, dy):
        """What piece `i` of block `n` has, or the one so far from it, or 1024 if there's none."""
        if i < 4:
            x, y = n % self.across * 2 + i % 2 + dx, n // self.across * 2 + i // 2 + dy
            if x < 0 or y < 0: return 1024
            n, i = y // 2 * self.across + x // 2, y % 2 * 2 + x % 2
        else:
            x, y = n % self.across + dx, n // self.across + dy
            if x < 0 or y < 0: return 1024
            n = y * self.across + x
        return self.averages.get((n, i), 1024)

    def stored(self, b, n, pieces):
        q = self.qp
        for i in range(6):
            if i < 4: by = 8 if q < 5 else 2 * q if q < 9 else q + 8 if q < 25 else 2 * q - 16
            else: by = 8 if q < 5 else (q + 13) // 2 if q < 25 else q - 6
            left, corner, up = self.average(n, i, -1, 0), self.average(n, i, -1, -1), self.average(n, i, 0, -1)
            guess = ((up if abs(left - corner) < abs(corner - up) else left) + by // 2) // by
            # Nothing below 0 or above 2047, as in what encoders make.
            size = self.r.randint(0, 7)
            off = max(-guess, min(2047 // by - guess, self.r.randint(-(1 << size) + 1, (1 << size) - 1)))
            size = abs(off).bit_length()
            self.averages[(n, i)] = (guess + off) * by
            b.code((LEVELS if i < 4 else COLOURS)[size])
            b.put(off if off > 0 else off + (1 << size) - 1, size)
            if pieces >> (5 - i) & 1: self.waves(b, 1)

    def other_qp(self, b):
        k = self.r.randint(0, 3); b.put(k, 2)
        self.qp = max(1, min(31, self.qp + [-1, -2, 1, 2][k]))

    def picture(self, kind, tick, second):
        """`kind` as in the header: 0 whole, 1 from the one before, 2 from both sides, 3 with a pan."""
        r, b = self.r, Bits()
        b.put(kind, 2)
        for _ in range(second): b.put(1, 1)
        for v, n in [(0, 1), (1, 1), (tick, 5), (1, 1), (1, 1)]: b.put(v, n)
        if kind in (1, 3): b.put(r.randint(0, 1), 1)
        b.put(0, 3)
        if self.interlaced: b.put(r.randint(0, 1), 1); b.put(r.randint(0, 1), 1)
        if kind == 3:
            for _ in range(self.points * 2):
                n = r.randint(0, r.choice([2, 5, 8])); b.code(PANS[n]); b.put(r.getrandbits(n) if n else 0, n); b.put(1, 1)
        reach = [r.randint(1, 3), r.randint(1, 3)]
        self.qp, self.averages = r.randint(1, 31), {}
        b.put(self.qp, 5)
        if kind != 0: b.put(reach[0], 3)
        if kind == 2: b.put(reach[1], 3)
        kinds = []
        for n in range(self.across * self.down):
            if kind == 2: self.between_block(b, n, reach); continue
            if kind != 0:
                if r.random() < 0.25: b.put(1, 1); kinds.append("same" if kind == 1 else "pan"); continue
                b.put(0, 1)
            colours, pieces = r.choice([0, r.randint(0, 3)]), r.choice([0, r.randint(0, 15)])
            how = r.choice([1, 3]) if kind == 0 or r.random() < 0.2 else r.choice([0, 2, 4])
            b.code(STORED[(how == 3) * 4 + colours] if kind == 0 else MOVED[how][colours])
            stored = how in (1, 3)
            pan = kind == 3 and how in (0, 2) and r.random() < 0.6
            if kind == 3 and how in (0, 2): b.put(pan, 1)
            if stored: b.put(r.randint(0, 1), 1)
            b.code(PIECES[pieces if stored else 15 - pieces])
            if how in (2, 3): self.other_qp(b)
            all_pieces = pieces << 2 | colours
            if self.interlaced and (stored or all_pieces): b.put(r.randint(0, 1), 1)
            kinds.append("other")
            if stored: self.stored(b, n, all_pieces); continue
            if not pan:
                halves = False
                if self.interlaced and how in (0, 2):
                    # FFmpeg makes pictures between two others wrongly from these.
                    halves = not self.between and r.random() < 0.4
                    b.put(halves, 1)
                    if halves: b.put(r.randint(0, 3), 2)
                for _ in range(4 if how == 4 else 2 if halves else 1): self.move(b, reach[0])
            for i in range(6):
                if all_pieces >> (5 - i) & 1: self.waves(b, 0)
        if kind != 2: self.kinds = kinds
        return b"\0\0\1\xb6" + b.done()

    def between_block(self, b, n, reach):
        r = self.r
        if self.kinds[n] == "same": return
        if r.random() < 0.2: b.put(1, 1); return
        pieces = r.choice([0, r.randint(1, 63)])
        way = r.randint(0, 3)
        b.put(0, 1); b.put(pieces == 0, 1); b.put(1, way + 1)
        if pieces: b.put(pieces, 6)
        if way and pieces:
            k = r.randint(0, 2); b.code([(0, 1), (2, 2), (3, 2)][k])
            self.qp = max(1, min(31, self.qp + [0, -2, 2][k]))
        if self.interlaced and pieces: b.put(r.randint(0, 1), 1)
        if way == 0:
            for _ in range(2):
                c = r.randint(0, 6); b.code(MOVES[c])
                if c: b.put(r.randint(0, 1), 1)
        else:
            halves = self.interlaced and r.random() < 0.4
            if self.interlaced: b.put(halves, 1)
            uses = [way != 2, way != 3]
            if halves:
                for u in uses:
                    if u: b.put(r.randint(0, 3), 2)
            for side in range(2):
                if uses[side]:
                    for _ in range(2 if halves else 1): self.move(b, reach[side])
        for i in range(6):
            if pieces >> (5 - i) & 1: self.waves(b, 0)

    def make(self, count):
        """Pictures in the order they're decoded: when each is shown, and its data."""
        out, second, shown = [], 0, 0
        while len(out) < count:
            first = shown == 0 or self.r.random() < 0.1
            at = shown if shown == 0 else shown + self.between
            kind = 0 if first else (3 if self.pans and self.r.random() < 0.8 else 1)
            data = (self.header() if first else b"") + self.picture(kind, at % 25, at // 25 - second)
            before, second = second, at // 25
            out.append((at, data))
            for t in range(shown, at): out.append((t, self.picture(2, t % 25, t // 25 - before)))
            shown = at + 1
        return out


def crc(d):
    c = 0xffffffff
    for x in d:
        c ^= x << 24
        for _ in range(8): c = (c << 1 ^ (0x04c11db7 if c >> 31 else 0)) & 0xffffffff
    return struct.pack(">I", c)


def stream(pictures, kind=16):
    """A transport stream of them."""
    count, out = {}, []
    def packets(pid, d, table=False):
        first = True
        if table: d = b"\0" + d
        while d or first:
            n = count[pid] = (count.get(pid, -1) + 1) % 16
            part, d = d[:184], d[184:]
            gap = 184 - len(part)
            if table: part += b"\xff" * gap; gap = 0
            head = struct.pack(">BHB", 0x47, first << 14 | pid, (0x30 if gap else 0x10) | n)
            if gap: head += bytes([gap - 1]) + (b"\0" + b"\xff" * (gap - 2) if gap > 1 else b"")
            out.append(head + part); first = False
    def section(d): return d + crc(d)
    packets(0, section(bytes([0, 0xb0, 13, 0, 1, 0xc1, 0, 0, 0, 1, 0xf0, 0])), True)
    packets(4096, section(bytes([2, 0xb0, 18, 0, 1, 0xc1, 0, 0, 0xe1, 0, 0xf0, 0, kind, 0xe1, 0, 0xf0, 0])), True)
    def stamp(mark, t): return bytes([mark << 4 | t >> 29 & 14 | 1, t >> 22 & 255, t >> 14 & 254 | 1, t >> 7 & 255, t << 1 & 254 | 1])
    for i, (at, d, *when) in enumerate(pictures):
        packets(256, b"\0\0\1\xe0\0\0\x80\xc0\x0a" + stamp(3, 90000 + int(at * 3600)) + stamp(1, 90000 + int(((when or [i])[0] - 3) * 3600)) + d)
    return b"".join(out)


if __name__ == "__main__":
    f = Film(int(sys.argv[1]))
    open(sys.argv[2], "wb").write(stream(f.make(24)))
    print(f"{f.w}x{f.h} pans {f.pans and f.points} fine {f.fine} quarters {f.quarters} matrices {f.matrices} interlaced {f.interlaced} between {f.between}")
