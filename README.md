<img src="docs/banner.svg" width="100%" alt="Angiogram decodes and encodes video in Blood, with the video chip or without one. For Mac, Linux and Windows, with no FFmpeg.">

<div align="center">

[`DECODING`](docs/decoding.md) &nbsp; [`ENCODING`](docs/encoding.md) &nbsp; [`VIDEO CHIPS`](docs/chips.md) &nbsp; [`DEVELOPMENT`](docs/development.md) &nbsp; [`CHANGELOG`](CHANGELOG.md)

</div>

Angiogram is a package for [Blood](https://blood-lang.org). Give it the packets of a film, and it gives you pictures. Give it pictures, and it gives you H.264, HEVC or AV1.

- **It finds the video chip by itself**, from Apple, NVIDIA, AMD or Intel. Your program doesn't have to know which.
- **It mostly works without one.** H.264, HEVC, VP8, VP9, AV1, MPEG-4 and VC-1 all have a decoder here, written in Blood.
- **It carries on.** Where a chip can't do a film, or stops on the way, the decoder here goes on from the last keyframe. That's so for all but HEVC, whose decoder here you [use by itself](docs/decoding.md#the-decoders-by-themselves), and MPEG-2, which has none.
- **Programs start without a chip or its driver, too.** Those are only looked for while a program runs.

## WHAT IT DOES

<img src="docs/support.svg" width="100%" alt="What works where, on a Mac, on Linux with NVIDIA, on Linux with AMD or Intel, and on Windows. The table below says the same.">

<details>
<summary>The same as a table</summary>
<br>

| | Mac | Linux, NVIDIA | Linux, AMD or Intel | Windows |
|---|:---:|:---:|:---:|:---:|
| **Decode** H.264 | chip | chip | chip | chip |
| **Decode** HEVC (H.265) | chip | chip | chip | chip |
| **Decode** AV1 | chip, from the M3 on | chip | chip | chip |
| **Decode** VP9 | Blood | chip | chip | chip |
| **Decode** VP8 | Blood | chip | Blood | Blood |
| **Decode** MPEG-4 (Xvid, DivX), VC-1 | Blood | chip | Blood | Blood |
| **Decode** MPEG-2 | macOS | chip | – | – |
| **Deinterlace** | Blood | Blood | Blood | Blood |
| **Encode** H.264, HEVC | chip | chip | chip | chip, NVIDIA |
| **Encode** AV1 | – | chip | chip | chip, NVIDIA |

</details>

*Chip* means the video chip, if it and its driver can do it. *Blood* means that this package does it itself, on the processor. On Windows, only NVIDIA's chips encode here. Interlaced H.264 only goes to NVIDIA's chips on Linux, and else to the decoder here. [Video chips](docs/chips.md) has the details, and says what was tried with a real chip and what wasn't.

## ADD IT

You need Blood 0.0.22 and one of these:

| System | Needs | For the video chip |
|---|---|---|
| macOS 15 or later | Apple silicon | nothing more |
| Linux | x86-64 or arm64 | NVIDIA's driver 471 or newer (520 for encoding AV1), or a VA-API driver for AMD or Intel |
| Windows 10 or 11 | x86-64 | the driver of the graphics card's maker. To encode, NVIDIA's 471.41 or newer (522.25 for AV1) |

```sh
blood pkg add github:sithtoast/angiogram@v0.10.0 --allow-ffi \
  --allow-callback angiogram_got_picture --allow-callback angiogram_got_frame \
  --allow-callback angiogram_nvidia_header --allow-callback angiogram_nvidia_coded \
  --allow-callback angiogram_nvidia_shown
```

<details>
<summary>What those options are for, and how to write it in <code>package.blood</code> yourself</summary>
<br>

Blood refuses to add it without them. They allow its calls to macOS, to the drivers on Linux and to Windows, and the functions that those call back, two for macOS and three for NVIDIA. A little C comes with it, as Blood can't call what it only finds at run time: `lib/calls.c` passes calls on to the drivers on Linux and to NVIDIA's on Windows, and `lib/windows.c` to Direct3D 11 there.

```blood
deps: [Dep {
    name: "angiogram"
    source: .Git { url: "https://github.com/sithtoast/angiogram", tag: "v0.10.0" }
    allow_ffi: true
    allow_callbacks: ["angiogram_got_picture", "angiogram_got_frame", "angiogram_nvidia_header", "angiogram_nvidia_coded", "angiogram_nvidia_shown"]
}]
```

HEVC, VP9 and AV1 without a chip also need [leave to use all processor cores](docs/decoding.md#vp8-vp9-and-av1).

</details>

Then put `angiogram.Chip` in the `provide` of your `main`, and in the `needs` of what calls it. That's the way to the video chip, whoever made it.

## USE IT

### Decode

```blood
let d = angiogram.open_decoder(.H264)?
defer d.close()
for packet in packets {
    d.push(packet.data, packet.at, packet.decode_at)?
    while d.take()? is .Some(p) { show(p.pixels, p.width, p.height, p.at) }
}
d.finish()
while d.take()? is .Some(p) { show(p.pixels, p.width, p.height, p.at) }
```

For VP8, VP9 and AV1, take [`open_either`](docs/decoding.md#vp8-vp9-and-av1). [Decoding](docs/decoding.md) also has HDR and 10 bits, damaged films, deinterlacing, and the decoders without a chip.

### Encode

```blood
let e = angiogram.open_encoder(angiogram.Options { width: 1920, height: 1080, bitrate: 6000000 })?
defer e.close()
for picture in pictures {
    e.push(picture.pixels, picture.at)?
    while e.take()? is .Some(p) { send(p.data, p.at, p.key) }
}
e.finish()?
while e.take()? is .Some(p) { send(p.data, p.at, p.key) }
```

This always needs a chip. [Encoding](docs/encoding.md) has live video, keyframes, bitrates, and pictures that are on the graphics card already.

### Ask what's there

```blood
let c = angiogram.find_chip()?
if c.encodes.contains(.H264) { say("video is encoded by the ${c.name}") }
```

`find_chip` says which chip there is and what it can do, or why there's none. It takes a moment, so ask once. You don't have to: `open_decoder` and `open_encoder` look for themselves, and fail with the reason if there's nothing that can do it.

With several graphics cards, `find_chips` gives them all. Choose one by its `card`, in `Options` or in `open_decoder` and `open_either`. There can be more kinds of video later, so end a `match` over `Codec` with `_`.

## TRY IT

`decode` and `encode` turn a transport stream (`.ts`) into video without compression, and that into H.264 or HEVC:

```sh
blood build angiogram.examples.decode.main -o build/decode
blood build angiogram.examples.encode.main -o build/encode
build/decode < in.ts | build/encode out.h264 6000000
```

- `decode chip` says which chip there is and what it can do.
- `decode nochip` leaves the chip out of it where it can.
- `decode` also reads VP8, VP9 and AV1 from `.ivf` files.
- `hevc` or `av1` as a third argument has `encode` make that.

## WHAT IT CAN'T DO

- **Encode on Windows with AMD's or Intel's chips**, or encode HDR or 10 bits anywhere.
- **Sound, or files** such as MP4 and MPEG-TS. It's for the video stream only.
- **Resize pictures.**
- **Turn HDR into plain colour in `open_decoder`.** `open_either` and the decoders that work by themselves do that.
- **H.264 with all of its 10 bits.** It comes out with 8.
- **Some old kinds of [MPEG-4](docs/decoding.md#mpeg-4) and [VC-1](docs/decoding.md#vc-1)**, such as DivX 3 and WMV3.

## LICENCE

[MIT](LICENSE). The tables of numbers for VP8, VP9 and AV1 come from others under licences that allow this. [THIRD-PARTY.md](THIRD-PARTY.md) has their notices, which have to come with every copy, and so does [PATENTS-AV1.txt](PATENTS-AV1.txt), by which the members of the Alliance for Open Media license their patents on AV1. Patents may still cover H.264, HEVC and VC-1 in some countries.

The decoders for H.264, HEVC, VP8, VP9 and AV1 come from [Bloodamp](https://github.com/sithtoast/bloodamp), by the same author, who put these copies under MIT. [Development](docs/development.md#where-it-comes-from) says which standards all of it follows.
