# Angiogram

Video in [Blood](https://blood-lang.org) alone: it decodes, deinterlaces and encodes. There is no FFmpeg in it, and the only C passes calls on to the video chip's driver on Linux and to Direct3D 11 on Windows, as Blood can't call what it only finds at run time. What it doesn't do itself goes straight to the video chip: through macOS (VideoToolbox), or on Linux through NVIDIA's driver (NVDEC and NVENC), or through VA-API for AMD's and Intel's chips, or on Windows through Direct3D 11. Programs don't have to know which.

| | On a Mac | On Linux with an NVIDIA chip | On Linux without one | On Windows |
|---|---|---|---|---|
| Decoding H.264 | The chip, or the decoder here | The chip, or the decoder here | [The chip](#amds-and-intels-chips), or the decoder here | [The chip](#on-windows), or the decoder here |
| Decoding interlaced H.264 | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding HEVC | The chip, or macOS's own decoder | The chip | [The chip](#amds-and-intels-chips), or else only [by itself](#the-decoders-by-themselves) | [The chip](#on-windows), or else only [by itself](#the-decoders-by-themselves) |
| Decoding MPEG-2 | macOS's own decoder | The chip | Not possible | Not possible |
| Decoding MPEG-4 (Xvid, DivX) | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding VC-1 (Blu-ray, HD DVD) | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Decoding AV1 | [The chip](#vp8-vp9-and-av1) from the M3 on, or the decoder here | The chip, or the decoder here | [The chip](#amds-and-intels-chips), or the decoder here | [The chip](#on-windows), or the decoder here |
| Decoding VP9 | [The decoder here](#vp8-vp9-and-av1) | The chip, or the decoder here | [The chip](#amds-and-intels-chips), or the decoder here | [The chip](#on-windows), or the decoder here |
| Decoding VP8 | The decoder here | The chip, or the decoder here | The decoder here | The decoder here |
| Deinterlacing | Here | Here | Here | Here |
| Encoding H.264 and HEVC | The chip | The chip | With [a chip of AMD or Intel](#amds-and-intels-chips), if its driver offers it | Not possible |
| Encoding AV1 | Not possible | The chip | With [a chip of AMD or Intel](#amds-and-intels-chips) | Not possible |

It needs Blood 0.0.22, and one of these:

- Apple silicon with macOS 15 or later.
- Linux on x86-64 or arm64. For the chip, NVIDIA's driver has to be there, version 471 or newer. It's only looked for while a program runs, so programs start without it, too. Encoding AV1 needs version 520 or newer. The tests use a made-up driver: see [`test/nvidia`](test/nvidia).
- For a chip of AMD or Intel on Linux: `libva.so.2`, `libva-drm.so.2` and the driver for the card, which desktops have. They're also only looked for while a program runs.
- Windows on x86-64, with the driver that the graphics card's maker has for it. Only Windows 11 was tried. Direct3D 11 is also only looked for while a program runs.

Not every chip does all of this. NVIDIA has [a list](https://developer.nvidia.com/video-encode-and-decode-gpu-support-matrix-new), and `find_chip` asks the one that's there. What it can't do, the decoders here do.

| With NVIDIA's chips | Tried with a real one |
|---|---|
| Decoding MPEG-2, H.264, HEVC, VC-1 and VP9, and encoding H.264 | Yes: a Quadro P2000 with driver 580 on x86-64 |
| Decoding MPEG-4 | A film plays with the same P2000. It's so little work that the chip's load, 0 to 1 %, doesn't quite prove that the chip does it |
| Decoding VP8 | Not yet, only with the made-up driver. By NVIDIA's list, a P2000 can't |
| Decoding AV1 (RTX 30 and newer), and encoding it (RTX 40 and newer) | Not yet, only with the made-up driver |

| With AMD's and Intel's chips, on Fedora 45 | Radeon RX 7900 XTX (Mesa 26.2.3 to 26.3.3) | Intel Arrow Lake (iHD 26.2.4 and 26.3.5) |
|---|---|---|
| Encoding AV1 from the computer's memory, and a keyframe when asked for | Yes | Yes |
| Another bitrate on the way | Yes. In the runs with Mesa 26.2.3 it made far less than asked for, about 360 kbit/s instead of 3000. Since 26.3.2 it makes about 3000 | Yes. It takes up to a second to get there |
| Encoding pictures that are on the card | Yes, also a real screen of 3840 by 1080 with 10 bits | Yes, with 8 bits. No screen was on it |
| Encoding H.264 and HEVC, with RPM Fusion's drivers | Yes, also a real screen with 10 bits: 3840 by 1080, and with HEVC also 7680 by 2160 | Yes, with 8 bits. No screen was on it |
| Decoding AV1 and VP9 | Yes: 25 films, with the very same pictures as the decoder here. Two have an odd height, and one has packets of only 15 bytes | Yes, the same |
| Decoding H.264 and HEVC, with RPM Fusion's drivers | Yes: 17 films, HEVC also with 10 bits, with the very same pictures as the decoders here | Yes, the same |

A Mac's chip was tried with AV1 on an M5 Pro: with 8 and 10 bits, HDR, the full range of brightness, film grain and odd sizes. It gave the very same pictures as the decoder here, but for the last row of colour in HDR with an odd height, where a few numbers can be off by one. A Mac from before the M3 wasn't tried. There, the decoder here does it.

| On Windows 11, through Direct3D 11 | Radeon RX 7900 XTX (driver 26.12.1) | Intel Arrow Lake (driver 32.0.101.8331) |
|---|---|---|
| Decoding H.264, HEVC, VP9 and AV1 | Yes: 58 made films and 930 samples. All that the chip did was the very same as with the decoders here, but for one sample with slice groups, which isn't read right here, and for damaged parts | Yes, the same |
| HEVC, VP9 and AV1 with 10 bits, jumps, sizes that change, and damage on the way | Yes | Yes |

A chip of NVIDIA should do it in the same way on Windows, but none was tried.

## Try it

`decode` and `encode` turn a transport stream (`.ts`) into video without compression, and that into H.264 or HEVC:

```sh
blood build angiogram.examples.decode.main -o build/decode
blood build angiogram.examples.encode.main -o build/encode
build/decode < in.ts | build/encode out.h264 6000000
```

`decode nochip` leaves the video chip out of it where it can, and `hevc` or `av1` as a third argument has `encode` make that. `decode` also reads VP8, VP9 and AV1 from `.ivf` files. `decode chip` says which chip there is and what it can do.

## Use it

To add it to a package of yours:

```sh
blood pkg add github:sithtoast/angiogram@v0.9.0 --allow-ffi --allow-callback angiogram_got_picture --allow-callback angiogram_got_frame \
  --allow-callback angiogram_nvidia_header --allow-callback angiogram_nvidia_coded --allow-callback angiogram_nvidia_shown
```

Blood refuses to add it without those: they allow its calls to macOS, to the drivers on Linux and to Windows, and the functions that those call back, two for macOS and three for NVIDIA. `lib/calls.c` is built too for Linux, and `lib/windows.c` for Windows. You can also write it in your `package.blood` yourself:

```blood
deps: [Dep {
    name: "angiogram"
    source: .Git { url: "https://github.com/sithtoast/angiogram", tag: "v0.9.0" }
    allow_ffi: true
    allow_callbacks: ["angiogram_got_picture", "angiogram_got_frame", "angiogram_nvidia_header", "angiogram_nvidia_coded", "angiogram_nvidia_shown"]
}]
```

Then put `angiogram.Chip` in the `provide` of your `main`, and in the `needs` of what calls it. That's the way to the video chip, whoever made it. Other chips can be added to it later, and programs stay as they are.

`find_chip` says which chip there is and what it can do, or why there's none:

```blood
let c = angiogram.find_chip()?
if c.encodes.contains(.H264) { say("video is encoded by the ${c.name}") }
```

It takes a moment, so ask once. A PC can have several graphics cards: `find_chips` gives them all, and with the `card` of one in `Options`, that one encodes. `open_decoder` and `open_either` take a `card` too. There can be more kinds of video later, so end a `match` over `Codec` with `_`. `open_decoder` and `open_encoder` look for themselves, and fail with the reason if there's nothing that can do it.

### Decoding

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

- Push one whole picture at a time, as it is in a `.ts` or `.h264` file, in the order they're decoded.
- Times are in ticks of 1/90000 second, as in broadcast video. `take` goes by them to give the pictures in the order they're shown, as early as that's certain.
- Pictures come as `Nv12`: 4:2:0 with 8 bits, without gaps between the rows.
- Joining midway is fine: it begins at the next keyframe, and `skipped` says how many went by.
- Damaged data doesn't end anything, and `damaged` counts it. A Mac's chip leaves out all pictures from there to the next keyframe. `open_decoder(.H264, chip: false)` leaves the chip out of it, which hides most damage instead. NVIDIA's hides it by itself.
- The size can change on the way. Look at each picture's `width` and `height`.
- `dot_w` and `dot_h` say how wide and high a dot is. Older channels often have dots that aren't square.
- HEVC can come with all its 10 bits: `open_decoder(.Hevc, deep: true)`. Pictures are then `P010`: like `Nv12`, but each number has two bytes, with the 10 bits at the upper end. Without `deep`, 10 bits become 8.
- `light` says whether HEVC, or AV1 with a chip of Apple, AMD or Intel or on Windows, is HDR (`Pq` or `Hlg`). The numbers stay as they are in the video: bringing HDR down to a common screen is up to you.
- `take_raw` gives a picture where its maker has it, without copying it. `place` says what that is: so far only a `CVPixelBuffer` on a Mac, for showing it with Metal or Core Image. There can be other kinds later, so end a `match` over it with `_`. Close it soon. Pictures from NVIDIA's chip and from the decoders here only come as copies, so it fails for them, and `take` still gives them.
- `reuse` hands back a picture that you're done with, so that a later one gets its memory. Nobody has to, but new memory for each picture takes much of the time in 4K. So far that's for Windows, and for what `open_either` makes here. On Linux, AV1 in 4K with 10 bits took about 10 % less time with it than in 0.8.0. A program that keeps every picture took 11 to 17 % more. Why isn't known yet.
- If the chip can't do some H.264, MPEG-4 or VC-1, or stops doing it on the way, the decoder here goes on from the last keyframe. No picture is missing or comes twice, and `uses_chip` says who does it.
- When the times jump back, as when a source begins again, it goes on at the next keyframe. `restart` does that too, but drops what wasn't taken.

### Deinterlacing

An interlaced picture holds two moments. `angiogram.deinterlace.picture` makes one whole picture of each, with the help of the pictures before and after. `interlaced` and `top_first` of a decoded picture say what it needs.

### Encoding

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

- `codec: .Av1` makes AV1 where the chip can. `reorder` does nothing for it, and each packet is as in an `.obu` file.
- A picture is 4:2:0 with 8 bits, `Nv12` or `I420`, without gaps between the rows. Each has to be shown later than the one before.
- Take what's finished after each `push`. With 256 pictures under way, the next `push` fails.
- What comes out is as in a `.h264` or `.h265` file. Each keyframe has the stream's headers in front, so viewers can join there.
- `dot_w` and `dot_h` are for older video whose dots aren't square, and for H.264 only.
- `push_key` makes a keyframe now, such as when someone changes to this channel.
- `reorder` looks better for the same bits and adds delay. Then go by `decode_at` for the order.
- `live` asks the chip to keep up. A Mac's may leave pictures out, and `missing` says how many. With NVIDIA's, one picture stays under way instead of three.
- `set_bitrate` changes the bitrate on the way, from the next picture on and without a keyframe. NVIDIA's chips can't do that here yet.
- Some chips make pictures larger than you asked for. `width` and `height` of a packet say what decoders will show. What's too much is on the right and at the bottom, and whoever shows it has to cut it off, so tell them the real size.
- NVIDIA's driver only allows so many encoders at once on most chips. `open_encoder` says so when there's no room for another.
- It never falls back to encoding without the chip. `open_encoder` fails instead.

### AMD's and Intel's chips

On Linux, VA-API leads to both. `open_encoder` takes the first card that can encode the kind of video you ask for when there's no NVIDIA chip, or the one in `card`.

- AV1, H.264 and HEVC can be encoded, as far as the driver offers them. `find_chips` says that for each card. Fedora leaves H.264 and HEVC out of its drivers. RPM Fusion has fuller ones: `mesa-va-drivers-freeworld` for AMD and `intel-media-driver` for Intel.
- AMD's cards of 2022 (the RX 7000 series) only make AV1 in steps of 64 by 16 dots. 1920 by 1080 becomes 1920 by 1082 there, and 1366 by 768 becomes 1408 by 768. The real size is also in the video, as what AV1 calls the render size, but many players don't look at it. H.264 and HEVC always come out in the size you asked for.
- With `live`, each packet comes right after its picture: `take` waits for it. Pictures are never put in another order.
- Pictures that are on the card already, such as a screen, needn't be copied to the computer's memory. Linux shares them as DMA-BUFs:

```blood
let e = angiogram.open_encoder(angiogram.Options { width: 3840, height: 1080, codec: .Av1, bitrate: 20000000, live: true, card: 129 })?
let n = e.add_shared(angiogram.Shared { width: 3840, height: 1080, format, modifier, parts: [angiogram.SharedPart { file, offset, pitch }] })?
e.push_shared(n, at)?
while e.take()? is .Some(p) { send(p.data, p.key) }
```

- `add_shared` is for once per picture: a screen goes round in a few. `drop_shared` forgets one. You can close the files after `add_shared`. Leave the picture as it is until its packet is there.
- The card itself brings shared pictures into the colours of `Options`. They can have red, green and blue with 8 bits (`XR24`, `AR24`, `XB24`, `AB24`) or 10 (`XR30` and so on), or be `NV12` or `P010`. HDR isn't turned into plain colour.
- Fedora builds Intel's driver without the part that changes colours. The encoder then gets shared pictures as they are, which only works with 8 bits of red, green and blue, and with `Hd`. Others fail at `push_shared`: use `push` for them, or Intel's full driver. For HEVC, the chip then mixes the colours of `XR24` and `AR24` in the older way, that of `Sd`. The video says so, and players go by that.

They also decode H.264, HEVC, AV1 and VP9, if the driver offers it. Each packet is decoded when it's pushed, and its picture is copied to the computer's memory.

- `open_either` is best for AV1 and VP9, with 8 or 10 bits: where the chip can't do a video, or stops doing it, the decoder here goes on from the last keyframe. Film grain is added by the chip.
- H.264 has 8 bits and whole pictures. The decoder here does interlaced ones, and all others if the chip can't. Nobody has to notice.
- HEVC is for Main and Main 10. `open_decoder` fails if the chip can't do it, or if the video has more colours or bits. `angiogram.h265` decodes it without one.
- With Fedora's own drivers, neither H.264 nor HEVC is there: see above.
- A picture of 1920 by 1080 in H.264 or HEVC took both of the cards above 3 to 4 ms, with the copy, and one of 3840 by 2160 in HEVC with 10 bits 15 to 18 ms.

### On Windows

Direct3D 11 leads to the chips of all makers there. They decode H.264, HEVC, VP9 and AV1, if the driver offers it, but nothing is encoded yet. `find_chips` lists the cards, counted from 1. Each packet is decoded when it's pushed, and its picture is copied to the computer's memory.

- What's said above goes here too: `open_either` is best for AV1 and VP9, H.264 has 8 bits and whole pictures, and HEVC is for Main and Main 10 and fails without a chip.
- H.264 and HEVC below 64 by 32 aren't given to a chip: the Radeon made other pictures of some without saying so. Intel's has no HEVC below 64 by 64.
- After damaged H.264, the Radeon made wrong pictures even in the next film, or in another program. So on AMD's cards, twelve grey pictures that nobody sees go before each keyframe but the first. That takes about 9 ms at 1920 by 1080, and 76 at 3840 by 2160. It nearly always helps: with films damaged on purpose, something was still wrong later on in 2 of 640 tries, instead of 83 of 240 without it. Films without damage were always right.
- With several programs that decode at once, the Radeon can still make wrong pictures, and nothing says so. With AV1, two at once were right, but three weren't. Microsoft's own H.264 decoder has the same trouble there. Intel's chip was right with six at once. The tests decode several films at once, too, so a few of those for AV1 can fail with a Radeon. Each passes by itself.
- Neither driver says when a picture is damaged. In H.264 and HEVC it's shown as the chip made it, and what follows is right again from the next keyframe on, but for what's said above of the Radeon. `damaged` only counts what can be seen in the headers.
- With the copy, a picture took these times:

| | RX 7900 XTX | Intel Arrow Lake |
|---|---|---|
| 1920 by 1080 in H.264 | 4.0 ms | 4.8 ms |
| 1920 by 1080 in HEVC, VP9 and AV1 | 2 to 3 ms | 3 ms |
| 3840 by 2160 in VP9 and AV1 | 9 to 11 ms | 8 to 9 ms |
| 3840 by 2160 in HEVC and AV1 with 10 bits | 11 to 15 ms | 14 to 17 ms |

### MPEG-4

`.Mpeg4` is for MPEG-4 Part 2, which Xvid, DivX and FFmpeg's `mpeg4` make, and not for H.264. It does all of the Advanced Simple Profile that they use: pictures between two others, four movements in a block, quarters of a dot, matrices, interlaced pictures, and pictures that move as a whole (GMC). What a file says before the first picture has to be in front of the first packet.

NVIDIA's chips can't move whole pictures, and two pictures in one packet, as DivX has them, only have one time. So the decoder here always does those. The other films can look slightly different with the chip, as MPEG-4 leaves some rounding open.

The decoder here makes the very same pictures as FFmpeg with `-flags bitexact -idct simple`, but for two mistakes in FFmpeg 9.0.2: that forgets how blocks moved whose halves move apart, for the pictures between two others, and it's off by one with some pans.

### VC-1

`.Vc1` is for the Advanced Profile of VC-1, as on Blu-ray and HD DVD discs. Files often call it `WVC1`. It does all of that profile: whole pictures, two halves woven together or one after the other, pictures between two others, fades, and slices. What a file says before the first picture has to be in front of the first packet, with its marks. The mark in front of a picture can be missing, as in most MKV files, but not where you put headers in front of it: add `00 00 01 0D` between them then.

Video that's stored with less contrast than it's shown with is always decoded here, as it isn't known whether chips undo that.

The decoder here makes the very same pictures as FFmpeg with the standard's sample streams that were tried, and with thousands of made-up streams. FFmpeg 9.0.2 doesn't keep to the standard in a few places, and there the pictures differ:

- quality that varies in every picture (`DQUANT` 2)
- rounding how colours move (`FASTUVMC`) between two pictures, in woven pictures, and between halves
- longer movements up and down (`DMVRANGE`) in whole pictures of interlaced film
- pieces from far above or below an interlaced picture
- pictures between two others right after a fade and a repeated picture

### VP8, VP9 and AV1

`open_either` uses the video chip where it can do them, and else the decoders here. Those need `std.tasks.Tasks` to use all processor cores.

```blood
let d = angiogram.open_either(.Vp9)?
defer d.close()
for packet in packets {
    d.push(packet.data, packet.at)
    while d.take() is .Some(p) { show(p.pixels, p.width, p.height, p.at) }
}
d.finish()
while d.take() is .Some(p) { show(p.pixels, p.width, p.height, p.at) }
```

- Push the packets as MKV, WebM and MP4 have them, in the order they're decoded. Times can be in any unit. Pictures come in the order they're shown.
- `open_either(.Av1, curve, matrix)` takes what the file says of its brightness and colours, in the numbers of H.273. 2 means that it doesn't say. HDR, wide colours and more than 8 bits are brought down to what a common screen shows, in the same way with a chip and without.
- `open_either(.Av1, raw: true)` has `take_raw`, as above, for a Mac whose chip does AV1. Those pictures stay as the video has them: `deep` says whether that's 10 bits, and `light` whether it's HDR. The `CVPixelBuffer` says what its colours are. Where the decoder here does the work, `take_raw` fails, and `take` gives the picture. So ask for both after each `push`.
- A Mac's chip leaves out pictures from damage to the next keyframe, and goes on there. It doesn't do pictures below 64 by 64, which are decoded here.
- If the chip can't do this size or number of bits, or stops on the way, the decoder here goes on, and nobody has to notice. `uses_chip` says who does it. For that, it remembers what was pushed since the last keyframe, up to 128 MB.
- It begins with the first keyframe. `restart` begins anew somewhere else.
- `open_either(.Vp9, chip: false)` leaves the chip out of it.
- What it needs is `angiogram.Chip` and `std.tasks.PoolTasks` in your `provide`, and leave to use the processor's cores, as below.
- `open_decoder` knows these three too, but only with a chip, and fails without one.

### The decoders by themselves

Those for VP8, VP9, AV1 and HEVC also work by themselves, without the bundle `Chip`. All but VP8 need `std.tasks.Tasks`. Each takes packets in the same way.

```blood
let v = angiogram.av1.decoder(2, 2)
let p = angiogram.h264.Picture {}
for packet in packets {
    v.decode(packet.data, packet.time)
    while v.picture(mut p) is .Some(time) { show(p.y, p.u, p.v, p.w, p.h, time) }
}
v.end()
while v.picture(mut p) is .Some(time) { show(p.y, p.u, p.v, p.w, p.h, time) }
```

- `angiogram.av1.decoder(curve, matrix)` and `angiogram.vp9.decoder(curve)` take what the file says of its brightness and colours, in the numbers of H.273. 2 means that it doesn't say.
- A program that uses `open_either`, `av1`, `vp9` or `h265` has to let Angiogram use the processor's cores: add it with `--caps=Scheduler` too, or write `caps: [.Scheduler]` next to `allow_ffi: true` in its `Dep` and run `blood pkg lock`. Also put `std.tasks.PoolTasks` in your `provide`. All others need neither.
- `angiogram.h265.decoder()` wants `set_up` first, with what the file has for it (`hvcC`). That gives how many bytes say how long each part of a packet is, for `decode(data, size, time)`, or nothing if it's of a kind that can't be decoded.
- `angiogram.vp8` gives each picture right away: `decode(data)`, and then `picture(mut p)` if that and `is_shown(data)` are true.
- `is_key` says whether a packet can be started with, `look` what the pictures are like (not for VP8), and `reset` begins anew somewhere else.
- Pictures come out as 4:2:0 with 8 bits, whatever they had. HDR and wide colours are brought down to a common screen. `exactly` gives them as they were stored instead, to compare.
- VP9 can have any of its profiles, with up to 12 bits and full colours. AV1 has its film grain. HEVC is for Main and Main 10, as films and broadcasts have it.
- Damage does no harm, and the pictures are whole again from the next keyframe.

### Only the decoders here

`angiogram.h264`, `angiogram.mpeg4` and `angiogram.vc1` work by themselves and call nothing of the system. In `angiogram.h264`, `decoder()` puts pictures in order by what the video says, for players, and `live_decoder()` gives each as soon as it's made. Its pictures say whether they hold two moments (`interlaced`) and which rows come first (`top_first`), as each can differ: H.264 can mix whole pictures, woven ones, and halves that come one after the other. The other four above need nothing but `std.tasks.Tasks`.

## What it can't do

- Encode HDR or 10 bits. `open_decoder` doesn't turn HDR into plain colour either; `open_either` and the decoders that work by themselves do. H.264 with 10 bits comes out with 8.
- Sound, or files such as MP4 and MPEG-TS. It's for the video stream only.
- Resize pictures.
- MPEG-4 with shapes, sprites, layers or data partitioning, which films don't have, and DivX 3, which came before MPEG-4. Mistakes of very old versions of Xvid and DivX aren't made up for.
- VC-1 of the Simple and Main Profile, which is WMV3 in `.wmv` files. VC-1 can also ask for a picture to be stretched, or for only a part of it to be shown. That's ignored.
- Encode pictures that are on the graphics chip without copying them, but for AMD's and Intel's on Linux.
- Decode interlaced H.264, MPEG-2, MPEG-4, VC-1 and VP8 with AMD's or Intel's chips, or with any chip on Windows.
- Encode on Windows.

## Licence

[MIT](LICENSE), and the tables of numbers for VP8, VP9 and AV1 come from others under licences that allow this. [THIRD-PARTY.md](THIRD-PARTY.md) has their notices, which have to come with every copy, and so does [PATENTS-AV1.txt](PATENTS-AV1.txt), by which the members of the Alliance for Open Media license their patents on AV1.

The decoders for H.264, HEVC, VP8, VP9 and AV1 come from [Bloodamp](https://github.com/sithtoast/bloodamp), by the same author, who put these copies under MIT. The first two follow Recommendations ITU-T H.264 and H.265, and their tables come from there. VP8 follows RFC 6386, and VP9 and AV1 their Bitstream & Decoding Process Specifications. The MPEG-4 decoder was written for this package. It follows ISO/IEC 14496-2, and its tables come from there. So was the VC-1 decoder, which follows SMPTE ST 421:2013. Patents may still cover H.264, HEVC and VC-1 in some countries.

The places and numbers for NVIDIA's driver follow its public definitions, and nothing of NVIDIA's is in here. The same goes for VA-API, and for Direct3D 11, whose numbers are those of Microsoft's headers.

## Adding another chip

`src/decoder.blood` and `src/encoder.blood` don't know any chip. They keep pictures in order, wait for keyframes, and hand the work to a maker: `mac_decoder.blood`, `nvidia_decoder.blood`, `va_decoder.blood`, `va_encoder.blood`, `dx_decoder.blood`, or a decoder here. A new one, such as an encoder for Windows, needs a file of its own for each, its calls in the bundle `Chip`, and a line where the others are chosen and called. If it keeps pictures where they can be shown without copying, that's another kind of `Place`.

## Testing

After a change, run `tools/check`, with `LINUX_CC` set to a compiler that links for Linux if you have one. For Linux and NVIDIA, there's a made-up driver, which also reports what a real one might not forgive. It needs Docker, FFmpeg and a `CC` that links for Linux:

```sh
test/nvidia/build CC aarch64 build/driver       # or x86_64
test/nvidia/check.py arm64 build/linux build/driver   # with `decode` and `encode` for Linux in build/linux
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

Try one program at a time with a Radeon. `blood test` starts many, and then some of its tests with the chip can fail there.
