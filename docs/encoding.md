# Encoding

[Back to the README](../README.md)

A video chip encodes: on a Mac, on Linux with NVIDIA, AMD or Intel, and on Windows with NVIDIA. [Video chips](chips.md) says what each of them needs.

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

## Pictures going in

- A picture is 4:2:0 with 8 bits, `Nv12` or `I420`, without gaps between the rows. Each has to be shown later than the one before.
- `dot_w` and `dot_h` are for older video whose dots aren't square, and for H.264 only.
- `push_key` makes a keyframe now, such as when someone changes to this channel.

## Packets coming out

- Take what's finished after each `push`. With 256 pictures under way, the next `push` fails.
- What comes out is as in a `.h264` or `.h265` file. Each keyframe has the stream's headers in front, so viewers can join there.
- Some chips make pictures larger than you asked for. `width` and `height` of a packet say what decoders will show. What's too much is on the right and at the bottom, and whoever shows it has to cut it off, so tell them the real size.

## Options

- `bitrate` is an average. Where pictures need it, there are more bits for a while. NVIDIA's chips go up to one and a half times as many. Only AV1 is made with a constant bitrate there: in films that are hard to encode, just the first second or two can have two to three times as many.
- `codec: .Av1` makes AV1 where the chip can. `reorder` does nothing for it, and each packet is as in an `.obu` file.
- `reorder` looks better for the same bits and adds delay. Then go by `decode_at` for the order.
- `live` asks the chip to keep up. A Mac's may leave pictures out, and `missing` says how many. With NVIDIA's, one picture stays under way instead of three.
- `set_bitrate` changes the bitrate on the way, from the next picture on and without a keyframe. NVIDIA's chips can't do that here yet.

## When it isn't possible

- There's no encoder here that works without a chip, so `open_encoder` fails instead.
- On Windows, AMD's and Intel's chips don't encode here yet, and `open_encoder` says so. With several graphics cards, it takes the first of NVIDIA's that can do it, or the one in `card`.
- NVIDIA's driver only allows so many encoders at once on most chips. `open_encoder` says so when there's no room for another.

## Pictures that are on the card already

This works with AMD's and Intel's chips on Linux.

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
