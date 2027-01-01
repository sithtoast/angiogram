A test of NVIDIA's video chips with Angiogram
=============================================

Thank you for trying this!

Angiogram is an open package for the language Blood that decodes and encodes
video: https://github.com/sithtoast/angiogram
On Windows, it can now encode with NVIDIA's chips. H.264 and HEVC worked with
the first real card, a GeForce RTX 5090. AV1 didn't begin, and decoding AV1
ended the program. Both should be right now, but I have no such card myself.
This test shows whether it all works with yours.

What you need
-------------
- Windows 10 or 11 with 64 bits, on an Intel or AMD processor
- an NVIDIA graphics card with driver 471.41 or newer (522.25 for AV1)

What to do
----------
1. Unpack the whole zip file into a folder of its own.
2. Close what's using the encoder, such as OBS or a game that's recording.
3. Double-click run.cmd. It takes a few minutes, and the card has some work.
4. Send the file report.txt from that folder to whoever asked you, or put it
   into an issue at https://github.com/sithtoast/angiogram/issues
   If there are files whose names begin with "bad", please add those, too.

Windows may warn that it doesn't know who made this, as the program isn't
signed. If you'd rather build it yourself, all of its source is in the
repository above. test/windows/nvenc/build says how.

What it does, and what it doesn't
---------------------------------
It draws moving test pictures, encodes them as H.264, HEVC and AV1 with your
card, decodes them again and compares. It also decodes the short test films
in the folder "films" with the card. It installs nothing, needs no
administrator, doesn't use the network, and reads none of your files. It only
writes into its own folder. Delete that folder, and all of it is gone.

What's in the report
--------------------
- the version of Windows
- which graphics cards there are, and NVIDIA's driver version and memory
- for each test: whether it went well, how good the pictures were, and how
  fast it was

There's no name, no folder and no serial number in it. You can read it before
you send it: it's plain text.

If it crashes, that's worth knowing, too. The report then says what it was at.

Made from @MADE@. Licence: MIT, see LICENSE.txt.
