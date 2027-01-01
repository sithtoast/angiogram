# Decoding

[Back to the README](../README.md)

There are three ways in. All of them take packets and give pictures.

| Use | For | With a chip | Without one |
|---|---|---|---|
| [`open_decoder`](#h264-hevc-mpeg-2-mpeg-4-and-vc-1) | H.264, HEVC, MPEG-2, MPEG-4 and VC-1, from broadcasts for example | the chip | the decoder here for H.264, MPEG-4 and VC-1. On a Mac, macOS does HEVC and MPEG-2 |
| [`open_either`](#vp8-vp9-and-av1) | VP8, VP9 and AV1, as in web video | the chip | the decoder here |
| [a decoder by itself](#the-decoders-by-themselves) | programs that never want a chip, and HEVC without one | not used | the decoder here |

## H.264, HEVC, MPEG-2, MPEG-4 and VC-1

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

**Packets**

- Push one whole picture at a time, as it is in a `.ts` or `.h264` file, in the order they're decoded.
- Times are in ticks of 1/90000 second, as in broadcast video. `take` goes by them to give the pictures in the order they're shown, as early as that's certain.
- Joining midway is fine: it begins at the next keyframe, and `skipped` says how many went by.
- When the times jump back, as when a source begins again, it goes on at the next keyframe. `restart` does that too, but drops what wasn't taken.

**Pictures**

- Pictures come as `Nv12`: 4:2:0 with 8 bits, without gaps between the rows.
- The size can change on the way. Look at each picture's `width` and `height`.
- `dot_w` and `dot_h` say how wide and high a dot is. Older channels often have dots that aren't square.
- HEVC can come with all its 10 bits: `open_decoder(.Hevc, deep: true)`. Pictures are then `P010`: like `Nv12`, but each number has two bytes, with the 10 bits at the upper end. Without `deep`, 10 bits become 8.
- `light` says whether HEVC, or AV1 with a chip of Apple, AMD or Intel or on Windows, is HDR (`Pq` or `Hlg`). The numbers stay as they are in the video: bringing HDR down to a common screen is up to you.

**Damage, and films that the chip can't do**

- Damaged data doesn't end anything, and `damaged` counts it. A Mac's chip leaves out all pictures from there to the next keyframe. `open_decoder(.H264, chip: false)` leaves the chip out of it, which hides most damage instead. NVIDIA's hides it by itself.
- If the chip can't do some H.264, MPEG-4 or VC-1, or stops doing it on the way, the decoder here goes on from the last keyframe. No picture is missing or comes twice, and `uses_chip` says who does it.

**Fewer copies**

- `take_raw` gives a picture where its maker has it, without copying it. `place` says what that is: so far only a `CVPixelBuffer` on a Mac, for showing it with Metal or Core Image. There can be other kinds later, so end a `match` over it with `_`. Close it soon. Pictures from NVIDIA's chip and from the decoders here only come as copies, so it fails for them, and `take` still gives them.
- `reuse` hands back a picture that you're done with, so that a later one gets its memory. Nobody has to, but new memory for each picture takes much of the time in 4K. So far that's for Windows, and for what `open_either` makes here. On Linux, AV1 in 4K with 10 bits took about 10 % less time with it than in 0.8.0. A program that keeps every picture took 11 to 17 % more. Why isn't known yet.

## VP8, VP9 and AV1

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

**Packets and pictures**

- Push the packets as MKV, WebM and MP4 have them, in the order they're decoded. Times can be in any unit. Pictures come in the order they're shown.
- It begins with the first keyframe. `restart` begins anew somewhere else.
- `open_either(.Av1, curve, matrix)` takes what the file says of its brightness and colours, in the numbers of H.273. 2 means that it doesn't say. HDR, wide colours and more than 8 bits are brought down to what a common screen shows, in the same way with a chip and without.
- `open_either(.Av1, raw: true)`, and the same with `.Vp9`, has [`take_raw`](#h264-hevc-mpeg-2-mpeg-4-and-vc-1) too, for a Mac whose chip does that. Those pictures stay as the video has them: `deep` says whether that's 10 bits, and `light` whether it's HDR. VP9 doesn't say that it's HDR, so give `open_either` the `curve` from the file. The `CVPixelBuffer` says what its colours are. Where the decoder here does the work, `take_raw` fails, and `take` gives the picture. So ask for both after each `push`.

**Chip or not**

- If the chip can't do this size or number of bits, or stops on the way, the decoder here goes on, and nobody has to notice. `uses_chip` says who does it. For that, it remembers what was pushed since the last keyframe, up to 128 MB.
- A Mac's chip leaves out pictures from damage to the next keyframe, and goes on there. It doesn't do pictures below 64 by 64, which are decoded here.
- `open_either(.Vp9, chip: false)` leaves the chip out of it.
- `open_decoder` knows these three too, but only with a chip, and fails without one.

**What your program needs**

- What it needs is `angiogram.Chip` and `std.tasks.PoolTasks` in your `provide`, and leave to [use the processor's cores](#the-decoders-by-themselves).

## Deinterlacing

An interlaced picture holds two moments. `angiogram.deinterlace.picture` makes one whole picture of each, with the help of the pictures before and after. `interlaced` and `top_first` of a decoded picture say what it needs.

## MPEG-4

`.Mpeg4` is for MPEG-4 Part 2, which Xvid, DivX and FFmpeg's `mpeg4` make, and not for H.264. It does all of the Advanced Simple Profile that they use: pictures between two others, four movements in a block, quarters of a dot, matrices, interlaced pictures, and pictures that move as a whole (GMC). What a file says before the first picture has to be in front of the first packet.

NVIDIA's chips can't move whole pictures, and two pictures in one packet, as DivX has them, only have one time. So the decoder here always does those. The other films can look slightly different with the chip, as MPEG-4 leaves some rounding open.

The decoder here makes the very same pictures as FFmpeg with `-flags bitexact -idct simple`, but for two mistakes in FFmpeg 9.0.2: that forgets how blocks moved whose halves move apart, for the pictures between two others, and it's off by one with some pans.

It can't do MPEG-4 with shapes, sprites, layers or data partitioning, which films don't have, and DivX 3, which came before MPEG-4. Mistakes of very old versions of Xvid and DivX aren't made up for.

## VC-1

`.Vc1` is for the Advanced Profile of VC-1, as on Blu-ray and HD DVD discs. Files often call it `WVC1`. It does all of that profile: whole pictures, two halves woven together or one after the other, pictures between two others, fades, and slices. What a file says before the first picture has to be in front of the first packet, with its marks. The mark in front of a picture can be missing, as in most MKV files, but not where you put headers in front of it: add `00 00 01 0D` between them then.

Video that's stored with less contrast than it's shown with is always decoded here, as it isn't known whether chips undo that.

The decoder here makes the very same pictures as FFmpeg with the standard's sample streams that were tried, and with thousands of made-up streams. FFmpeg 9.0.2 doesn't keep to the standard in a few places, and there the pictures differ:

- quality that varies in every picture (`DQUANT` 2)
- rounding how colours move (`FASTUVMC`) between two pictures, in woven pictures, and between halves
- longer movements up and down (`DMVRANGE`) in whole pictures of interlaced film
- pieces from far above or below an interlaced picture
- pictures between two others right after a fade and a repeated picture

It can't do the Simple and Main Profile, which is WMV3 in `.wmv` files. VC-1 can also ask for a picture to be stretched, or for only a part of it to be shown. That's ignored.

## The decoders by themselves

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

### Without `Tasks` or the system

`angiogram.h264`, `angiogram.mpeg4` and `angiogram.vc1` work by themselves and call nothing of the system. In `angiogram.h264`, `decoder()` puts pictures in order by what the video says, for players, and `live_decoder()` gives each as soon as it's made. Its pictures say whether they hold two moments (`interlaced`) and which rows come first (`top_first`), as each can differ: H.264 can mix whole pictures, woven ones, and halves that come one after the other. The other four, for HEVC, VP8, VP9 and AV1, need nothing but `std.tasks.Tasks`.
