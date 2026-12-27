# Angiogram

Video in [Blood](https://blood-lang.org) alone: it decodes, deinterlaces and encodes. There is no C and no FFmpeg in it. What it doesn't do itself goes straight to macOS (VideoToolbox).

| | Done by |
|---|---|
| Decoding H.264 | The video chip, or the decoder here |
| Decoding interlaced H.264 | The decoder here |
| Decoding HEVC | The video chip, or macOS's own decoder |
| Decoding MPEG-2 | macOS's own decoder |
| Deinterlacing | Here |
| Encoding H.264 and HEVC | The video chip |

It needs Blood 0.0.22, and Apple silicon with macOS 15 or later. Elsewhere it compiles, but only H.264 decoding and deinterlacing are meant to work, and that hasn't been run yet.

## Try it

`decode` and `encode` turn a transport stream (`.ts`) into video without compression, and that into H.264 or HEVC:

```sh
blood build angiogram.examples.decode.main -o build/decode
blood build angiogram.examples.encode.main -o build/encode
build/decode < in.ts | build/encode out.h264 6000000
```

`decode nochip` leaves the video chip out of it, and `hevc` as a third argument has `encode` make HEVC.

## Use it

Put `angiogram.Mac` in the `provide` of your `main`, allow its calls to macOS with `allow_ffi: true`, and, if Blood fetches the package, `allow_callbacks: ["angiogram_got_picture", "angiogram_got_frame"]`.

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
- Damaged data doesn't end anything, and `damaged` counts it. The chip leaves out all pictures from there to the next keyframe. `open_decoder(.H264, chip: false)` leaves the chip out of it, which hides most damage instead. Interlaced H.264 and MPEG-2 never use the chip.
- The size can change on the way. Look at each picture's `width` and `height`.
- `dot_w` and `dot_h` say how wide and high a dot is. Older channels often have dots that aren't square.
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

### Only the H.264 decoder

`angiogram.h264` works by itself and calls nothing of macOS. `decoder()` puts pictures in order by what the video says, for players, and `live_decoder()` gives each as soon as it's made.

## What it can't do

- HDR or 10 bits. Such video comes out with 8 bits.
- Sound, or files such as MP4 and MPEG-TS. It's for the video stream only.
- Resize pictures.
- For sure: interlaced H.264 whose two halves come as separate pictures. There's code for it, but `open_decoder` hasn't been tested with such video.
- Work with pictures on the graphics chip without copying them.

## Licence

[MIT](LICENSE). The H.264 decoder comes from [Bloodamp](https://github.com/sithtoast/bloodamp), by the same author, who put this copy under MIT. It follows Recommendation ITU-T H.264, and its tables come from there. Patents may still cover H.264 and HEVC in some countries.

After a change, run `tools/check`.
