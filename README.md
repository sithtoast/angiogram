# Angiogram

Video in [Blood](https://blood-lang.org) alone: it decodes, deinterlaces and encodes. There is no C and no FFmpeg in it. What it doesn't do itself goes straight to macOS (VideoToolbox).

| | Done by |
|---|---|
| Decoding H.264 | The video chip, or the decoder here |
| Decoding interlaced H.264 | The decoder here |
| Decoding HEVC | The video chip, or macOS's own decoder |
| Decoding MPEG-2 | macOS's own decoder |
| Decoding MPEG-4 (Xvid, DivX) | The decoder here |
| Decoding VC-1 (Blu-ray, HD DVD) | The decoder here |
| Deinterlacing | Here |
| Encoding H.264 and HEVC | The video chip |

It needs Blood 0.0.22, and Apple silicon with macOS 15 or later. Elsewhere it compiles, but only decoding H.264, MPEG-4 and VC-1 and deinterlacing are meant to work, and that hasn't been run yet.

## Try it

`decode` and `encode` turn a transport stream (`.ts`) into video without compression, and that into H.264 or HEVC:

```sh
blood build angiogram.examples.decode.main -o build/decode
blood build angiogram.examples.encode.main -o build/encode
build/decode < in.ts | build/encode out.h264 6000000
```

`decode nochip` leaves the video chip out of it, and `hevc` as a third argument has `encode` make HEVC.

## Use it

To add it to a package of yours:

```sh
blood pkg add github:sithtoast/angiogram@v0.3.1 --allow-ffi --allow-callback angiogram_got_picture --allow-callback angiogram_got_frame
```

Blood refuses to add it without those three: they allow its calls to macOS, and the two functions that macOS calls back. You can also write it in your `package.blood` yourself:

```blood
deps: [Dep {
    name: "angiogram"
    source: .Git { url: "https://github.com/sithtoast/angiogram", tag: "v0.3.1" }
    allow_ffi: true
    allow_callbacks: ["angiogram_got_picture", "angiogram_got_frame", "angiogram_nvidia_header", "angiogram_nvidia_coded", "angiogram_nvidia_shown"]
}]
```

Then put `angiogram.Chip` in the `provide` of your `main`.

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
- Damaged data doesn't end anything, and `damaged` counts it. The chip leaves out all pictures from there to the next keyframe. `open_decoder(.H264, chip: false)` leaves the chip out of it, which hides most damage instead. Interlaced H.264, MPEG-2, MPEG-4 and VC-1 never use the chip.
- The size can change on the way. Look at each picture's `width` and `height`.
- `dot_w` and `dot_h` say how wide and high a dot is. Older channels often have dots that aren't square.
- HEVC can come with all its 10 bits: `open_decoder(.Hevc, deep: true)`. Pictures are then `P010`: like `Nv12`, but each number has two bytes, with the 10 bits at the upper end. Without `deep`, 10 bits become 8.
- `light` says whether HEVC is HDR (`Pq` or `Hlg`). The numbers stay as they are in the video: bringing HDR down to a common screen is up to you.
- `take_raw` gives a picture where macOS has it, as a `CVPixelBuffer`, without copying it. That's for showing it with Metal or Core Image. Close it soon. Pictures that the decoders here make have no such place, so it fails for them, and `take` still gives them.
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

- A picture is 4:2:0 with 8 bits, `Nv12` or `I420`, without gaps between the rows. Each has to be shown later than the one before.
- Take what's finished after each `push`. With 256 pictures under way, the next `push` fails.
- What comes out is as in a `.h264` or `.h265` file. Each keyframe has the stream's headers in front, so viewers can join there.
- `dot_w` and `dot_h` are for older video whose dots aren't square, and for H.264 only.
- `push_key` makes a keyframe now, such as when someone changes to this channel.
- `reorder` looks better for the same bits and adds delay. Then go by `decode_at` for the order.
- `live` asks the chip to keep up. It may leave pictures out, and `missing` says how many.
- It never falls back to encoding without the chip. `open_encoder` fails instead.

### MPEG-4

`.Mpeg4` is for MPEG-4 Part 2, which Xvid, DivX and FFmpeg's `mpeg4` make, and not for H.264. It does all of the Advanced Simple Profile that they use: pictures between two others, four movements in a block, quarters of a dot, matrices, interlaced pictures, and pictures that move as a whole (GMC). What a file says before the first picture has to be in front of the first packet.

It makes the very same pictures as FFmpeg with `-flags bitexact -idct simple`, but for two mistakes in FFmpeg 9.0.2: that forgets how blocks moved whose halves move apart, for the pictures between two others, and it's off by one with some pans.

### VC-1

`.Vc1` is for the Advanced Profile of VC-1, as on Blu-ray and HD DVD discs. Files often call it `WVC1`. It does all of that profile: whole pictures, two halves woven together or one after the other, pictures between two others, fades, and slices. What a file says before the first picture has to be in front of the first packet, with its marks. The mark in front of a picture can be missing, as in most MKV files, but not where you put headers in front of it: add `00 00 01 0D` between them then.

It makes the very same pictures as FFmpeg with the standard's sample streams that were tried, and with thousands of made-up streams. FFmpeg 9.0.2 doesn't keep to the standard in a few places, and there the pictures differ:

- quality that varies in every picture (`DQUANT` 2)
- rounding how colours move (`FASTUVMC`) between two pictures, in woven pictures, and between halves
- longer movements up and down (`DMVRANGE`) in whole pictures of interlaced film
- pieces from far above or below an interlaced picture
- pictures between two others right after a fade and a repeated picture

### Only the decoders here

`angiogram.h264`, `angiogram.mpeg4` and `angiogram.vc1` work by themselves and call nothing of macOS. In `angiogram.h264`, `decoder()` puts pictures in order by what the video says, for players, and `live_decoder()` gives each as soon as it's made. Its pictures say whether they hold two moments (`interlaced`) and which rows come first (`top_first`), as each can differ: H.264 can mix whole pictures, woven ones, and halves that come one after the other.

## What it can't do

- Encode HDR or 10 bits, or turn HDR into plain colour. H.264 with 10 bits comes out with 8.
- Sound, or files such as MP4 and MPEG-TS. It's for the video stream only.
- Resize pictures.
- MPEG-4 with shapes, sprites, layers or data partitioning, which films don't have, and DivX 3, which came before MPEG-4. Mistakes of very old versions of Xvid and DivX aren't made up for.
- VC-1 of the Simple and Main Profile, which is WMV3 in `.wmv` files. VC-1 can also ask for a picture to be stretched, or for only a part of it to be shown. That's ignored.
- Encode pictures that are on the graphics chip without copying them.

## Licence

[MIT](LICENSE). The H.264 decoder comes from [Bloodamp](https://github.com/sithtoast/bloodamp), by the same author, who put this copy under MIT. It follows Recommendation ITU-T H.264, and its tables come from there. The MPEG-4 decoder was written for this package. It follows ISO/IEC 14496-2, and its tables come from there. So was the VC-1 decoder, which follows SMPTE ST 421:2013. Patents may still cover H.264, HEVC and VC-1 in some countries.

After a change, run `tools/check`.
