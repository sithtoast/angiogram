/* A made-up driver for VA-API, to test Angiogram on computers without a chip of AMD or Intel. It's only for tests, and never part of
   the package.

   Built twice, with -DPART=1 and 2, it stands in for libva.so.2 and libva-drm.so.2. The places in what it's handed are written down
   here once more, apart from those in the package. With -DREAL and a folder with libva's headers, the compiler checks them.

   It keeps the headers that it's given, changes in them what the real drivers change, and puts made-up data behind them for a picture.
   Decoders show something odd for that, but all have to show the same. For H.264 and HEVC, what's behind them is from pictures that
   x264 and x265 made, in the folder VAFAKE_CODED: coded.py puts it there. If a header isn't right, those can't be decoded. All that was
   told goes to the file, for check.py to compare with what FFmpeg reads in the headers.

   Decoding isn't really done. What's said of each picture goes to the file, for check.py to compare with what FFmpeg reads in the same
   film, and the picture gets a pattern that says which one it is. Whatever a real driver might not forgive goes to the file in
   VAFAKE_LOG as "MISUSE", and so does what's left over at the end.

   VAFAKE says what's different, as words: "nodriver", "noav1", "noh26" (neither H.264 nor HEVC), "main" (only the
   lesser kind of H.264), "old" (it says nothing of how it makes HEVC), "nochange" (it can't change colours), "small" (nothing over 1000 dots),
   "intel" (it only changes some places in the headers, as Intel's driver does; else it makes them anew for squares of 64 by 16, as
   AMD's cards of 2022 do), "less" (it encodes with less of the chip), "cbr" (only with the same bitrate), "timed" (it begins each
   picture with its mark), "parts" (the data comes in parts), "refuses" (the 25th picture isn't taken), "broken" (the 25th picture can't
   be used), "nodecode", "no10" (it decodes nothing with 10 bits), "stops" (the 7th picture to decode isn't taken), "spoils" (the 7th can't be
   shown), "nostart" (it says that it changes colours, but doesn't begin to, as Intel's driver in Fedora), "noshare" (it doesn't take shared pictures), "slow" (5 ms for each), and "reads" (someone
   else uses it, such as FFmpeg, who may do things in other ways: it's only there to note what's told). */
#define _GNU_SOURCE
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define OUT __attribute__((visibility("default")))

#if PART == 2
extern void *vafake_display(int file);
OUT void *vaGetDisplayDRM(int file) { return vafake_display(file); }
#else
#ifdef REAL
#include <va/va.h>
#include <va/va_drmcommon.h>
#include <va/va_enc_av1.h>
#include <va/va_enc_h264.h>
#include <va/va_enc_hevc.h>
#include <va/va_dec_av1.h>
#include <va/va_dec_vp9.h>
#include <va/va_vpp.h>
#define AT(s, f, n) _Static_assert(offsetof(s, f) == (n), #s "." #f)
#define SIZE(s, n) _Static_assert(sizeof(s) == (n), #s)
SIZE(VASurfaceAttrib, 24); SIZE(VADRMPRIMESurfaceDescriptor, 312); SIZE(VAImage, 120); SIZE(VAProcPipelineParameterBuffer, 224); SIZE(VACodedBufferSegment, 48);
SIZE(VAEncPackedHeaderParameterBuffer, 28); SIZE(VAEncSequenceParameterBufferAV1, 88); SIZE(VAEncPictureParameterBufferAV1, 1032); SIZE(VAEncTileGroupBufferAV1, 20);
SIZE(VAEncMiscParameterRateControl, 60); SIZE(VAEncMiscParameterFrameRate, 24); SIZE(VAEncMiscParameterHRD, 24);
SIZE(VAEncSequenceParameterBufferH264, 1132); SIZE(VAEncPictureParameterBufferH264, 648); SIZE(VAEncSliceParameterBufferH264, 3140);
SIZE(VAEncSequenceParameterBufferHEVC, 116); SIZE(VAEncPictureParameterBufferHEVC, 576); SIZE(VAEncSliceParameterBufferHEVC, 1076);
AT(VAEncPictureParameterBufferH264, ReferenceFrames, 36); AT(VAEncPictureParameterBufferH264, coded_buf, 612); AT(VAEncSliceParameterBufferH264, RefPicList0, 36); AT(VAEncSliceParameterBufferH264, RefPicList1, 1188);
AT(VAEncPictureParameterBufferHEVC, reference_frames, 28); AT(VAEncPictureParameterBufferHEVC, coded_buf, 448); AT(VAEncSliceParameterBufferHEVC, ref_pic_list0, 12); AT(VAEncSliceParameterBufferHEVC, ref_pic_list1, 432);
SIZE(VADecPictureParameterBufferAV1, 1160); SIZE(VASliceParameterBufferAV1, 40); SIZE(VADecPictureParameterBufferVP9, 92); SIZE(VASliceParameterBufferVP9, 316); SIZE(VASegmentParameterVP9, 36);
AT(VADecPictureParameterBufferAV1, ref_frame_map, 40); AT(VADecPictureParameterBufferVP9, reference_frames, 4); AT(VASliceParameterBufferAV1, tile_row, 12); AT(VASliceParameterBufferAV1, tg_end, 18);
AT(VADRMPRIMESurfaceDescriptor, objects, 16); AT(VADRMPRIMESurfaceDescriptor, layers, 84); AT(VAImage, buf, 52); AT(VAImage, pitches, 68); AT(VAImage, offsets, 80);
AT(VAProcPipelineParameterBuffer, surface_region, 8); AT(VAProcPipelineParameterBuffer, output_region, 24); AT(VAProcPipelineParameterBuffer, output_color_standard, 36);
AT(VAProcPipelineParameterBuffer, input_color_properties, 132); AT(VAProcPipelineParameterBuffer, output_color_properties, 140); AT(VACodedBufferSegment, buf, 16); AT(VACodedBufferSegment, next, 24);
AT(VAEncSequenceParameterBufferAV1, bits_per_second, 12); AT(VAEncSequenceParameterBufferAV1, seq_fields, 16); AT(VAEncPictureParameterBufferAV1, reference_frames, 12);
AT(VAEncPictureParameterBufferAV1, ref_frame_idx, 44); AT(VAEncPictureParameterBufferAV1, primary_ref_frame, 52); AT(VAEncPictureParameterBufferAV1, picture_flags, 64);
AT(VAEncPictureParameterBufferAV1, base_qindex, 88); AT(VAEncPictureParameterBufferAV1, mode_control_flags, 100); AT(VAEncPictureParameterBufferAV1, tile_cols, 260);
AT(VAEncPictureParameterBufferAV1, width_in_sbs_minus_1, 264); AT(VAEncPictureParameterBufferAV1, height_in_sbs_minus_1, 390); AT(VAEncPictureParameterBufferAV1, bit_offset_qindex, 932);
AT(VAEncPictureParameterBufferAV1, bit_offset_loopfilter_params, 940); AT(VAEncPictureParameterBufferAV1, byte_offset_frame_hdr_obu_size, 952); AT(VAEncPictureParameterBufferAV1, tile_group_obu_hdr_info, 960);
#endif

#define U8(p, n) (*(uint8_t *)((char *)(p) + (n)))
#define U16(p, n) (*(uint16_t *)((char *)(p) + (n)))
#define U32(p, n) (*(uint32_t *)((char *)(p) + (n)))
#define U64(p, n) (*(uint64_t *)((char *)(p) + (n)))
#define NONE 0xffffffffu
#define NOTE(...) note("", __VA_ARGS__)
#define MISUSE(...) note("MISUSE: ", __VA_ARGS__)
static void note(const char *kind, const char *f, ...) {
    const char *path = getenv("VAFAKE_LOG"); FILE *o = path ? fopen(path, "a") : NULL; if (!o) return;
    va_list l; va_start(l, f); fputs(kind, o); vfprintf(o, f, l); fputc('\n', o); va_end(l); fclose(o);
}
static int is(const char *word) {
    const char *all = getenv("VAFAKE"); size_t n = strlen(word); if (!all) return 0;
    for (const char *p = all; (p = strstr(p, word)); p += n) if ((p == all || p[-1] == ' ') && (!p[n] || p[n] == ' ')) return 1;
    return 0;
}
static uint32_t crc(uint32_t c, const uint8_t *d, size_t n) {
    static uint32_t all[256]; if (!all[1]) for (int i = 255; i >= 0; i--) { uint32_t v = i; for (int k = 0; k < 8; k++) v = v >> 1 ^ (v & 1 ? 0xedb88320u : 0); all[i] = v; }
    c = ~c; while (n--) c = c >> 8 ^ all[(c ^ *d++) & 255]; return ~c;
}

/* Everything has a number, and each kind its own, so that none is taken for another. */
enum { CONFIG = 1, WORK, PICTURE, BUFFER, IMAGE };
typedef struct { int kind, format, w, h, busy, way, owner, open, type, made, many; uint8_t *d; size_t n; int file; uint32_t pitch, offset, letters, size; } Thing;
typedef struct { int file, begun, ended; } Display;
static Display display; static Thing things[4096]; static int count;
static uint32_t add(int kind) { if (count >= 4096) { for (int i = 0; i < 4096; i++) if (!things[i].kind) { memset(&things[i], 0, sizeof *things); things[i].kind = kind; return kind << 16 | i; } MISUSE("far too much is left open"); abort(); } things[count].kind = kind; return kind << 16 | count++; }
static Thing *get(int kind, uint32_t n, const char *who) { unsigned i = n & 65535; if ((int)(n >> 16) != kind || i >= (unsigned)count || things[i].kind != kind) { MISUSE("%s with %x, which isn't there", who, n); return NULL; } return &things[i]; }
static int check(void *d, const char *who) { if (d != &display || !display.begun || display.ended) { MISUSE("%s without a display", who); return 3; } return 0; }
#define CHECK if (check(dpy, __func__)) return 3
#define GET(name, kind, n) Thing *name = get(kind, n, __func__); if (!name) return 5
static void drop(Thing *t) { free(t->d); if (t->file > 0) close(t->file); memset(t, 0, sizeof *t); }

OUT void *vafake_display(int file) { if (lseek(file, 0, SEEK_CUR) < 0) { MISUSE("a file that isn't open"); return NULL; } display = (Display){file, 0, 0}; return &display; }
OUT void *vaSetInfoCallback(void *dpy, void *call, void *about) { if (!is("reads") && (dpy != &display || call || about)) MISUSE("another call for what it has to tell"); return NULL; }
OUT int vaInitialize(void *dpy, int *major, int *minor) { if (dpy != &display) MISUSE("another display"); display.begun = 1; *major = 1; *minor = 23; return is("nodriver") ? -1 : 0; }
OUT int vaTerminate(void *dpy) {
    CHECK; static const char *names[] = {"", "configs", "contexts", "pictures", "buffers", "images"}; int left[6] = {0};
    for (int i = 0; i < count; i++) left[things[i].kind]++;
    for (int k = 1; k < 6; k++) if (left[k]) MISUSE("%d %s are left", left[k], names[k]);
    memset(things, 0, sizeof things); count = 0; display.ended = 1; return 0;
}
OUT const char *vaErrorStr(int code) { return code == -1 ? "unknown libva error" : code == 1 ? "operation failed" : code == 12 ? "the requested VAProfile is not supported" : "invalid parameter"; }
OUT const char *vaQueryVendorString(void *dpy) { if (check(dpy, __func__)) return ""; return is("intel") ? "Intel iHD driver for Intel(R) Gen Graphics - 26.2.3 ()" : "Mesa Gallium driver 26.1.0 for AMD Made Up (radeonsi, navi31, LLVM 22.1.0, DRM 3.64, 7.2.11)"; }

/* What it can do: AV1, H.264, HEVC, and changing pictures. The numbers are those of an RX 7900 XTX with Mesa 26.2.3, and of an Arrow Lake chip with
   Intel's driver 26.2.4. */
static int able(int kind, int way) { if (kind == 13 && way == 1 && is("reads")) kind = 6; if (way == 1) return !is("nodecode") && (kind == 32 || kind == 19 || ((kind == 6 || kind == 17 || (kind == 7 && !is("main"))) && !is("noh26")) || ((kind == 21 || (kind == 18 && !is("noh26"))) && !is("no10"))); return (kind == 32 && !is("noav1")) || ((kind == 6 || kind == 17 || (kind == 7 && !is("main"))) && !is("noh26")) ? way == (is("less") ? 8 : 6) : kind == -1 && !is("nochange") ? way == 10 : 0; }
OUT int vaMaxNumEntrypoints(void *dpy) { if (check(dpy, __func__)) return 0; return 10; }
OUT int vaQueryConfigEntrypoints(void *dpy, int kind, int *list, int *n) { CHECK; *n = 0; for (int i = 1; i < 11; i++) if (able(kind, i)) list[(*n)++] = i; return *n ? 0 : 12; }
OUT int vaGetConfigAttributes(void *dpy, int kind, int way, uint32_t *list, int n) {
    CHECK; if (!able(kind, way)) return 12;
    for (int i = 0; i < n; i++) switch (list[i * 2]) {
        case 0: if (way == 1) list[i * 2 + 1] = kind == 21 || kind == 18 ? 0x100 : kind != 32 ? 1 : is("no10") ? 1 : 0x101; else list[i * 2 + 1] = is("intel") ? 0x220101 : 0x101; break;
        case 5: list[i * 2 + 1] = is("cbr") ? 2 | 16 : is("intel") ? 0x56 : 0x416; break;
        case 10: list[i * 2 + 1] = kind == 32 ? 0x1b : is("intel") ? 0x1f : 0xd; break;
        case 18: case 19: list[i * 2 + 1] = is("small") ? 1000 : list[i * 2] == 19 && !is("intel") ? 4352 : 8192; break;
        /* Sizes of a piece in 4 bytes with Intel's and in 2 with AMD's, those of a tile in 4, and which ways to transform. */
        case 54: list[i * 2 + 1] = is("intel") ? 0xffcf : 0xfc7; break;
        /* Which tools it has for HEVC, how large its blocks are, and with Intel's that pictures are always made from two others. */
        case 50: list[i * 2 + 1] = kind != 17 || is("old") ? 0x80000000u : is("intel") ? 0x1900464 | 2 << 22 : 0x20500050 | 1 << 12 | 1 << 18; break;
        case 51: list[i * 2 + 1] = kind != 17 || is("old") ? 0x80000000u : is("intel") ? 0xcf | 2 << 10 | 2 << 14 : 0xcf; break;
        case 39: list[i * 2 + 1] = kind == 17 && is("intel") ? 7 : 0x80000000u; break;
        default: list[i * 2 + 1] = 0x80000000u;
    }
    return 0;
}
OUT int vaCreateConfig(void *dpy, int kind, int way, uint32_t *list, int n, uint32_t *out) {
    CHECK; if (!able(kind, way)) return 12; int rate = 0, heads = 0, format = 0;
    if (way == 1) {
        int deep = kind == 21 || kind == 18, given = n ? (int)list[1] : deep ? 0x100 : 1;
        if (!is("reads") && (n != 1 || list[0] || !(given == 1 ? !deep : given == 0x100 && (deep || kind == 32)))) { MISUSE("settings to decode"); return 1; }
        *out = add(CONFIG); Thing *t = &things[*out & 65535]; t->way = way; t->type = kind; t->format = given; NOTE("decoder: %d with %d bits", kind, given == 1 ? 8 : 10); return 0;
    }
    for (int i = 0; i < n; i++) switch (list[i * 2]) { case 0: format = list[i * 2 + 1]; break; case 5: rate = list[i * 2 + 1]; break; case 10: heads = list[i * 2 + 1]; break; default: MISUSE("a wish %u", list[i * 2]); }
    if (kind != -1 && (format != 1 || heads != (kind == 32 ? 3 : 5) || (rate != 2 && rate != 4) || (is("cbr") && rate != 2))) { MISUSE("settings %d %d %d", format, rate, heads); return 1; }
    if (kind == -1 && n) MISUSE("wishes for changing pictures");
    *out = add(CONFIG); Thing *t = &things[*out & 65535]; t->way = way; t->type = kind; if (kind != -1) NOTE("encoder: %s, way %d, %s", kind == 32 ? "AV1" : kind == 17 ? "HEVC" : "H.264", way, rate == 2 ? "same bitrate" : "bitrate can change"); return 0;
}
OUT int vaDestroyConfig(void *dpy, uint32_t n) { CHECK; GET(t, CONFIG, n); drop(t); return 0; }

/* Pictures. Shared ones keep a copy of the file's number, as the real ones keep the memory. */
OUT int vaCreateSurfaces(void *dpy, unsigned format, unsigned w, unsigned h, uint32_t *out, unsigned n, char *wish, unsigned wishes) {
    CHECK; char *about = NULL; int memory = 0; if (is("reads")) wishes = 0;
    for (unsigned i = 0; i < wishes; i++) {
        char *a = wish + i * 24; if (U32(a, 4) != 2) MISUSE("a wish that isn't for setting");
        if (U32(a, 0) == 6 && U32(a, 8) == 1) memory = U32(a, 16); else if (U32(a, 0) == 7 && U32(a, 8) == 3) about = (char *)U64(a, 16); else MISUSE("a wish %u of kind %u", U32(a, 0), U32(a, 8));
    }
    if (!about && ((format != 1 && format != 0x100) || w % 8 || h % 8 || wishes)) MISUSE("pictures of format %u, %u by %u", format, w, h);
    if (about) {
        if (is("noshare")) return 1;
        if (memory != 0x40000000 || n != 1 || U32(about, 4) != w || U32(about, 8) != h || U32(about, 80) != 1 || !U32(about, 88) || U32(about, 88) > 4 || !U32(about, 12) || U32(about, 12) > U32(about, 88)) { MISUSE("a shared picture that isn't described well"); return 1; }
        static const uint32_t known[][3] = {{0x58524742, 0x34325258, 0x20000}, {0x41524742, 0x34325241, 0x20000}, {0x58424752, 0x34324258, 0x20000}, {0x41424752, 0x34324241, 0x20000}, {0x30335258, 0x30335258, 0x200000}, {0x30335241, 0x30335241, 0x200000}};
        int ok = 0; for (int k = 0; k < 6; k++) ok |= U32(about, 0) == known[k][0] && U32(about, 84) == known[k][1] && format == known[k][2];
        if (!ok) { MISUSE("letters %x and %x for %x", U32(about, 0), U32(about, 84), format); return 1; }
    }
    for (unsigned i = 0; i < n; i++) {
        out[i] = add(PICTURE); Thing *t = &things[out[i] & 65535]; t->w = w; t->h = h; t->format = format;
        if (!about) { t->d = malloc(t->n = w * h * 3 / 2 * (format == 1 ? 1 : 2)); memset(t->d, 0x99, t->n); continue; }
        for (unsigned k = 0; k < U32(about, 12); k++) { off_t s = lseek(U32(about, 16 + k * 16), 0, SEEK_END); if (s < 0 || (uint32_t)s != U32(about, 20 + k * 16)) MISUSE("file %u of a shared picture", k); if (U64(about, 24 + k * 16) != U64(about, 24)) MISUSE("two layouts"); }
        for (unsigned k = 0; k < U32(about, 88); k++) if (U32(about, 92 + k * 4) >= U32(about, 12)) MISUSE("a part in no file");
        t->file = dup(U32(about, 16)); t->offset = U32(about, 108); t->pitch = U32(about, 124); t->letters = U32(about, 84);
        NOTE("shared: %u by %u, %.4s, layout %llx, %u parts in %u files, row %u from %u", w, h, (char *)&t->letters, (unsigned long long)U64(about, 24), U32(about, 88), U32(about, 12), t->pitch, t->offset);
    }
    return 0;
}
OUT int vaDestroySurfaces(void *dpy, uint32_t *list, int n) { CHECK; for (int i = 0; i < n; i++) { GET(t, PICTURE, list[i]); if (t->busy) MISUSE("a picture ends while the chip works on it"); drop(t); } return 0; }

/* Work: encoding, or changing pictures. */
static struct { uint32_t work, into, list[1024]; int n; } now;
static struct { int w, h, pictures, since, ready, bits, rate; uint32_t slots[8]; } enc;
static struct { int pictures; } dec;
OUT int vaCreateContext(void *dpy, uint32_t config, int w, int h, int flag, uint32_t *list, int n, uint32_t *out) {
    CHECK; GET(c, CONFIG, config); int way = c->way; if (way != 10 && flag != 1) MISUSE("flags %d", flag); if (way == 10 && is("nostart")) return -1;
    if (way != 10 && (c->type == 7 || c->type == 6 ? w % 16 || h % 16 : c->type == 17 || c->type == 18 ? w % 8 || h % 8 : w % 64 || h % 64)) MISUSE("work on %d by %d", w, h);
    for (int i = 0; i < n; i++) if (!get(PICTURE, list[i], __func__)) return 6;
    *out = add(WORK); Thing *t = &things[*out & 65535]; t->way = way; t->w = w; t->h = h; t->type = c->type; t->format = c->format; if (way == 6 || way == 8) memset(&enc, 0, sizeof enc); return 0;
}
OUT int vaDestroyContext(void *dpy, uint32_t n) { CHECK; GET(t, WORK, n); drop(t); return 0; }
OUT int vaCreateBuffer(void *dpy, uint32_t work, int type, unsigned size, unsigned n, void *data, uint32_t *out) {
    CHECK; GET(c, WORK, work); if (n != 1 && (c->way != 1 || type != 4 || !n)) MISUSE("%u buffers in one", n); size *= n; if ((type == 21) != !data) MISUSE("a buffer of kind %d %s data", type, data ? "with" : "without");
    *out = add(BUFFER); Thing *t = &things[*out & 65535]; t->type = type; t->n = size; t->owner = work; t->many = n; t->d = malloc(size + 48 * 4); t->way = c->way; if (data) memcpy(t->d, data, size); return 0;
}
OUT int vaDestroyBuffer(void *dpy, uint32_t n) { CHECK; GET(t, BUFFER, n); if (t->open) MISUSE("a buffer ends while it's open"); if (t->busy) MISUSE("a buffer ends while the chip fills it"); drop(t); return 0; }
OUT int vaMapBuffer(void *dpy, uint32_t n, void **out) { CHECK; GET(t, BUFFER, n); if (t->open) MISUSE("a buffer is opened twice"); if (t->busy) MISUSE("data is read before it's there"); if (t->type != 21 && t->type != 9) MISUSE("a buffer of kind %d is opened", t->type); t->open = 1; *out = t->d; return 0; }
OUT int vaUnmapBuffer(void *dpy, uint32_t n) { CHECK; GET(t, BUFFER, n); if (!t->open) MISUSE("a buffer is closed twice"); t->open = 0; return 0; }
OUT int vaBeginPicture(void *dpy, uint32_t work, uint32_t into) { CHECK; GET(c, WORK, work); GET(p, PICTURE, into); if (now.work) MISUSE("two pictures at once"); if (p->busy) MISUSE("a picture is used while the chip works on it"); (void)c; now.work = work; now.into = into; now.n = 0; return 0; }
OUT int vaRenderPicture(void *dpy, uint32_t work, uint32_t *list, int n) { CHECK; if (work != now.work) MISUSE("another picture"); for (int i = 0; i < n; i++) { GET(b, BUFFER, list[i]); if (b->owner != (int)work) MISUSE("a buffer of other work"); if (now.n < 1024) now.list[now.n++] = list[i]; } return 0; }
OUT int vaSyncSurface(void *dpy, uint32_t n) { CHECK; GET(t, PICTURE, n); if (t->made < 0) return 23; if (t->busy) { if (is("slow")) usleep(5000); Thing *b = &things[(t->busy) & 65535]; b->busy = 0; t->busy = 0; } return 0; }

static int change(void) {
    if (now.n != 1) { MISUSE("%d buffers to change a picture", now.n); return 1; }
    char *p = (char *)things[now.list[0] & 65535].d; Thing *b = &things[now.list[0] & 65535], *to = &things[now.into & 65535], *from = get(PICTURE, U32(p, 0), __func__);
    if (b->type != 41 || b->n != 224 || !from) { MISUSE("no description of the change"); return 1; }
    char *a = (char *)U64(p, 8), *z = (char *)U64(p, 24); if (!a || !z) { MISUSE("it would be stretched"); return 1; }
    int w = U16(a, 4), h = U16(a, 6); if (U32(a, 0) || U32(z, 0) || U16(z, 4) != w || U16(z, 6) != h || w > from->w || h > from->h || w > to->w || h > to->h) MISUSE("areas %d by %d and %d by %d", w, h, U16(z, 4), U16(z, 6));
    if (U32(p, 16) != 13 || U32(p, 36) != 13 || U32(p, 40) || U32(p, 44)) MISUSE("colours %u to %u", U32(p, 16), U32(p, 36));
    /* Red, green and blue in the full range become mixed ones in the narrow one, and nothing else changes. */
    if (U8(p, 133) != 2 || U8(p, 136) != 0 || U8(p, 141) != 1 || U8(p, 134) != U8(p, 142) || U8(p, 135) != U8(p, 143) || !U8(p, 144)) MISUSE("colours aren't told right");
    NOTE("changed: %d by %d, colours %d %d %d", w, h, U8(p, 142), U8(p, 143), U8(p, 144));
    /* Its brightness is the second of the four bytes, which is green for all that has 8 bits. */
    uint8_t *row = malloc(w * 4); memset(to->d, 128, to->n);
    for (int y = 0; y < h; y++) { if (pread(from->file, row, w * 4, from->offset + (off_t)y * from->pitch) != w * 4) { MISUSE("a shared picture is too short"); break; } for (int x = 0; x < w; x++) to->d[y * to->w + x] = row[x * 4 + 1]; }
    free(row); return 0;
}

/* Bits. */
typedef struct { uint8_t *d; int at; } Pen;
static int bit(const uint8_t *d, int at) { return d[at / 8] >> (7 - at % 8) & 1; }
static unsigned bits(const uint8_t *d, int at, int n) { unsigned v = 0; while (n--) v = v << 1 | bit(d, at++); return v; }
static void put(Pen *p, unsigned v, int n) { while (n--) { if (p->at % 8 == 0) p->d[p->at / 8] = 0; p->d[p->at / 8] |= (v >> n & 1) << (7 - p->at % 8); p->at++; } }
static void change_bits(uint8_t *d, int at, unsigned v, int n) { while (n--) { int m = 1 << (7 - at % 8); d[at / 8] = v >> n & 1 ? d[at / 8] | m : d[at / 8] & ~m; at++; } }
static int most_bits(int v) { int n = 1; while (v >> n) n++; return n; }

/* The header for all pictures once more, with another size. */
static int resized(const uint8_t *d, int n, int w, int h, uint8_t *out) {
    int wide = 1; while (d[wide] & 128) wide++; int at = 8 + wide * 8 + 3 + 1 + 1 + 1 + 1 + 5 + 12, level = bits(d, at, 5); at += 5 + (level > 7); int a = bits(d, at, 4) + 1, b = bits(d, at + 4, 4) + 1;
    int ow = bits(d, at + 8, a) + 1, oh = bits(d, at + 8 + a, b) + 1; if (ow != enc.w || oh != enc.h) MISUSE("the header says %d by %d", ow, oh);
    Pen p = {out, 0}; for (int i = 0; i < at; i++) put(&p, bit(d, i), 1);
    int x = most_bits(w - 1), y = most_bits(h - 1); put(&p, x - 1, 4); put(&p, y - 1, 4); put(&p, w - 1, x); put(&p, h - 1, y);
    int end = n * 8 - 1; while (!bit(d, end)) end--;
    for (int i = at + 8 + a + b; i < end; i++) put(&p, bit(d, i), 1);
    put(&p, 1, 1); while (p.at % 8) put(&p, 0, 1);
    int left = p.at / 8 - 1 - wide; for (int i = 0; i < wide; i++) { out[1 + i] = (left & 127) | (i + 1 < wide ? 128 : 0); left >>= 7; } return p.at / 8;
}

#define TILE 24000
#ifndef SEED
#define SEED 1
#endif
/* What it was given to encode: a sum over it. */
static uint32_t given(int w, int h, int n) {
    Thing *in = &things[now.into & 65535]; uint32_t sum_in = 0; uint8_t *row = malloc(w * 4);
    if (in->file) { /* As Intel's encoder can: red, green and blue, straight from someone else. */ if (!is("intel") || in->format != 0x20000) MISUSE("a shared picture that it can't encode"); if (w > in->w || h > in->h) MISUSE("a shared picture that's too small"); if (n % 8 == 0) for (int y = 0; y < h; y++) { if (pread(in->file, row, w * 4, in->offset + (off_t)y * in->pitch) != w * 4) { MISUSE("a shared picture is too short"); break; } sum_in = crc(sum_in, row, w * 4); } NOTE("straight: %d by %d", w, h); }
    else { for (int y = 0; y < h; y++) sum_in = crc(sum_in, in->d + y * in->w, w); for (int y = 0; y < h / 2; y++) sum_in = crc(sum_in, in->d + (in->h + y) * in->w, w); }
    free(row); return sum_in;
}
/* Gives back what it made, in parts, each with where the next one is. */
static void hand_out(uint8_t *out, int len, Thing *to, uint32_t number, int n) {
    int parts = is("parts") ? 3 : 1, done = 0; memset(to->d, 0, 48 * parts); if (to->n < (size_t)len) MISUSE("its place is too small");
    for (int i = 0; i < parts; i++) { char *s = (char *)to->d + i * 48; int m = i + 1 < parts ? len / parts : len - done; U32(s, 0) = m; U32(s, 8) = is("broken") && n == 24 ? 0x8000 : 0; U64(s, 16) = (uint64_t)(to->d + 48 * parts + done); U64(s, 24) = i + 1 < parts ? (uint64_t)(s + 48) : 0; memcpy(to->d + 48 * parts + done, out + done, m); done += m; }
    free(out); to->busy = 1; things[now.into & 65535].busy = number; enc.pictures++;
}

/* H.264 and HEVC. Numbers are so many zeros, a one, and as many bits. */
static unsigned take(const uint8_t *d, int *at, int n) { unsigned v = bits(d, *at, n); *at += n; return v; }
static unsigned take_number(const uint8_t *d, int *at) { int z = 0; while (!bit(d, (*at)++)) if (++z > 31) { MISUSE("a number that has no end"); return 0; } unsigned v = z ? bits(d, *at, z) : 0; *at += z; return (1u << z) - 1 + v; }
static void put_number(Pen *p, unsigned v) { int n = most_bits(v + 1); put(p, 0, n - 1); put(p, v + 1, n); }
static void put_signed(Pen *p, int v) { put_number(p, v > 0 ? v * 2 - 1 : -v * 2); }
/* Without the 3 after two zeros, and with it and the mark in front. */
static int plain(const uint8_t *d, int n, uint8_t *out) { int z = 0, k = 0; for (int i = 0; i < n; i++) { if (z >= 2 && d[i] == 3) { z = 0; continue; } z = d[i] ? 0 : z + 1; out[k++] = d[i]; } return k; }
static int marked(const uint8_t *d, int n, uint8_t *out) { int z = 0, k = 4; memcpy(out, "\0\0\0\1", 4); for (int i = 0; i < n; i++) { if (z >= 2 && d[i] <= 3) { out[k++] = 3; z = 0; } z = d[i] ? 0 : z + 1; out[k++] = d[i]; } return k; }
static char *hex(const void *from, size_t n) { static const char digits[] = "0123456789abcdef"; const uint8_t *d = from; char *s = malloc(n * 2 + 2); for (size_t i = 0; i < n; i++) { s[i * 2] = digits[d[i] >> 4]; s[i * 2 + 1] = digits[d[i] & 15]; } s[n * 2] = 0; if (!n) strcpy(s, "-"); return s; }
/* HEVC's header for all pictures once more, as AMD's driver changes it: whole squares of 64 by 16, and its own way to divide what's transformed.
   It says how large pictures are to be shown, too. */
static int widened(const uint8_t *d, int n, int change, uint8_t *out, int *shown_w, int *shown_h) {
    int at = 16 + 8 + 96; Pen p = {out, 0}; take_number(d, &at); take_number(d, &at); for (int i = 0; i < at; i++) put(&p, bit(d, i), 1);
    int w = take_number(d, &at), h = take_number(d, &at), cut = take(d, &at, 1), side[4] = {0}; if (cut) for (int i = 0; i < 4; i++) side[i] = take_number(d, &at);
    *shown_w = w - 2 * side[1]; *shown_h = h - 2 * side[3]; if (side[0] || side[2] || !change) { if (side[0] || side[2]) MISUSE("it's cut on the left or at the top"); memcpy(out, d, n); return n; }
    int mw = (w + 63) / 64 * 64, mh = (h + 15) / 16 * 16; side[1] += (mw - w) / 2; side[3] += (mh - h) / 2;
    put_number(&p, mw); put_number(&p, mh); cut = side[1] || side[3]; put(&p, cut, 1); if (cut) for (int i = 0; i < 4; i++) put_number(&p, side[i]);
    int from = at; for (int i = 0; i < 3; i++) take_number(d, &at); take(d, &at, 1); for (int i = 0; i < 3 + 4; i++) take_number(d, &at); while (from < at) put(&p, bit(d, from++), 1);
    if (take_number(d, &at) || take_number(d, &at)) MISUSE("it says how often to divide, though the driver didn't"); put_number(&p, 2); put_number(&p, 2);
    int end = n * 8 - 1; while (!bit(d, end)) end--; while (at <= end) put(&p, bit(d, at++), 1); while (p.at % 8) put(&p, 0, 1); return p.at / 8;
}
/* A picture that x264 or x265 made: the first is a key, and `turn` counts from it. Each is a byte that says whether it's a key, how coarse it is,
   whether edges are softened, and its size. */
static uint8_t *coded(int hevc, int w, int h, int turn, int *n, int *coarse, int *soft) {
    static struct { char name[64]; uint8_t *d; long n; } kept; char name[64], path[600]; const char *kind = !hevc ? is("main") ? "main" : "high" : is("intel") ? "intel" : is("old") ? "old" : "amd";
    snprintf(name, sizeof name, "%s-%dx%d-%s.bin", hevc ? "hevc" : "h264", w, h, kind);
    if (strcmp(name, kept.name)) {
        const char *folder = getenv("VAFAKE_CODED"); snprintf(path, sizeof path, "%s/%s", folder ? folder : ".", name); FILE *f = fopen(path, "rb"); if (!f) { MISUSE("there's no %s", path); return NULL; }
        free(kept.d); fseek(f, 0, SEEK_END); kept.n = ftell(f); rewind(f); kept.d = malloc(kept.n); if (fread(kept.d, 1, kept.n, f) != (size_t)kept.n) MISUSE("%s can't be read", path); fclose(f); strcpy(kept.name, name);
    }
    int all = 0; for (long at = 0; at < kept.n; at += 8 + U32(kept.d, at + 4)) all++; if (turn) turn = 1 + (turn - 1) % (all - 1);
    long at = 0; while (turn--) at += 8 + U32(kept.d, at + 4); *n = U32(kept.d, at + 4); *coarse = kept.d[at + 1]; *soft = kept.d[at + 2]; return kept.d + at + 8;
}
static int encode26(Thing *work) {
    int hevc = work->type == 17, n = enc.pictures, stage = 0, said = 0, wishes = 0, bits_now = 0, rate = 0, room = 0, all_bits = 0, one_bits = 0; Thing *seq = NULL, *pic = NULL, *piece = NULL, *all = NULL, *one = NULL;
    for (int i = 0; i < now.n; i++) {
        Thing *b = &things[now.list[i] & 65535]; char *d = (char *)b->d; int order = b->type == 22 ? 0 : b->type == 27 ? 1 : b->type == 23 ? 2 : b->type == 25 || b->type == 26 ? 3 : 4; if (order < stage) MISUSE("another order"); stage = order;
        if ((b->type == 26) != !!said) MISUSE("a header without a description, or the other way round");
        switch (b->type) {
            case 22: seq = b; if (b->n != (hevc ? 116 : 1132)) MISUSE("size of what's said of all"); break;
            case 23: pic = b; if (b->n != (hevc ? 576 : 648)) MISUSE("size of what's said of one"); break;
            case 24: piece = b; if (b->n != (hevc ? 1076 : 3140)) MISUSE("size of a piece"); break;
            case 25: said = U32(d, 0); if (b->n != 28 || (said != 1 && said != 3) || U8(d, 8) != 1) MISUSE("a header's description"); room = U32(d, 4); break;
            case 26: if (b->n != (size_t)(room + 7) / 8) MISUSE("a header's size"); if (said == 1) { if (one) MISUSE("another order of headers"); all = b; all_bits = room; } else { one = b; one_bits = room; } said = 0; break;
            case 27: wishes++; if (U32(d, 0) == 0) rate = U32(d, 4); else if (U32(d, 0) == 1) bits_now = (long)U32(d, 4) * U32(d, 8) / 100; else if (U32(d, 0) != 5 || !U32(d, 8)) MISUSE("a wish %u", U32(d, 0)); break;
            default: MISUSE("a buffer of kind %d", b->type);
        }
    }
    if (!pic || !piece || !one) { MISUSE("something is missing"); return 1; }
    if (is("refuses") && n == 24) { enc.pictures++; return 1; }
    char *p = (char *)pic->d, *s = (char *)piece->d; int fields = U32(p, hevc ? 508 : 628), key = fields & 1; if (key) enc.since = 0;
    if (key != !!seq || key != !!all || (key && wishes != 3) || (n == 0 && !key) || (all_bits & 7)) MISUSE("a keyframe without all, or all without one");
    if (wishes) { if (wishes != 3 || !bits_now || !rate) MISUSE("%d wishes", wishes); if (bits_now / 1000 != enc.bits / 1000) NOTE("bitrate %d from %d, %d a second", (bits_now + 500) / 1000, n, rate & 65535); enc.bits = bits_now; if (rate >> 16 != 1) MISUSE("a rate %x", rate); }
    /* Only the one before is there to be made from. */
    int step = hevc ? 28 : 36, many = hevc ? 15 : 16, lists = hevc ? 12 : 36, twice = hevc && is("intel"); uint32_t mine = U32(p, 0); if (!get(PICTURE, mine, __func__)) return 6;
    if (!key && mine == enc.slots[0]) MISUSE("made from itself");
    for (int i = 0; i < many; i++) { char *f = p + step + i * step; int is_one = !key && !i; if (U32(f, 0) != (is_one ? enc.slots[0] : NONE) || U32(f, 8) != (is_one ? hevc ? 16u : 8u : 1u)) MISUSE("picture %d to be made from", i); }
    for (int l = 0; l < 2; l++) for (int i = 0; i < (hevc ? 15 : 32); i++) { char *f = s + lists + (l * (hevc ? 15 : 32) + i) * step; int is_one = !key && !i && (!l || twice); if (U32(f, 0) != (is_one ? enc.slots[0] : NONE) || (is_one && memcmp(f, p + step, step))) MISUSE("list %d, picture %d", l, i); }
    enc.slots[0] = mine; int turn = enc.since++;
    char *h1 = hex(seq ? seq->d : NULL, seq ? seq->n : 0), *h2 = hex(p, pic->n), *h3 = hex(s, piece->n), *h4 = hex(all ? all->d : NULL, all ? all->n : 0), *h5 = hex(one->d, one->n);
    NOTE("said %d %d %s %s %s %s %s %d", work->type, turn, h1, h2, h3, h4, h5, one_bits); free(h1); free(h2); free(h3); free(h4); free(h5);

    uint8_t *out = malloc(1 << 23), *flat = malloc(1 << 22); int len = 0, w = enc.w, h = enc.h;
    if (all) {
        /* Its parts. */
        int from = 0, count = 0; while (from + 4 <= (int)all->n) {
            int to = from + 4; if (U32(all->d, from) != 0x01000000) { MISUSE("a header without a mark"); break; } while (to < (int)all->n && !(to + 4 <= (int)all->n && U32(all->d, to) == 0x01000000)) to++;
            int m = plain(all->d + from + 4, to - from - 4, flat), kind = hevc ? flat[0] >> 1 : flat[0] & 31; static const int kinds[2][3] = {{7, 8, 0}, {32, 33, 34}}; if (count > 2 || kind != kinds[hevc][count]) MISUSE("header %d is of kind %d", count, kind); count++;
            if (kind == 33) { uint8_t *other = malloc(m + 64); m = widened(flat, m, !is("intel") && !is("old"), other, &w, &h); memcpy(flat, other, m); free(other); }
            if (kind == 7) { char *q = (char *)seq->d; w = U16(q, 24) * 16 - (int)U32(q, 1076) * 2; h = U16(q, 26) * 16 - (int)U32(q, 1084) * 2; if (U16(q, 24) * 16 != work->w || U16(q, 26) * 16 != work->h) MISUSE("it's said to be larger or smaller"); }
            len += marked(flat, m, out + len); from = to;
        }
        if (hevc && (U16(seq->d, 20) != work->w || U16(seq->d, 22) != work->h)) MISUSE("it's said to be larger or smaller"); enc.w = w; enc.h = h;
    }
    if (work->w - w > 15 || work->h - h > 15 || w > work->w || h > work->h) MISUSE("%d by %d in %d by %d", w, h, work->w, work->h);
    uint32_t sum_in = given(w, h, n); NOTE("picture %d: %s, order %d, %08x", n, key ? "key" : "from others", turn, sum_in);
    Thing *to = get(BUFFER, U32(p, hevc ? 448 : 612), __func__); if (!to) return 7; if (to->type != 21 || to->busy || to->open) MISUSE("its data has no place"); if (to->n < (size_t)w * h) MISUSE("its place is small");

    /* The header of the picture once more, with how coarse it really is, and what's in it from another encoder. */
    int mw = hevc && !is("intel") && !is("old") ? (work->w + 63) / 64 * 64 : work->w, mh = hevc && !is("old") && !is("intel") ? (work->h + 15) / 16 * 16 : work->h, size, coarse, soft; uint8_t *data = coded(hevc, mw, mh, turn, &size, &coarse, &soft); if (!data) return 1;
    if (U32(one->d, 0) != 0x01000000) MISUSE("a picture's header without a mark"); int m = plain(one->d + 4, one->n - 4, flat), end = m * 8 - (int)(one->n * 8 - one_bits), at = 0; uint8_t *made = calloc(1, 64 + size); Pen pen = {made, 0};
    if (!hevc) {
        if (take(flat, &at, 8) != (key ? 0x65 : 0x21) || take_number(flat, &at) || take_number(flat, &at) != (key ? 7 : 5) || take_number(flat, &at)) MISUSE("the header of a picture");
        if ((int)take(flat, &at, 8) != (turn & 255) || U16(p, 620) != (turn & 255)) MISUSE("a picture's number"); int id = key ? take_number(flat, &at) : 0; if (key && (id != U16(s, 14) || (n && id == enc.ready))) MISUSE("two keyframes with the same number"); if (key) enc.ready = id;
        if (key ? take(flat, &at, 2) : take(flat, &at, 3) || take_number(flat, &at)) MISUSE("what a picture is made from"); for (int i = 0; i < at; i++) put(&pen, bit(flat, i), 1);
        if (take_number(flat, &at) || at != end) MISUSE("the end of a picture's header, %d of %d", at, end); put_signed(&pen, coarse - 26); while (pen.at % 8) put(&pen, 1, 1);
    } else {
        int softer = !is("old"), recalls = is("intel");
        if (take(flat, &at, 16) != (key ? 19 << 9 | 1 : 1 << 9 | 1) || !take(flat, &at, 1) || (key && take(flat, &at, 1)) || take_number(flat, &at) || (int)take_number(flat, &at) != (key ? 2 : !twice)) MISUSE("the header of a picture");
        if (!key && ((int)take(flat, &at, 12) != (turn & 4095) || (int)U32(p, 4) != turn || take(flat, &at, 1) || take_number(flat, &at) != 1 || take_number(flat, &at) || take_number(flat, &at) || !take(flat, &at, 1) || (recalls && !take(flat, &at, 1)))) MISUSE("which picture is before it");
        for (int i = 0; i < at; i++) put(&pen, bit(flat, i), 1);
        if (softer) { if (take(flat, &at, 2) != 3) MISUSE("softer edges"); put(&pen, soft, 2); }
        if (!key) { int from = at; if (take(flat, &at, 1) || (twice && take(flat, &at, 1)) || (recalls && twice && !take(flat, &at, 1)) || take_number(flat, &at)) MISUSE("how a picture is made"); while (from < at) put(&pen, bit(flat, from++), 1); }
        if (take_number(flat, &at) || take(flat, &at, 1)) MISUSE("the end of a picture's header");
        /* Unlike with H.264, a one and zeros up to a whole byte belong to it. Intel's chips go on right behind what they're given, and don't add them. */
        if (at >= end || !take(flat, &at, 1)) MISUSE("a picture's header doesn't end with a one, %d of %d", at, end); while (at < end && !bit(flat, at)) at++; if (at != end || end % 8) MISUSE("a picture's header doesn't end with a whole byte, %d of %d", at, end);
        put_signed(&pen, coarse - 26); put(&pen, 0, 1); put(&pen, 1, 1); while (pen.at % 8) put(&pen, 0, 1);
    }
    memcpy(made + pen.at / 8, data, size); len += marked(made, pen.at / 8 + size, out + len); free(made); free(flat);
    hand_out(out, len, to, U32(p, hevc ? 448 : 612), n); return 0;
}
static int encode(Thing *work) {
    if (work->type != 32) return encode26(work);
    char *seq = NULL, *pic = NULL, *piece = NULL; const uint8_t *all = NULL, *one = NULL; int all_n = 0, one_n = 0, said = 0, wishes = 0, bits_now = 0, room = 0, rate = 0, n = enc.pictures, stage = 0;
    for (int i = 0; i < now.n; i++) {
        Thing *b = &things[now.list[i] & 65535]; char *d = (char *)b->d; int order = b->type == 22 ? 0 : b->type == 27 ? 1 : b->type == 23 ? 2 : b->type == 25 || b->type == 26 ? 3 : 4; if (order < stage) MISUSE("another order"); stage = order;
        if ((b->type == 26) != !!said) MISUSE("a header without a description, or the other way round");
        switch (b->type) {
            case 22: seq = d; if (b->n != 88) MISUSE("size of what's said of all"); break;
            case 23: pic = d; if (b->n != 1032) MISUSE("size of what's said of one"); break;
            case 24: piece = d; if (b->n != 20) MISUSE("size of a piece"); break;
            case 25: said = U32(d, 0); if (b->n != 28 || (said != 1 && said != 2) || U32(d, 4) % 8 || U8(d, 8) != 1) MISUSE("a header's description"); room = U32(d, 4) / 8; break;
            case 26: if (b->n != (size_t)room) MISUSE("a header's size"); if (said == 1) { all = b->d; all_n = room; } else { one = b->d; one_n = room; } said = 0; break;
            case 27: wishes++; switch (U32(d, 0)) {
                case 0: rate = U32(d, 4); if (b->n != 28) MISUSE("size of the rate"); break;
                case 1: bits_now = (long)U32(d, 4) * U32(d, 8) / 100; if (b->n != 64 || !U32(d, 12) || (U32(d, 28) & 6) != 6 || U32(d, 28) & 8) MISUSE("a wish for the bitrate"); break;
                case 5: if (b->n != 28 || !U32(d, 8) || U32(d, 4) > U32(d, 8)) MISUSE("a wish for the room"); break;
                default: MISUSE("a wish %u", U32(d, 0)); } break;
            default: MISUSE("a buffer of kind %d", b->type);
        }
    }
    if (!pic || !piece || !one) { MISUSE("something is missing"); return 1; }
    int w = U16(pic, 0) + 1, h = U16(pic, 2) + 1, type = U32(pic, 64) & 3, key = type == 0; if (n == 0) { enc.w = w; enc.h = h; }
    if (w != enc.w || h != enc.h || (w + 63) / 64 * 64 != work->w || (h + 63) / 64 * 64 != work->h) MISUSE("a picture of %d by %d", w, h);
    if (key != !!seq || key != !!all || (key && wishes != 3) || (n == 0 && !key)) MISUSE("a keyframe without all, or all without one");
    if (is("refuses") && n == 24) { enc.pictures++; return 1; }
    if (wishes) { if (wishes != 3 || !bits_now || !rate) MISUSE("%d wishes", wishes); if (bits_now / 1000 != enc.bits / 1000) NOTE("bitrate %d from %d, %d a second", (bits_now + 500) / 1000, n, rate & 65535); enc.bits = bits_now; if (rate >> 16 != 1) MISUSE("a rate %x", rate); }
    if (seq && (U32(seq, 8) != 1 || !U32(seq, 4) || !U32(seq, 12) || U32(seq, 16) != (1 << 8 | 1 << 12 | 3 << 17) || U8(seq, 20) != 7)) MISUSE("what's said of all");
    /* Which pictures there are, as a decoder would have them. */
    uint32_t seen = U32(pic, 4); int refresh = U8(pic, 54), order = U8(pic, 53); if (!get(PICTURE, seen, __func__)) return 6;
    if (key) { if (refresh != 255 || order || U8(pic, 52) != 7) MISUSE("a keyframe"); enc.since = 0; for (int i = 0; i < 8; i++) if (U32(pic, 12 + i * 4) != NONE) MISUSE("a keyframe from others"); }
    else {
        if (type != 1 || order != (enc.since & 255) || U8(pic, 52) != 0 || (U32(pic, 56) & 7) != 1) MISUSE("a picture's order %d, not %d", order, enc.since);
        for (int i = 0; i < 7; i++) { int s = U8(pic, 44 + i); if (s > 7 || U32(pic, 12 + s * 4) != enc.slots[s]) MISUSE("made from what isn't in %d", s); if (s <= 7 && enc.slots[s] == seen) MISUSE("made from itself"); }
        for (int i = 0; i < 8; i++) if (U32(pic, 12 + i * 4) != NONE && U32(pic, 12 + i * 4) != enc.slots[i]) MISUSE("another picture in %d", i);
    }
    for (int i = 0; i < 8; i++) if (refresh >> i & 1) enc.slots[i] = seen;
    enc.since++;
    /* Whether the header says the same. */
    int size = 0; while (one[1 + size] & 128) size++; size++; int at = (1 + size) * 8, long_size = is("intel") ? 4 : 2;
    if (one[0] != 26 || size != long_size) MISUSE("a header %x with a size in %d", one[0], size);
    if (bits(one, at, 1) || (int)bits(one, at + 1, 2) != type || !bits(one, at + 3, 1) || (int)bits(one, at + (key ? 6 : 7), 8) != order || (!key && (int)bits(one, at + 18, 8) != refresh)) MISUSE("the header says something else");
    if (!key) for (int i = 0; i < 7; i++) if ((int)bits(one, at + 27 + i * 3, 3) != U8(pic, 44 + i)) MISUSE("the header has other pictures");
    if (U8(pic, 88) != bits(one, U32(pic, 932), 8)) MISUSE("how coarse it is isn't at %u", U32(pic, 932));
    if (bits(one, U32(pic, 940), 16) || bits(one, U32(pic, 944), 16) || U32(pic, 948) != 16 || U32(pic, 940) != U32(pic, 932) + 14) MISUSE("other places");
    if ((int)U32(pic, 952) != all_n + 1 || (int)U32(pic, 956) != one_n * 8 || !(U8(pic, 960) & 2) || U8(pic, 94) != 1 || U8(pic, 95) != 255 || U32(pic, 104) & 1) MISUSE("sizes of the header");
    int cols = (w + 63) / 64, rows = (h + 63) / 64, across = U8(pic, 260), down = U8(pic, 261), sum = 0; for (int i = 0; i < across; i++) sum += U16(pic, 264 + i * 2) + 1; if (sum != cols || !across || across > 64) MISUSE("tiles across");
    sum = 0; for (int i = 0; i < down; i++) sum += U16(pic, 390 + i * 2) + 1; if (sum != rows || !down || down > 64) MISUSE("tiles down"); if (U8(piece, 0) || U8(piece, 1) != across * down - 1) MISUSE("the piece");
    uint32_t sum_in = given(w, h, n);
    NOTE("picture %d: %s, order %d, %08x", n, key ? "key" : "from others", order, sum_in);

    Thing *to = get(BUFFER, U32(pic, 8), __func__); if (!to) return 7; if (to->type != 21 || to->busy || to->open) MISUSE("its data has no place"); if (to->n < (size_t)w * h) MISUSE("its place is small");
    uint8_t *out = malloc(1 << 20), *head; int len = 0; if (is("timed")) { out[len++] = 18; out[len++] = 0; }
    if (all) { if (is("intel")) { memcpy(out + len, all, all_n); len += all_n; } else len += resized(all, all_n, (w + 63) / 64 * 64, (h + 15) / 16 * 16 == h ? h : (h + 1) / 2 * 2 + 2, out + len); }
    head = out + len; memcpy(head, one, one_n); len += one_n; change_bits(head, U32(pic, 932), 3 + (enc.since - 1) % 9, 8);
    /* The tiles, with sizes in 4 bytes: some noise, and then always the same, so that no decoder comes to an end before the picture does. Not
       all noise keeps to AV1's rules, and decoders may do as they like with what doesn't. This does for the sizes in check.py: after a
       keyframe, two pictures have some, and the others look like the one before. */
    unsigned dice = enc.since * 31 + SEED; int noise = key ? 2000 : enc.since == 4 || enc.since == 5 ? 100 : 0;
    int tiles = across * down, left = (tiles > 1) + (tiles - 1) * 4 + tiles * TILE; out[len++] = 34; { int v = left; while (v > 127) { out[len++] = (v & 127) | 128; v >>= 7; } out[len++] = v; }
    if (tiles > 1) out[len++] = 0;
    for (int t = 0; t < tiles; t++) { if (t + 1 < tiles) { U32(out, len) = TILE - 1; len += 4; } for (int i = 0; i < TILE; i++) { dice = dice * 1103515245 + 12345; out[len++] = i < noise ? dice >> 16 & 255 : key ? 0 : 255; } }
    hand_out(out, len, to, U32(pic, 8), n); return 0;
}
/* Decoding. What was told goes to the file, along with which pictures it says that others are in: by number, from 1 on. With noise over it, what's
   shown has 100000 more. */
static int number(uint32_t n) { if (n == NONE) return 0; Thing *t = get(PICTURE, n, "a picture that another is made from"); return t ? t->made : -1; }
static void paint(Thing *t, int n, int w, int h) {
    int big = t->format == 1 ? 1 : 2; memset(t->d, 0x99, t->n); t->made = n; if (n > 100000) n = n - 100000 + 128;
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) t->d[(y * t->w + x) * big + big - 1] = n * 37 + x + y * 3;
    for (int y = 0; y < (h + 1) / 2; y++) for (int x = 0; x < (w + 1) / 2; x++) { uint8_t *p = t->d + ((t->h + y) * t->w + x * 2) * big + big - 1; p[0] = n * 11 + x + y * 5; p[big] = n * 13 + x + y * 7; }
    /* Two bytes for each: only the upper one counts, as they come from 8 bits. */
    if (big == 2) { for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) t->d[(y * t->w + x) * 2] = 0; for (int y = 0; y < (h + 1) / 2; y++) for (int x = 0; x < (w + 1) / 2 * 2; x++) t->d[((t->h + y) * t->w + x) * 2] = 0; }
}
/* H.264 and HEVC, which are told in slices. The chip's numbers for pictures become those that the driver counts, so that it doesn't matter
   where someone keeps them. "said26" is about a picture, and "piece26" about each of its slices. */
static int decode26(Thing *work) {
    int hevc = work->type == 17 || work->type == 18, step = hevc ? 28 : 36, many = hevc ? 15 : 16; if (now.n < 3) { MISUSE("%d buffers to decode", now.n); return 1; }
    Thing *a = &things[now.list[0] & 65535], *into = &things[now.into & 65535], *scales = &things[now.list[1] & 65535]; int first = scales->type == 1 ? 2 : 1;
    if (a->type != 0 || (is("reads") && hevc ? a->n < 604 : a->n != (hevc ? 604 : 672)) || (first == 2 && scales->n != (hevc ? 1016 : 240)) || (first == 1 && !hevc) || (now.n - first) % 2) { MISUSE("other buffers to decode"); return 1; }
    int n = ++dec.pictures; if (is("stops") && n == 7) return 1;
    if (into->format != work->format) MISUSE("a picture with other bits");
    char *p = (char *)a->d; int w = hevc ? U16(p, 448) : (U16(p, 612) + 1) * 16, h = hevc ? U16(p, 450) : (U16(p, 614) + 1) * 16; uint32_t known[16];
    if (w > into->w || h > into->h || w != work->w || h != work->h) { MISUSE("%d by %d in %d by %d", w, h, into->w, into->h); if (!is("reads")) return 1; }
    if (U32(p, 0) != now.into) MISUSE("it goes somewhere else"); U32(p, 0) = n;
    for (int i = 0; i < many; i++) {
        char *f = p + step + i * step; known[i] = U32(f, 0); if ((known[i] == NONE) != (U32(f, 8) == 1)) MISUSE("picture %d is there, and isn't", i);
        if (known[i] == now.into) MISUSE("it's written over a picture that's still needed"); U32(f, 0) = known[i] == NONE ? 0 : number(known[i]); if (known[i] != NONE && (int)U32(f, 0) < 1) MISUSE("picture %d was never made", i);
    }
    if (known[many - 1] != NONE && hevc) MISUSE("too many pictures");
    char *h1 = hex(p, hevc ? 604 : a->n), *h2 = hex(first == 2 ? scales->d : NULL, first == 2 ? scales->n : 0); NOTE("said26 %d %d %d %s %s", n, work->type, (now.n - first) / 2, h1, h2); free(h1); free(h2);
    for (int i = first; i < now.n; i += 2) {
        Thing *s = &things[now.list[i] & 65535], *d = &things[now.list[i + 1] & 65535]; if (s->type != 4 || d->type != 5 || s->many != 1 || (is("reads") && hevc ? s->n < 264 : s->n != (hevc ? 264 : 3128))) { MISUSE("other buffers for a slice"); return 1; }
        if (U32(s->d, 0) != d->n || U32(s->d, 4) || U32(s->d, 8)) MISUSE("the size of a slice"); int kind = hevc ? d->d[0] >> 1 : d->d[0] & 31; if (hevc ? kind > 21 : kind != 1 && kind != 5) MISUSE("a slice begins with %d", d->d[0]);
        if (hevc) { if (U32(s->d, 12) >= d->n) MISUSE("a slice without data"); if ((U32(s->d, 52) & 1) != (i + 2 == now.n)) MISUSE("which slice is the last"); }
        else for (int l = 0; l < 64; l++) { char *f = (char *)s->d + 28 + l * 36; uint32_t v = U32(f, 0); if (v == NONE) { U32(f, 0) = 0; continue; } int there = 0; for (int k = 0; k < many; k++) there |= known[k] == v; if (!there) MISUSE("a slice is made from a picture that isn't among the known ones"); U32(f, 0) = number(v); }
        char *h3 = hex(s->d, hevc ? 264 : s->n); NOTE("piece26 %d %d %08x %s", n, (int)d->n, crc(0, d->d, d->n), h3); free(h3);
    }
    paint(into, n, w, h); if (is("spoils") && n == 7) into->made = -1; return 0;
}
static int decode(Thing *work) {
    if (work->type != 32 && work->type != 19 && work->type != 21) return decode26(work);
    int av1 = work->type == 32; if (now.n != 3) { MISUSE("%d buffers to decode", now.n); return 1; }
    Thing *a = &things[now.list[0] & 65535], *p = &things[now.list[1] & 65535], *d = &things[now.list[2] & 65535], *into = &things[now.into & 65535], *out = into;
    if (a->type != 0 || p->type != 4 || d->type != 5 || a->n != (av1 ? 1160 : 92) || p->n != (size_t)p->many * (av1 ? 40 : 316)) { MISUSE("other buffers to decode"); return 1; }
    int n = ++dec.pictures; if (is("stops") && n == 7) return 1;
    if (into->format != work->format) MISUSE("a picture with other bits");
    int w = U16(a->d, av1 ? 32 : 0) + av1, h = U16(a->d, av1 ? 34 : 2) + av1; if (w > into->w || h > into->h) { MISUSE("%d by %d in %d by %d", w, h, into->w, into->h); return 1; }
    char refs[200]; int at = 0; uint32_t *list = (uint32_t *)(a->d + (av1 ? 40 : 4));
    for (int i = 0; i < 8; i++) { if (list[i] == now.into) MISUSE("it's written over a picture that's still needed"); at += snprintf(refs + at, sizeof refs - at, " %d", number(list[i])); }
    if (av1) {
        if (U32(a->d, 8) != now.into) MISUSE("it goes somewhere else"); int noise = U32(a->d, 240) & 1; out = get(PICTURE, U32(a->d, 12), __func__); if (!out) return 6;
        if (noise != (out != into)) MISUSE("a place for noise"); for (int i = 0; i < 8; i++) if (list[i] == U32(a->d, 12)) MISUSE("noise is written over a picture that's still needed");
        if (p->many != U8(a->d, 416) * U8(a->d, 417)) MISUSE("%d pieces", p->many);
    }
    /* The pieces follow each other. Before each but the first and the last is how long it is, less 1. */
    unsigned end = 0, before = 0; if (!av1 && p->many != 1) MISUSE("more than one piece");
    for (int i = 0; i < p->many; i++) {
        uint8_t *s = p->d + i * (av1 ? 40 : 316); unsigned size = U32(s, 0), from = U32(s, 4); if (U32(s, 8) || !size || from < end || (uint64_t)from + size > d->n) { MISUSE("piece %d", i); return 1; }
        if (av1 && (U16(s, 12) != i / U8(a->d, 416) || U16(s, 14) != i % U8(a->d, 416) || U16(s, 16) || U16(s, 18) != p->many - 1)) MISUSE("piece %d is somewhere else", i);
        if (!i && from) MISUSE("something is before the first piece");
        if (i && i + 1 == p->many) { if (from != end) MISUSE("%u bytes before the last piece", from - end); }
        else if (i) { if (i == 1) before = from - end; unsigned v = 0; if (from - end != before || !before || before > 4) MISUSE("%u bytes before piece %d", from - end, i); else for (unsigned k = 0; k < before; k++) v |= (unsigned)d->d[end + k] << 8 * k; if (v != size - 1) MISUSE("piece %d has another size", i); }
        end = from + size;
    }
    if (end != d->n) MISUSE("something is behind the last piece");
    static const char digits[] = "0123456789abcdef"; char *hex = malloc(a->n * 2 + 1), *more = calloc(1, 633); for (size_t i = 0; i < a->n; i++) { hex[i * 2] = digits[a->d[i] >> 4]; hex[i * 2 + 1] = digits[a->d[i] & 15]; } hex[a->n * 2] = 0;
    if (!av1) for (int i = 0; i < 316; i++) { more[i * 2] = digits[p->d[i] >> 4]; more[i * 2 + 1] = digits[p->d[i] & 15]; }
    NOTE("told %d from%s, %d bytes %08x: %s %s", n, refs, (int)d->n, crc(0, d->d, d->n), hex, more); free(hex); free(more);
    paint(into, n, w, h); if (out != into) paint(out, 100000 + n, w, h); if (is("spoils") && n == 7) out->made = -1; return 0;
}
OUT int vaEndPicture(void *dpy, uint32_t work) {
    CHECK; GET(c, WORK, work); if (work != now.work) { MISUSE("another picture ends"); return 1; }
    int r = c->way == 10 ? change() : c->way == 1 ? decode(c) : encode(c); now.work = 0; return r;
}

/* What Angiogram doesn't ask, and FFmpeg does. */
OUT int vaMaxNumProfiles(void *dpy) { return check(dpy, __func__) ? 0 : 8; }
OUT int vaQueryConfigProfiles(void *dpy, int *list, int *n) { CHECK; static const int all[] = {6, 7, 13, 17, 18, 19, 21, 32}; *n = 8; memcpy(list, all, sizeof all); return 0; }
OUT int vaMaxNumImageFormats(void *dpy) { return check(dpy, __func__) ? 0 : 2; }
static void form(char *f, int deep) { memset(f, 0, 48); U32(f, 0) = deep ? 0x30313050 : 0x3231564e; U32(f, 4) = 1; U32(f, 8) = deep ? 24 : 12; }
OUT int vaQueryImageFormats(void *dpy, char *list, int *n) { CHECK; form(list, 0); form(list + 48, 1); *n = 2; return 0; }
OUT int vaQuerySurfaceAttributes(void *dpy, uint32_t config, char *list, unsigned *n) {
    CHECK; GET(t, CONFIG, config); if (list && *n >= 3) { memset(list, 0, 72); for (int i = 0; i < 3; i++) { char *a = list + i * 24; U32(a, 0) = i == 0 ? 1 : i == 1 ? 3 : 5; U32(a, 4) = i ? 1 : 3; U32(a, 8) = 1; U32(a, 16) = i ? 8192 : t->format == 1 ? 0x3231564e : 0x30313050; } } *n = 3; return 0;
}
OUT int vaDeriveImage(void *dpy, uint32_t from, char *out) { CHECK; (void)from; (void)out; return 1; }
OUT void *vaSetErrorCallback(void *dpy, void *call, void *about) { (void)dpy; (void)call; (void)about; return NULL; }
OUT int vaSetDriverName(void *dpy, char *name) { (void)dpy; (void)name; return 0; }
OUT int vaDisplayIsValid(void *dpy) { return dpy == &display; }

#define NOT_HERE(name) OUT int name(void) { MISUSE("%s", #name); return 20; }
NOT_HERE(vaGetDisplayAttributes) NOT_HERE(vaSyncBuffer) NOT_HERE(vaReleaseBufferHandle) NOT_HERE(vaAcquireBufferHandle) NOT_HERE(vaMapBuffer2) NOT_HERE(vaExportSurfaceHandle) NOT_HERE(vaQueryVideoProcPipelineCaps) NOT_HERE(vaQueryVideoProcFilterCaps)

/* Pictures in memory. */
OUT int vaCreateImage(void *dpy, char *form, int w, int h, char *out) {
    CHECK; int big = U32(form, 0) == 0x30313050 ? 2 : 1; if ((big == 1 && U32(form, 0) != 0x3231564e) || U32(form, 4) != 1 || U32(form, 8) != 12u * big) MISUSE("another kind of picture"); int pitch = (w * big + 255) / 256 * 256, low = (h + 1) / 2;
    uint32_t b = add(BUFFER), i = add(IMAGE); Thing *t = &things[b & 65535]; t->type = 9; t->n = pitch * (h + low); t->d = malloc(t->n); t = &things[i & 65535]; t->owner = b; t->w = w; t->h = h; t->pitch = pitch; t->format = big == 2 ? 0x100 : 1;
    memset(out, 0, 120); U32(out, 0) = i; memcpy(out + 4, form, 48); U32(out, 52) = b; U16(out, 56) = w; U16(out, 58) = h; U32(out, 60) = pitch * (h + low); U32(out, 64) = 2; U32(out, 68) = U32(out, 72) = pitch; U32(out, 84) = pitch * h; return 0;
}
OUT int vaDestroyImage(void *dpy, uint32_t n) { CHECK; GET(t, IMAGE, n); drop(&things[t->owner & 65535]); drop(t); return 0; }
OUT int vaPutImage(void *dpy, uint32_t to, uint32_t image, int x, int y, unsigned w, unsigned h, int tx, int ty, unsigned tw, unsigned th) {
    CHECK; GET(p, PICTURE, to); GET(i, IMAGE, image); Thing *b = &things[i->owner & 65535]; if (x || y || tx || ty || w != tw || h != th || (int)w != i->w || (int)h != i->h) MISUSE("it would be stretched"); if (b->open) MISUSE("a picture is taken while it's open"); if (p->busy) MISUSE("a picture is written while the chip reads it");
    for (unsigned r = 0; r < h; r++) memcpy(p->d + r * p->w, b->d + r * i->pitch, w); for (unsigned r = 0; r < (h + 1) / 2; r++) memcpy(p->d + (p->h + r) * p->w, b->d + (i->h + r) * i->pitch, w); return 0;
}
OUT int vaGetImage(void *dpy, uint32_t from, int x, int y, unsigned w, unsigned h, uint32_t image) {
    CHECK; GET(p, PICTURE, from); GET(i, IMAGE, image); Thing *b = &things[i->owner & 65535]; int big = i->format == 1 ? 1 : 2;
    if (x || y || (int)w != i->w || (int)h != i->h || (int)w != p->w || (int)h != p->h || i->format != p->format) MISUSE("it would be stretched"); if (b->open) MISUSE("a picture is written while it's open"); if (p->busy || p->made < 1) MISUSE("a picture that isn't there");
    for (unsigned r = 0; r < h * 3 / 2; r++) memcpy(b->d + r * i->pitch, p->d + r * p->w * big, w * big); return 0;
}
#endif
