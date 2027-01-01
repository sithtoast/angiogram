#!/usr/bin/env python3
"""Encodes with the made-up NVIDIA driver on Windows, from WSL. Needs FFmpeg there.

Usage: check_windows.py DIR [PROGRAMS DRIVER]
DIR is what `build-windows` made. With PROGRAMS and DRIVER, those of `check.py` for the processor of this computer, all that's encoded
also has to be the same to the byte as on Linux. That needs Docker.
"""
import os, re, subprocess, sys, threading
from concurrent.futures import ThreadPoolExecutor

DIR = os.path.abspath(sys.argv[1]); LINUX = [os.path.abspath(p) for p in sys.argv[2:4]]
W = f"{DIR}/work"; NAME = f"angiogram-nvidia-windows-{os.getpid()}"; bad = []; lock, count = threading.Lock(), [0]
os.makedirs(W, exist_ok=True)

def check(ok, what, more=""):
    print(("ok   " if ok else "BAD  ") + what, "" if ok else more, flush=True)
    if not ok: bad.append(what)
def new(kind):
    with lock: count[0] += 1; return f"{kind}{count[0]}"
def told(path):
    """What the driver noted, without the numbers of processes, which card is used, and that apart."""
    lines = [re.sub(r"^(\w+) \d+:", r"\1:", l) for l in open(path).read().replace("\r", "").splitlines()]
    return [l for l in lines if " is used" not in l], [int(l.split()[2]) for l in lines if " is used" in l]
def windows(program, *args, given=b"", say="", cards="1", out=None):
    """What the program wrote, what it said, how it ended, what the driver noted, and which of its chips were used."""
    log = f"{W}/{new('log')}"; open(log, "w").close()
    env = {**os.environ, "NVFAKE": say, "NVFAKE_CARDS": cards, "NVFAKE_LOG": log, "WSLENV": "NVFAKE:NVFAKE_CARDS:NVFAKE_LOG/p"}
    r = subprocess.run([f"{DIR}/{program}.exe", *args], input=given, capture_output=True, timeout=120, cwd=W, env=env)
    data = open(f"{W}/{out}", "rb").read() if out and os.path.exists(f"{W}/{out}") else r.stdout
    return data, r.stderr.decode().replace("\r", "").strip(), r.returncode, *told(log)
def linux(*args, given, say, out):
    log = f"{W}/{new('log')}"; open(log, "w").close()
    r = subprocess.run(["docker", "exec", "-i", "-w", "/work", "-e", "LD_LIBRARY_PATH=/fake", "-e", "NVFAKE=" + say, "-e", "NVFAKE_LOG=/work/" + os.path.basename(log), NAME, "/programs/encode", *args], input=given, capture_output=True, timeout=120)
    return open(f"{W}/{out}", "rb").read() if os.path.exists(f"{W}/{out}") else b"", r.returncode, told(log)[0]
def misused(log): return [l for l in log if l.startswith("MISUSE")]

films = {}
def film(size, frames, rate="30"):
    """Test pictures without compression."""
    key = (size, frames, rate)
    if key not in films: films[key] = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size={size}:rate={rate}", "-frames:v", str(frames), "-pix_fmt", "yuv420p", "-f", "yuv4mpegpipe", "-"], check=True, capture_output=True).stdout
    return films[key]
def pictures(y4m, size):
    w, h = map(int, size.split("x")); n = w * h * 3 // 2; at = y4m.index(b"\n") + 1; all = []
    while at < len(y4m): assert y4m[at:at + 6] == b"FRAME\n"; all.append(y4m[at + 6:at + 6 + n]); at += 6 + n
    return all

def encoded(what, size, codec="h264", how="plain", frames=40, say="", rate="30", notes=(), about=()):
    name = f"{what} ({codec}, {size}{', ' + how if how != 'plain' else ''}{', ' + say if say else ''})"; given = film(size, frames, rate); out = new("out")
    data, said, code, log, _ = windows("encode", out, "4000000", codec, how, given=given, say=say, out=out)
    if code: check(False, name, f"{said} {misused(log)[:3]}"); return
    good = f"{frames} pictures" in said and " 0 missing" in said and all(any(n in l for l in log) for n in notes); more = ""
    if codec == "h264":
        # What the driver writes is real H.264, which loses nothing.
        back = subprocess.run(["ffmpeg", "-v", "error", "-f", "h264", "-i", f"{W}/{out}", "-fps_mode", "passthrough", "-f", "yuv4mpegpipe", "-"], capture_output=True)
        stream = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=color_space,sample_aspect_ratio", "-of", "csv=p=0", "-f", "h264", f"{W}/{out}"], capture_output=True, text=True).stdout.strip()
        same = back.returncode == 0 and pictures(back.stdout, size) == pictures(given, size); more = f"the same pictures: {same}, {stream} {back.stderr[:200]}"
        good = good and same and not back.stderr and all(a in stream for a in about)
    if LINUX:
        other, code, notes_there = linux(out + "l", "4000000", codec, how, given=given, say=say, out=out + "l")
        good = good and code == 0 and other == data and notes_there == log; more += f", as on Linux: {other == data}, {notes_there == log}"
    check(good and len(data) > 0 and not misused(log), name, f"{said} {more} {log[:4]}")

def refused(part, what, *args, **how):
    out = new("out"); _, said, code, log, _ = windows("encode", out, "4000000", *(args or ["h264"]), out=out, **{"given": film("320x240", 40), **how})
    check(code == 1 and part in said and not misused(log), f"{what}: {said}", f"{code} {misused(log)[:3]}")

def asked(what, cards, card, say, uses, *parts):
    """Which chip is taken for a card."""
    out = new("out"); _, said, code, log, used = windows("encode", out, "4000000", "h264", "plain", str(card), given=film("320x240", 40), say=say, cards=cards, out=out)
    check(used == uses and not misused(log) and (all(p in said for p in parts) and code == 1 if parts else code == 0), f"{what}{': ' + said if parts else ''}", f"{code} {said}, used {used}, {misused(log)[:3]}")

try:
    if LINUX: subprocess.run(["docker", "run", "-d", "--rm", "--network", "none", "--name", NAME, "-v", f"{LINUX[0]}:/programs:ro", "-v", f"{LINUX[1]}:/fake:ro", "-v", f"{W}:/work", "debian:trixie-slim", "sleep", "600"], check=True, capture_output=True)
    todo = []
    for size, frames, rate in (("320x240", 40, "30"), ("260x180", 40, "30"), ("1280x720", 12, "30"), ("320x240", 75, "30000/1001")):
        film(size, frames, rate)
        for codec in ("h264", "hevc", "av1"):
            for how in ("plain", "live", "reorder"):
                notes = [{"h264": "H.264", "hevc": "HEVC", "av1": "AV1"}[codec] + ", " + size, "2 between" if how == "reorder" and codec == "h264" else "0 between"]
                todo.append((encoded, ("encodes", size, codec, how, frames, "newchip", rate, notes, ["bt709" if size == "1280x720" else "smpte170m", "1:1"])))
    todo += [(encoded, ("in the same order if the chip can't", "320x240", "h264", "reorder", 40, "nob", "30", ["0 between"])), (encoded, ("slowly", "320x240", "h264", "plain", 40, "slow"))]
    with ThreadPoolExecutor(4) as pool:
        for r in [pool.submit(f, *a) for f, a in todo]: r.result()

    refused("doesn't start", "no chip", say="nochip"); refused("471", "an old driver", say="old"); refused("no encoder for H.264", "no encoder", say="noencoder")
    refused("as much at once", "no free encoder", say="nosession"); refused("no encoder for AV1", "AV1 with an older chip", "av1"); refused("1280 by 720", "too big", say="small", given=film("1280x720", 12))

    # The programs only need as many graphics cards as this computer has, and at least one.
    cards = 0
    while cards < 9 and "there's no graphics card" not in windows("encode", "none", "4000000", "h264", "plain", str(cards + 1), given=film("320x240", 40))[1]: cards += 1
    check(cards > 0, f"there are {cards} graphics cards to try it with")
    asked("a number that no card has", "1", 99, "", [], "no graphics card with the number 99")
    if cards > 1:
        asked("the first card if the driver has it second", "2,1", 0, "", [2]); asked("the one that's asked for", "2,1", 2, "", [1]); asked("the other one", "2,1", 1, "", [2])
        asked("the next one if the first can't", "1,2", 0, "firstbroken", [1, 2]); asked("but only the one that's asked for", "1,2", 1, "firstbroken", [1], "can't be used")
        asked("a card that isn't NVIDIA's", "2", 1, "", [], "isn't one of them")
    for say, want in [("", "encodes: H264 Hevc"), ("newchip", "encodes: H264 Hevc Av1"), ("noencoder", "encodes: (it has no encoder)")]:
        out, said, code, log, _ = windows("decode", "chip", say=say); text = out.decode().replace("\r", "").replace("Codec.", "")
        check(code == 0 and text.strip().endswith(want) and not misused(log), f"the chip says what it can do{say and ' with ' + repr(say)}", f"{code} {text} {said} {misused(log)[:3]}")
    # The program for people with a real card, whose report goes to where it's started.
    for say, found, both in (("newchip", "doesn't mind the version", 2), ("newchip strict", "only begins with the version that its list was last asked for with", 2), ("", "doesn't begin with either", 0)):
        _, said, code, log, _ = windows("nvenc", "pretend", "versions", say=say)
        check(code == 0 and found in said and said.count("ok   ") == both and "BAD" not in said and not misused(log), f"the program for real cards finds out about versions with {say!r}", f"{code} {said[-600:]} {misused(log)[:3]}")
    _, said, code, log, _ = windows("nvenc", "pretend", "av1", say="newchip strict")
    check(code == 0 and "By itself, Angiogram doesn't begin" in said and said.count("ok   ") == 9 and "BAD" not in said and not misused(log), "the program for real cards tries AV1 with a strict driver", f"{code} {said[-600:]} {misused(log)[:3]}")
    for codec, lines in (("h264", 11), ("hevc", 10), ("av1", 9)):
        _, said, code, log, _ = windows("nvenc", "pretend", codec, say="newchip")
        check(code == 0 and said.count("ok   ") == lines and "BAD" not in said and not misused(log), f"the program for real cards goes through with {codec}", f"{code} {[l for l in said.splitlines() if 'BAD' in l][:3]} {misused(log)[:3]}")
finally:
    if LINUX: subprocess.run(["docker", "rm", "-f", NAME], capture_output=True)
    subprocess.run(["rm", "-rf", W])
print("PASS" if not bad else f"FAILED: {bad}"); sys.exit(bool(bad))
