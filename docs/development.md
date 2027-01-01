# Development

[Back to the README](../README.md)

- [Adding another chip](#adding-another-chip)
- [Testing](#testing)
- [The README's pictures](#the-readmes-pictures)
- [Where it comes from](#where-it-comes-from)

## Adding another chip

`src/decoder.blood` and `src/encoder.blood` don't know any chip. They keep pictures in order, wait for keyframes, and hand the work to a maker: `mac_decoder.blood`, `nvidia_decoder.blood`, `va_decoder.blood`, `va_encoder.blood`, `dx_decoder.blood`, or a decoder here. A new one, such as an encoder for Windows, needs a file of its own for each, its calls in the bundle `Chip`, and a line where the others are chosen and called. If it keeps pictures where they can be shown without copying, that's another kind of `Place`.

## Testing

After a change, run `tools/check`, with `LINUX_CC` set to a compiler that links for Linux if you have one. For Linux and NVIDIA, there's a made-up driver, which also reports what a real one might not forgive. It needs Docker, FFmpeg and a `CC` that links for Linux:

```sh
test/nvidia/build CC aarch64 build/driver       # or x86_64
test/nvidia/check.py arm64 build/linux build/driver   # with `decode` and `encode` for Linux in build/linux
```

For Windows, `test/nvidia/build-windows DIR` makes that driver from WSL, and `decode` and `encode` that take it, in a folder on a Windows drive. The top of it says what it needs. Only these two do: Angiogram itself takes NVIDIA's driver from nowhere but Windows' own folder. `NVFAKE_CARDS` says which graphics cards are to be NVIDIA's:

```sh
NVFAKE_CARDS=1 WSLENV=NVFAKE_CARDS ./encode.exe out.h264 < in.y4m
test/nvidia/check_windows.py DIR build/linux build/driver   # all of it, compared with Linux
```

`test/va` has the same for VA-API. It also wants `card` from there in `build/linux`, a program that tries real cards too:

```
test/va/build CC aarch64 build/va
BLOOD_CC=CC blood build angiogram.card.main --release --target aarch64-unknown-linux-gnu -o build/linux/card
test/va/check.py arm64 build/linux build/va
```

With `decoding` or `encoding` after that, it's only that half. What the driver is told to decode is compared with what FFmpeg reads in the same film.

For H.264 and HEVC, `sliced.py` has FFmpeg itself decode the same films with the made-up driver, and compares all that both tell it. That needs an image with an FFmpeg that knows VA-API. Jellyfin's has one:

```sh
FFMPEG_IMAGE=jellyfin/jellyfin:latest test/va/sliced.py build/linux build/va
```

On a PC, `sudo ./card` (or `sudo ./card hevc` for only one kind) says what its cards made of test pictures and of the screen, and how long it took. `test/va/films.py build/linux/card` puts films behind it, which it then also decodes with each card, and compares with the decoders here.

For Windows, `test/windows/build DIR` builds `films.exe` from WSL, which decodes films with a graphics card and with the decoders here, and compares every picture. The top of `build` says what it needs. `test/windows/films.py DIR` makes films for it with FFmpeg, on Linux:

```sh
films.exe                     # which cards there are, and what they decode
films.exe 1 film.ivf          # with card 1. `deep` before the files is for 10 bits
films.exe 1 again film.ivf    # jumps around
films.exe 1 broken film.ivf   # damages it, and sees whether it's right again afterwards
```

`test/windows/nvenc/build DIR` makes `nvenc-test.zip`, for people with an NVIDIA card. `run.cmd` in it encodes test pictures with the card, decodes them with the decoders here and with the card, and writes `report.txt`. Its first part finds out whether the driver minds which version its list of functions was last asked for with, by asking for it itself. `README.txt` tells them what it does. `check_windows.py` runs the same program with the made-up driver.

Try one program at a time with a Radeon. `blood test` starts many, and then some of its tests with the chip can fail there.

## The README's pictures

`docs/pictures.py` draws `banner.svg` and `support.svg`, and needs only Python. When something works that didn't before, change it in the script's `ROWS`, run it, and change the table in the README too.

## Where it comes from

- **H.264, HEVC, VP8, VP9 and AV1:** the decoders come from [Bloodamp](https://github.com/sithtoast/bloodamp). The first two follow Recommendations ITU-T H.264 and H.265, and their tables come from there. VP8 follows RFC 6386, and VP9 and AV1 their Bitstream & Decoding Process Specifications.
- **MPEG-4:** the decoder was written for this package. It follows ISO/IEC 14496-2, and its tables come from there.
- **VC-1:** this decoder was written for this package too, and follows SMPTE ST 421:2013.
- **Drivers:** the places and numbers for NVIDIA's driver follow its public definitions, and nothing of NVIDIA's is in here. The same goes for VA-API, and for Direct3D 11, whose numbers are those of Microsoft's headers.
