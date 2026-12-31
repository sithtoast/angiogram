# Video chips

[Back to the README](../README.md)

What each system needs, what to watch for, and what was tried with a real chip.

- [Which does what](#which-does-what)
- [Mac](#mac)
- [NVIDIA on Linux](#nvidia-on-linux)
- [AMD and Intel on Linux](#amd-and-intel-on-linux)
- [Windows](#windows)

## Which does what

| | On a Mac | On Linux with an NVIDIA chip | On Linux without one | On Windows |
|---|---|---|---|---|
| Decoding H.264 | The chip, or the decoder here | The chip, or the decoder here | [The chip](#amd-and-intel-on-linux), or the decoder here | [The chip](#windows), or the decoder here |
| Decoding interlaced H.264 | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding HEVC | The chip, or macOS's own decoder | The chip | [The chip](#amd-and-intel-on-linux), or else only [by itself](decoding.md#the-decoders-by-themselves) | [The chip](#windows), or else only [by itself](decoding.md#the-decoders-by-themselves) |
| Decoding MPEG-2 | macOS's own decoder | The chip | Not possible | Not possible |
| Decoding MPEG-4 (Xvid, DivX) | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding VC-1 (Blu-ray, HD DVD) | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding AV1 | [The chip](decoding.md#vp8-vp9-and-av1) from the M3 on, or the decoder here | The chip, or the decoder here | [The chip](#amd-and-intel-on-linux), or the decoder here | [The chip](#windows), or the decoder here |
| Decoding VP9 | [The decoder here](decoding.md#vp8-vp9-and-av1) | The chip, or the decoder here | [The chip](#amd-and-intel-on-linux), or the decoder here | [The chip](#windows), or the decoder here |
| Decoding VP8 | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Deinterlacing | Here | Here | Here | Here |
| Encoding H.264 and HEVC | The chip | The chip | With [a chip of AMD or Intel](#amd-and-intel-on-linux), if its driver offers it | Not possible |
| Encoding AV1 | Not possible | The chip | With [a chip of AMD or Intel](#amd-and-intel-on-linux) | Not possible |

Not every chip does all of this. NVIDIA has [a list](https://developer.nvidia.com/video-encode-and-decode-gpu-support-matrix-new), and `find_chip` asks the one that's there. What it can't do, the decoders here do.

## Mac

The chip is reached through macOS (VideoToolbox). It needs Apple silicon with macOS 15 or later.

A Mac's chip was tried with AV1 on an M5 Pro: with 8 and 10 bits, HDR, the full range of brightness, film grain and odd sizes. It gave the very same pictures as the decoder here, but for the last row of colour in HDR with an odd height, where a few numbers can be off by one. A Mac from before the M3 wasn't tried. There, the decoder here does it.

## NVIDIA on Linux

The chip is reached through NVIDIA's driver: NVDEC decodes and NVENC encodes. It needs x86-64 or arm64. For the chip, NVIDIA's driver has to be there, version 471 or newer. It's only looked for while a program runs, so programs start without it, too. Encoding AV1 needs version 520 or newer. The tests use a made-up driver: see [`test/nvidia`](../test/nvidia).

| With NVIDIA's chips | Tried with a real one |
|---|---|
| Decoding MPEG-2, H.264, HEVC, VC-1 and VP9, and encoding H.264 | Yes: a Quadro P2000 with driver 580 on x86-64 |
| Decoding MPEG-4 | A film plays with the same P2000. It's so little work that the chip's load, 0 to 1 %, doesn't quite prove that the chip does it |
| Decoding VP8 | Not yet, only with the made-up driver. By NVIDIA's list, a P2000 can't |
| Decoding AV1 (RTX 30 and newer), and encoding it (RTX 40 and newer) | Not yet, only with the made-up driver |

## AMD and Intel on Linux

VA-API leads to both. `open_encoder` takes the first card that can encode the kind of video you ask for when there's no NVIDIA chip, or the one in `card`.

It needs `libva.so.2`, `libva-drm.so.2` and the driver for the card, which desktops have. They're only looked for while a program runs.

### Encoding

- AV1, H.264 and HEVC can be encoded, as far as the driver offers them. `find_chips` says that for each card. Fedora leaves H.264 and HEVC out of its drivers. RPM Fusion has fuller ones: `mesa-va-drivers-freeworld` for AMD and `intel-media-driver` for Intel.
- AMD's cards of 2022 (the RX 7000 series) only make AV1 in steps of 64 by 16 dots. 1920 by 1080 becomes 1920 by 1082 there, and 1366 by 768 becomes 1408 by 768. The real size is also in the video, as what AV1 calls the render size, but many players don't look at it. H.264 and HEVC always come out in the size you asked for.
- With `live`, each packet comes right after its picture: `take` waits for it. Pictures are never put in another order.
- Pictures that are on the card already, such as a screen, can be encoded [without a copy](encoding.md#pictures-that-are-on-the-card-already).

### Decoding

They decode H.264, HEVC, AV1 and VP9, if the driver offers it. Each packet is decoded when it's pushed, and its picture is copied to the computer's memory.

- `open_either` is best for AV1 and VP9, with 8 or 10 bits: where the chip can't do a video, or stops doing it, the decoder here goes on from the last keyframe. Film grain is added by the chip.
- H.264 has 8 bits and whole pictures. The decoder here does interlaced ones, and all others if the chip can't. Nobody has to notice.
- HEVC is for Main and Main 10. `open_decoder` fails if the chip can't do it, or if the video has more colours or bits. `angiogram.h265` decodes it without one.
- With Fedora's own drivers, neither H.264 nor HEVC is there: see [Encoding](#encoding).
- A picture of 1920 by 1080 in H.264 or HEVC took both of the cards below 3 to 4 ms, with the copy, and one of 3840 by 2160 in HEVC with 10 bits 15 to 18 ms.

### What was tried

| With AMD's and Intel's chips, on Fedora 45 | Radeon RX 7900 XTX (Mesa 26.2.3 to 26.3.3) | Intel Arrow Lake (iHD 26.2.4 and 26.3.5) |
|---|---|---|
| Encoding AV1 from the computer's memory, and a keyframe when asked for | Yes | Yes |
| Another bitrate on the way | Yes. In the runs with Mesa 26.2.3 it made far less than asked for, about 360 kbit/s instead of 3000. Since 26.3.2 it makes about 3000 | Yes. It takes up to a second to get there |
| Encoding pictures that are on the card | Yes, also a real screen of 3840 by 1080 with 10 bits | Yes, with 8 bits. No screen was on it |
| Encoding H.264 and HEVC, with RPM Fusion's drivers | Yes, also a real screen with 10 bits: 3840 by 1080, and with HEVC also 7680 by 2160 | Yes, with 8 bits. No screen was on it |
| Decoding AV1 and VP9 | Yes: 25 films, with the very same pictures as the decoder here. Two have an odd height, and one has packets of only 15 bytes | Yes, the same |
| Decoding H.264 and HEVC, with RPM Fusion's drivers | Yes: 17 films, HEVC also with 10 bits, with the very same pictures as the decoders here | Yes, the same |

## Windows

It needs Windows on x86-64, with the driver that the graphics card's maker has for it. Only Windows 11 was tried. Direct3D 11 is only looked for while a program runs.

Direct3D 11 leads to the chips of all makers there. They decode H.264, HEVC, VP9 and AV1, if the driver offers it, but nothing is encoded yet. `find_chips` lists the cards, counted from 1. Each packet is decoded when it's pushed, and its picture is copied to the computer's memory.

### What to know

- As on Linux, `open_either` is best for AV1 and VP9, H.264 has 8 bits and whole pictures, and HEVC is for Main and Main 10 and fails without a chip.
- H.264 and HEVC below 64 by 32 aren't given to a chip: the Radeon made other pictures of some without saying so. Intel's has no HEVC below 64 by 64.
- After damaged H.264, the Radeon made wrong pictures even in the next film, or in another program. So on AMD's cards, twelve grey pictures that nobody sees go before each keyframe but the first. That takes about 9 ms at 1920 by 1080, and 76 at 3840 by 2160. It nearly always helps: with films damaged on purpose, something was still wrong later on in 2 of 640 tries, instead of 83 of 240 without it. Films without damage were always right.
- With several programs that decode at once, the Radeon can still make wrong pictures, and nothing says so. With AV1, two at once were right, but three weren't. Microsoft's own H.264 decoder has the same trouble there. Intel's chip was right with six at once. The tests decode several films at once, too, so a few of those for AV1 can fail with a Radeon. Each passes by itself.
- Neither driver says when a picture is damaged. In H.264 and HEVC it's shown as the chip made it, and what follows is right again from the next keyframe on, but for what's said above of the Radeon. `damaged` only counts what can be seen in the headers.

### How long a picture takes

With the copy:

| | RX 7900 XTX | Intel Arrow Lake |
|---|---|---|
| 1920 by 1080 in H.264 | 4.0 ms | 4.8 ms |
| 1920 by 1080 in HEVC, VP9 and AV1 | 2 to 3 ms | 3 ms |
| 3840 by 2160 in VP9 and AV1 | 9 to 11 ms | 8 to 9 ms |
| 3840 by 2160 in HEVC and AV1 with 10 bits | 11 to 15 ms | 14 to 17 ms |

### What was tried

| On Windows 11, through Direct3D 11 | Radeon RX 7900 XTX (driver 26.12.1) | Intel Arrow Lake (driver 32.0.101.8331) |
|---|---|---|
| Decoding H.264, HEVC, VP9 and AV1 | Yes: 58 made films and 930 samples. All that the chip did was the very same as with the decoders here, but for one sample with slice groups, which isn't read right here, and for damaged parts | Yes, the same |
| HEVC, VP9 and AV1 with 10 bits, jumps, sizes that change, and damage on the way | Yes | Yes |

A chip of NVIDIA should do it in the same way on Windows, but none was tried.
