# Changes

What's new in each version of Angiogram, newest first. **Breaking** marks what programs that use it have to change.

## Unreleased

- New: a Mac's chip decodes VP9, with 8 and 10 bits. `open_either` uses it by itself, `open_decoder` knows it too, and `find_chips` lists it in `decodes`. The processor has about a third as much to do as before.
  - What the chip can't do is still decoded here, such as 12 bits, 4:4:4, and films that change their size without a keyframe.
  - `open_either(.Vp9, raw: true)` has `take_raw` on a Mac, as AV1 does. Give it the `curve` from the file, as VP9 doesn't say itself that it's HDR.
  - Tried on an M5 Pro, with a real film and made ones. [Video chips](docs/chips.md#mac) says which.

## 0.10.0 (2026-12-31)

- New: on Windows, NVIDIA's chips encode H.264 and HEVC, and from the RTX 40 on also AV1. `open_encoder` uses them by itself, `find_chips` lists them in `encodes`, and `card` chooses one. It needs NVIDIA's driver 471.41 or newer, and 522.25 for AV1.
  - AMD's and Intel's chips don't encode here on Windows yet. `open_encoder` says so.
  - AV1 is made with a constant bitrate, on Linux too. With one that goes up where pictures need it, as H.264 and HEVC have, NVIDIA's driver made far more than asked for.
  - Tried with a GeForce RTX 5090 and an RTX 5070 on Windows 11, and an RTX 3090 Ti on Windows 10. [Video chips](docs/chips.md#encoding-on-windows) says what each of them did, and how fast.
- Fixed: AV1 couldn't be encoded with NVIDIA's real driver, and `find_chips` left it out. That was found and tried on Windows. It was most likely the same on Linux since 0.6.0, but nobody has tried it with a real card there.
- Fixed: on Windows, decoding AV1 with a GeForce RTX 5090 ended the program.
- Fixed: on Windows, AV1 that's stored narrower than it's shown ("superres") came out wrong with NVIDIA's chips.

## 0.9.0 (2026-12-30)

- New: on Windows, graphics cards decode H.264, HEVC, VP9 and AV1 through Direct3D 11, the last three with 8 and 10 bits. `open_decoder` and `open_either` use them by themselves, and `find_chips` lists the cards.
  - Interlaced H.264, and all that a chip can't do, is still decoded here. Programs also start without a graphics card or its driver.
  - Tried with a Radeon RX 7900 XTX and Intel's Arrow Lake: 58 made films and 930 samples. NVIDIA's weren't tried. [Video chips](docs/chips.md#windows) says what to watch for, such as a Radeon that decodes three films in AV1 at once.
- New: `reuse` hands back a picture, so that a later one gets its memory.
- Faster: `open_either` keeps its memory when it brings pictures down to 8 bits. With both chips on Windows, AV1 in 4K with 10 bits takes about half as long as without that. On Linux, it takes 4 to 11 % less, but 11 to 17 % more in a program that keeps every picture.
- Fixed: very short VP9 packets, such as those of 15 bytes in a small film where nothing moves, were lost with AMD's and Intel's chips on Linux. With both real chips, a grey film of 64 by 64 now gives all of its 30 pictures instead of 1.

## 0.8.0 (2026-12-30)

- New: AMD's and Intel's chips on Linux also decode H.264 and HEVC, the latter with 8 and 10 bits. `open_decoder` uses them by itself, and `find_chips` lists them in `decodes`. Fedora's own drivers don't have these two. RPM Fusion's do.
  - Interlaced H.264, and all that a chip can't do, is still decoded here.
  - Tried with a Radeon RX 7900 XTX and Intel's Arrow Lake: 17 films, with the very same pictures as the decoders here.

## 0.7.0 (2026-12-29)

- New: AMD's and Intel's chips on Linux, through VA-API.
  - They encode AV1, H.264 and HEVC, as far as the driver offers them. Fedora's own drivers only have AV1. RPM Fusion has fuller ones.
  - They decode AV1 and VP9 for `open_either` and `open_decoder`.
  - Tried with a Radeon RX 7900 XTX and Intel's Arrow Lake. [Video chips](docs/chips.md#what-was-tried) says what each of them did.
- New: a Mac's chip decodes AV1, from the M3 on. `open_either(.Av1)` uses it by itself. On older Macs the decoder here goes on doing it.
- New: `open_either(.Av1, raw: true)` and `take_raw` give a Mac's pictures without copying them.
- New: pictures that are on the graphics card already, such as a screen, can be encoded without a copy in the computer's memory: `add_shared`, `push_shared` and `drop_shared`. That's for AMD's and Intel's chips.
- New: `set_bitrate` changes the bitrate while an encoder runs, without a keyframe. NVIDIA's chips can't do that here yet.
- New: `find_chips` gives all graphics cards. `card` in `Options`, `open_decoder` and `open_either` chooses one.
- New: a `Packet` says how large decoders make its picture (`width` and `height`). AMD's cards of 2022 make AV1 a little larger than asked for: 1920 by 1080 becomes 1920 by 1082. Whoever shows it has to cut off what's too much on the right and at the bottom.
- New: `angiogram.av1.header` reads the header of an AV1 stream, and `as_sample` makes of a packet what MP4 and macOS want.

## 0.6.0 (2026-12-29)

- New: `open_either` decodes VP8, VP9 and AV1 with the video chip where it can, and else with the decoders here. If the chip stops on the way, they go on. It needs `std.tasks.PoolTasks` in `provide`, and `caps: [.Scheduler]` in the `Dep`.
- New: NVIDIA's chips also decode MPEG-4, VC-1, VP8, VP9 and AV1, if they can. `find_chip` says which. With `deep: true`, VP9 and AV1 come with 10 bits, as HEVC does.
- New: NVIDIA's chips from the RTX 40 on encode AV1. This was only tried with a made-up driver.
- **Breaking:** `Codec` also has `Vp8`, `Vp9` and `Av1`. A `match` over it without `_` has to have them too.

## 0.5.1 (2026-12-29)

- Fixed: projects that fetch Angiogram as a package can be built for Linux. In 0.5.0, Blood refused its assembler and headers, so the calls to NVIDIA's driver are passed on in plain C now.

## 0.5.0 (2026-12-29)

There's no tag for 0.4.0. What it had is in here.

- New: NVIDIA's chips on Linux. They decode MPEG-2, H.264 and HEVC, and encode H.264 and HEVC.
- New: decoders for AV1, HEVC, VP9 and VP8 in Blood, for every system: `angiogram.av1`, `h265`, `vp9` and `vp8`. All but VP8 use several processor cores, which takes `std.tasks.PoolTasks` in `provide` and `caps: [.Scheduler]` in the `Dep`.
- New: `find_chip` says which video chip there is, what it can do, and why it can't encode if so.
- **Breaking:** put `angiogram.Chip` in `provide` and `needs` instead of `angiogram.Mac`. It stands for all chips.
- **Breaking:** `RawPicture` has `place` instead of `buffer`. What was `p.buffer` is now in `.PixelBuffer(buffer)`.
- **Breaking:** `Decoder.finish` needs `angiogram.Chip`. Before, it needed nothing.
- **Breaking:** Blood asks for three more callbacks to be allowed: `angiogram_nvidia_header`, `angiogram_nvidia_coded` and `angiogram_nvidia_shown`. They're needed on a Mac as well.

## 0.3.1 (2026-12-28)

The first version with a tag. Compared with 0.1.0, the first one on GitHub:

- New: MPEG-4 (Xvid and DivX) and VC-1 (Blu-ray and HD DVD), with decoders in Blood for every system.
- New: HEVC with all of its 10 bits, with `deep: true`. `light` says whether it's HDR, and which kind.
- New: `take_raw` hands over a picture where macOS has it, without copying it.
- New: each picture of H.264 says for itself whether it holds two moments (`interlaced`). Before, that went by the whole film.
- **Breaking:** `Codec` also has `Mpeg4` and `Vc1`. A `match` over it without `_` has to have them too.
