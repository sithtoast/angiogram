/* A made-up NVIDIA driver, to test Angiogram on computers without such a chip. It's only for tests, and never part of the package.

   Built three times, with -DPART=1, 2 and 3, it stands in for libcuda.so.1, libnvcuvid.so.1 and libnvidia-encode.so.1.
   On Windows, `build-windows` makes parts 1 and 3 of it, as nvcuda.dll and nvEncodeAPI64.dll. There's no part 2, as Direct3D 11 decodes there.

   It knows the sizes, places and versions of NVIDIA's definitions (version 11.1, and 12.0 for encoding AV1). With -DREAL and a folder
   with those of FFmpeg's nv-codec-headers, of either version, the compiler also checks each place against them.

   Its decoder reads headers and then makes up pictures that show their time: see `paint`. Its encoder writes real H.264, but
   without making anything smaller. Whatever a real driver might not forgive goes to the file in NVFAKE_LOG as "MISUSE".

   NVFAKE says what's different, as words: "nochip", "old", "nompeg2", "noencoder", "nosession", "small" (nothing over 1000 dots),
   "nob" (no reordering), "damage" (every tenth picture is broken), "slow" (the encoder takes 5 ms for each), "older" (only decodes MPEG-2,
   H.264 and HEVC), "eight" (only 8 bits), "nomemory" (no decoder can be made), "dies" (decoding is refused after 25 pictures), "blind"
   (pictures can't be had after 25), "newchip" (encodes AV1, too), "firstbroken" (the first of several chips can't be used),
   "anylist" (the encoder begins with any version. Without that, it's only the one that its list was last asked for with, as a real driver
   has it: 621.47 with a GeForce RTX 5090).

   On Windows, NVFAKE_CARDS says which graphics cards it takes for NVIDIA's, as `find_chips` numbers them: "2,1" makes the second one the
   driver's first chip, and the first one its second. Without it, there's one chip that's none of Windows's cards. */
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#define COBJMACROS
#define INITGUID
#include <windows.h>
#include <dxgi.h>
#include <process.h>
/* Windows has these for things of its own. */
#undef far
#undef OUT
#define byte put_byte
#define getpid _getpid
#define usleep(n) Sleep((n) / 1000)
#define OUT __declspec(dllexport)
#define FROM_1 __declspec(dllimport)
#define EACH_THREAD __declspec(thread)
/* What comes after this is done when the program ends. */
#define AT_END static void end(void); BOOL WINAPI DllMain(HINSTANCE me, DWORD why, void *x) { (void)me; (void)x; if (why == DLL_PROCESS_DETACH) end(); return TRUE; } static void end(void)
#else
#include <unistd.h>
#define OUT __attribute__((visibility("default")))
#define FROM_1
#define EACH_THREAD __thread
#define AT_END __attribute__((destructor)) static void end(void)
#endif

#ifdef REAL
#include "dynlink_cuda.h"
#include "dynlink_nvcuvid.h"
/* These two are declared there with other names for the same kinds. */
#define NvEncodeAPIGetMaxSupportedVersion declared_1
#define NvEncodeAPICreateInstance declared_2
#include "nvEncodeAPI.h"
#undef NvEncodeAPIGetMaxSupportedVersion
#undef NvEncodeAPICreateInstance
#define AT(T, field, place) (offsetof(T, field) == (place) ? (place) : (int)sizeof(char[offsetof(T, field) == (place) ? 1 : -1]))
#define SIZE(T, n) (sizeof(char[sizeof(T) == (n) ? 1 : -1]) * (n))
#if NVENCAPI_MAJOR_VERSION >= 12
#define AT12 AT
#define SIZES(T, n, n12) SIZE(T, n12)
#else
#define SIZES(T, n, n12) SIZE(T, n)
#endif
#else
#define AT(T, field, place) (place)
#define SIZE(T, n) (n)
#define SIZES(T, n, n12) (n)
#endif
#ifndef AT12
#define AT12(T, field, place) (place)
#endif
#define U8(p, at) (*(uint8_t *)((char *)(p) + (at)))
#define U16(p, at) (*(uint16_t *)((char *)(p) + (at)))
#define U32(p, at) (*(uint32_t *)((char *)(p) + (at)))
#define I32(p, at) (*(int32_t *)((char *)(p) + (at)))
#define U64(p, at) (*(uint64_t *)((char *)(p) + (at)))
#define I64(p, at) (*(int64_t *)((char *)(p) + (at)))
#define PTR(p, at) (*(void **)((char *)(p) + (at)))

static int is(const char *what) {
    const char *e = getenv("NVFAKE"); size_t n = strlen(what);
    for (; e && (e = strstr(e, what)); e += n) if ((e == getenv("NVFAKE") || e[-1] == ' ') && (!e[n] || e[n] == ' ')) return 1;
    return 0;
}
static void say(const char *kind, const char *f, ...) {
    const char *p = getenv("NVFAKE_LOG"); FILE *o = p ? fopen(p, "a") : NULL; va_list a;
    if (!o) o = stderr;
    fprintf(o, "%s %d: ", kind, getpid()); va_start(a, f); vfprintf(o, f, a); va_end(a); fputc('\n', o);
    if (o != stderr) fclose(o); else fflush(o);
}
#define MISUSE(...) say("MISUSE", __VA_ARGS__)
#define NOTE(...) say("note", __VA_ARGS__)

/* The other two parts ask the first one whether the chip is in use on this thread. */
#if PART != 1
FROM_1 extern int nvfake_current(void);
#endif

#if PART == 1
static int begun, kept; static EACH_THREAD int depth; static int copies;
OUT int nvfake_current(void) { return depth > 0 && kept > 0; }
#define FIRST 7
#ifdef _WIN32
/* The number of Windows's card that this chip is, or 0. */
static int card_of(int chip) { const char *c = getenv("NVFAKE_CARDS"); return c && *c ? atoi(c + chip * 2) : 0; }
static int chips(void) { const char *c = getenv("NVFAKE_CARDS"); return c && *c ? (int)(strlen(c) + 1) / 2 : 1; }
OUT int cuDeviceGetCount(int *n) { if (!begun) MISUSE("cuDeviceGetCount before cuInit"); *n = chips(); return 0; }
OUT int cuDeviceGetLuid(char *luid, unsigned *mask, int d) {
    IDXGIFactory1 *all; IDXGIAdapter1 *one; DXGI_ADAPTER_DESC1 about; int n, bad;
    if (d < FIRST || d >= FIRST + chips()) { MISUSE("a wrong device"); return 101; }
    if (!(n = card_of(d - FIRST))) return 801;
    if (CreateDXGIFactory1(&IID_IDXGIFactory1, (void **)&all) < 0) return 999;
    if (!(bad = IDXGIFactory1_EnumAdapters1(all, n - 1, &one) < 0)) { bad = IDXGIAdapter1_GetDesc1(one, &about) < 0; IDXGIAdapter1_Release(one); }
    IDXGIFactory1_Release(all); if (bad) return 999;
    memcpy(luid, &about.AdapterLuid, 8); *mask = 1; return 0;
}
#else
static int chips(void) { return 1; }
#endif
#define KNOWN(d) do { if ((d) < FIRST || (d) >= FIRST + chips()) MISUSE("a wrong device"); } while (0)
OUT int cuInit(unsigned flags) { if (flags) MISUSE("cuInit with flags"); if (is("nochip")) return 100; begun = 1; return 0; }
OUT int cuDeviceGet(int *d, int n) { if (!begun) MISUSE("cuDeviceGet before cuInit"); if (n < 0 || n >= chips()) return 101; *d = FIRST + n; return 0; }
OUT int cuDeviceGetName(char *s, int n, int d) { KNOWN(d); snprintf(s, n, "Quadro Made-Up"); return 0; }
OUT int cuDevicePrimaryCtxRetain(void **c, int d) { KNOWN(d); if (chips() > 1) NOTE("chip %d is used", d - FIRST + 1); if (d == FIRST && is("firstbroken")) return 999; __sync_add_and_fetch(&kept, 1); *c = &begun; return 0; }
OUT int cuDevicePrimaryCtxRelease(int d) { KNOWN(d); if (__sync_sub_and_fetch(&kept, 1) < 0) MISUSE("given back more often than taken"); return 0; }
OUT int cuCtxPushCurrent_v2(void *c) { if (c != &begun) MISUSE("a wrong context"); depth++; return 0; }
OUT int cuCtxPopCurrent_v2(void **c) { if (depth-- <= 0) MISUSE("a pop too many"); *c = &begun; return 0; }
OUT int cuMemAllocHost_v2(void **p, size_t n) { if (!nvfake_current()) MISUSE("cuMemAllocHost without a context"); *p = malloc(n); memset(*p, 0xEE, n); __sync_add_and_fetch(&copies, 1); return 0; }
OUT int cuMemFreeHost(void *p) { if (!nvfake_current()) MISUSE("cuMemFreeHost without a context"); free(p); __sync_sub_and_fetch(&copies, 1); return 0; }
OUT int cuMemcpy2D_v2(const char *c) {
    (void)SIZE(CUDA_MEMCPY2D, 128);
    if (!nvfake_current()) MISUSE("cuMemcpy2D without a context");
    if (U32(c, AT(CUDA_MEMCPY2D, srcMemoryType, 16)) != 2 || U32(c, AT(CUDA_MEMCPY2D, dstMemoryType, 72)) != 1) { MISUSE("cuMemcpy2D of a wrong kind"); return 1; }
    if (U64(c, 0) || U64(c, 8) || U64(c, 56) || U64(c, 64)) MISUSE("cuMemcpy2D begins somewhere else");
    const char *from = PTR(c, AT(CUDA_MEMCPY2D, srcDevice, 32)); char *to = PTR(c, AT(CUDA_MEMCPY2D, dstHost, 80));
    size_t far = U64(c, AT(CUDA_MEMCPY2D, srcPitch, 48)), gap = U64(c, AT(CUDA_MEMCPY2D, dstPitch, 104)), w = U64(c, AT(CUDA_MEMCPY2D, WidthInBytes, 112)), h = U64(c, AT(CUDA_MEMCPY2D, Height, 120));
    if (w > far || w > gap) { MISUSE("rows overlap"); return 1; }
    for (size_t y = 0; y < h; y++) memcpy(to + y * gap, from + y * far, w);
    return 0;
}
AT_END { if (kept) MISUSE("the chip was taken %d times too often", kept); if (copies) MISUSE("%d pieces of memory are left", copies); }
#endif

#if PART == 2
#define DELAY 2
typedef struct { int w, h, l, t, r, b, bits, count, output, mapped, wide, high; int seen; int64_t *times; int *state; uint8_t *shown; size_t pitch; int kind, broken; } Decoder;
typedef struct {
    int kind, count, sent; void *about; int (*header)(void *, void *), (*coded)(void *, void *), (*shown)(void *, void *);
    int known, chroma, w, h, l, t, r, b, bits, whole, darw, darh, light, number;
    int have, used[40]; struct { int index; int64_t at; int whole, top; } wait[40]; int half; int64_t half_at; int half_index; int refused;
    /* MPEG-4 and VC-1: the last picture, which only ends when something else begins. */
    uint8_t *late; size_t late_n; int64_t late_at; int late_key, tick_bits;
    /* VP9 and AV1: the size of each picture that's kept. */
    int slot_w[8], slot_h[8], series_w, series_h; struct { int small, screen, whole_moves, ids, id_bits, id_less, order, wbits, hbits, timed, tb; } s;
} Parser;
static int parsers, decoders;

static void check_context(const char *f) { if (!nvfake_current()) MISUSE("%s without a context", f); }

typedef struct { const uint8_t *d; size_t n, at; int zeros; } Bits;
static int bit(Bits *b) {
    size_t i = b->at >> 3; if (i >= b->n) return 0;
    if (!(b->at & 7)) { if (b->zeros >= 2 && b->d[i] == 3) { b->at += 8; b->zeros = 0; i++; if (i >= b->n) return 0; } b->zeros = b->d[i] ? 0 : b->zeros + 1; }
    int v = b->d[i] >> (7 - (b->at & 7)) & 1; b->at++; return v;
}
static unsigned bits(Bits *b, int n) { unsigned v = 0; while (n--) v = v << 1 | bit(b); return v; }
static unsigned ue(Bits *b) { int z = 0; while (z < 31 && !bit(b)) z++; return (1u << z) - 1 + bits(b, z); }
static int gcd(int a, int b) { while (b) { int r = a % b; a = b; b = r; } return a ? a : 1; }
static void shape(Parser *p, int sw, int sh) {
    long a = (long)(p->r - p->l) * sw, b = (long)(p->b - p->t) * sh; int g = gcd(a, b); p->darw = a / g; p->darh = b / g;
}
static void said(Parser *p, Bits *b, int hevc) {
    static const int s[17][2] = {{1,1},{1,1},{12,11},{10,11},{16,11},{40,33},{24,11},{20,11},{32,11},{80,33},{18,11},{15,11},{64,33},{160,99},{4,3},{3,2},{2,1}};
    int w = 1, h = 1; (void)hevc;
    if (bit(b)) { unsigned k = bits(b, 8); if (k == 255) { w = bits(b, 16); h = bits(b, 16); } else if (k < 17) { w = s[k][0]; h = s[k][1]; } }
    shape(p, w ? w : 1, h ? h : 1);
    if (bit(b)) bit(b);
    if (bit(b)) { bits(b, 4); if (bit(b)) { bits(b, 8); p->light = bits(b, 8); bits(b, 8); } }
}
static void h264(Parser *p, const uint8_t *d, size_t n) {
    Bits b = {d, n, 0, 0}; int profile = bits(&b, 8); bits(&b, 16); ue(&b); p->bits = 0; p->light = 0;
    if (profile == 100 || profile == 110 || profile == 122) { ue(&b); p->bits = ue(&b); ue(&b); bit(&b); if (bit(&b)) MISUSE("the made-up driver can't read this header"); }
    p->number = ue(&b) + 4; unsigned k = ue(&b); if (k == 0) ue(&b); else if (k == 1) MISUSE("the made-up driver can't read this header either");
    ue(&b); bit(&b); p->w = (ue(&b) + 1) * 16; int rows = ue(&b) + 1; p->whole = bit(&b); if (!p->whole) bit(&b); p->h = rows * 16 * (2 - p->whole);
    bit(&b); p->l = p->t = 0; p->r = p->w; p->b = p->h;
    if (bit(&b)) { int u = p->whole ? 2 : 4; p->l = 2 * ue(&b); p->r -= 2 * ue(&b); p->t = u * ue(&b); p->b -= u * ue(&b); }
    shape(p, 1, 1); if (bit(&b)) said(p, &b, 0);
}
static void hevc(Parser *p, const uint8_t *d, size_t n) {
    Bits b = {d, n, 0, 0}; bits(&b, 8); int layers = 0; { Bits c = {d, 1, 4, 0}; layers = bits(&c, 3); } (void)0;
    bits(&b, 32); bits(&b, 32); bits(&b, 24); bits(&b, 8); p->light = 0;
    if (layers) { int a[8], c[8]; for (int i = 0; i < 8; i++) { a[i] = bit(&b); c[i] = bit(&b); } for (int i = 0; i < layers; i++) { if (a[i]) { bits(&b, 32); bits(&b, 32); bits(&b, 24); } if (c[i]) bits(&b, 8); } }
    ue(&b); if (ue(&b) == 3) bit(&b); p->w = ue(&b); p->h = ue(&b); p->l = p->t = 0; p->r = p->w; p->b = p->h; p->whole = 1;
    if (bit(&b)) { p->l = 2 * ue(&b); p->r -= 2 * ue(&b); p->t = 2 * ue(&b); p->b -= 2 * ue(&b); }
    p->bits = ue(&b); shape(p, 1, 1);
}
static void mpeg4(Parser *p, const uint8_t *d, size_t n) {
    static const int s[6][2] = {{1,1},{1,1},{12,11},{10,11},{16,11},{40,33}}; Bits b = {d, n, 0, 0}; bits(&b, 9); int version = 1; if (bit(&b)) { version = bits(&b, 4); bits(&b, 3); }
    int k = bits(&b, 4), w = 1, h = 1; if (k == 15) { w = bits(&b, 8); h = bits(&b, 8); } else if (k < 6) { w = s[k][0]; h = s[k][1]; }
    if (bit(&b)) { bits(&b, 3); if (bit(&b)) { bits(&b, 32); bits(&b, 32); bits(&b, 15); } } if (bits(&b, 2)) MISUSE("MPEG-4 with shapes"); bit(&b); unsigned ticks = bits(&b, 16); bit(&b);
    for (p->tick_bits = 1; (ticks - 1) >> p->tick_bits; p->tick_bits++) {} if (bit(&b)) bits(&b, p->tick_bits); bit(&b); p->w = bits(&b, 13); bit(&b); p->h = bits(&b, 13); bit(&b); p->whole = !bit(&b); bit(&b);
    if (bits(&b, version == 1 ? 1 : 2)) MISUSE("MPEG-4 with pans or sprites, which chips can't"); p->l = p->t = 0; p->r = p->w; p->b = p->h; p->bits = p->light = 0; shape(p, w, h);
}
static void vc1(Parser *p, const uint8_t *d, size_t n) {
    Bits b = {d, n, 0, 0}; if (bits(&b, 2) != 3) MISUSE("VC-1 of another profile"); bits(&b, 14); p->w = bits(&b, 12) * 2 + 2; p->h = bits(&b, 12) * 2 + 2; bit(&b); p->whole = !bit(&b);
    p->l = p->t = 0; p->r = p->w; p->b = p->h; p->bits = p->light = 0; shape(p, 1, 1);
}
static int tell(Parser *p) {
    char f[64] = {0}; (void)SIZE(CUVIDEOFORMAT, 64);
    U32(f, AT(CUVIDEOFORMAT, codec, 0)) = p->kind; U8(f, AT(CUVIDEOFORMAT, progressive_sequence, 12)) = p->whole; U8(f, AT(CUVIDEOFORMAT, bit_depth_luma_minus8, 13)) = p->bits; U8(f, 14) = p->bits;
    U8(f, AT(CUVIDEOFORMAT, min_num_decode_surfaces, 15)) = 6; U32(f, AT(CUVIDEOFORMAT, coded_width, 16)) = (p->w + 15) / 16 * 16; U32(f, AT(CUVIDEOFORMAT, coded_height, 20)) = (p->h + 15) / 16 * 16;
    I32(f, AT(CUVIDEOFORMAT, display_area, 24)) = p->l; I32(f, 28) = p->t; I32(f, 32) = p->r; I32(f, 36) = p->b; U32(f, AT(CUVIDEOFORMAT, chroma_format, 40)) = p->chroma;
    I32(f, AT(CUVIDEOFORMAT, display_aspect_ratio, 48)) = p->darw; I32(f, 52) = p->darh; U8(f, AT(CUVIDEOFORMAT, video_signal_description, 56) + 2) = p->light;
    int n = p->header(p->about, f); p->refused = n == 0; if (n > 1) p->count = n; if (n > 40) MISUSE("%d pictures under way", n);
    NOTE("header: kind %d, %dx%d, shows %d,%d,%d,%d, %d bits: %d", p->kind, p->w, p->h, p->l, p->t, p->r, p->b, p->bits + 8, n);
    return n;
}
static void show(Parser *p) {
    int k = 0; for (int i = 1; i < p->have; i++) if (p->wait[i].at < p->wait[k].at) k = i;
    char d[24] = {0}; (void)SIZE(CUVIDPARSERDISPINFO, 24);
    I32(d, AT(CUVIDPARSERDISPINFO, picture_index, 0)) = p->wait[k].index; I32(d, AT(CUVIDPARSERDISPINFO, progressive_frame, 4)) = p->wait[k].whole; I32(d, AT(CUVIDPARSERDISPINFO, top_field_first, 8)) = p->wait[k].top; I64(d, AT(CUVIDPARSERDISPINFO, timestamp, 16)) = p->wait[k].at;
    p->used[p->wait[k].index] = 0; p->shown(p->about, d); p->wait[k] = p->wait[--p->have];
}
static void picture(Parser *p, int64_t at, int key, int whole, int top, int field, const uint8_t *d, size_t n) {
    static __thread char pic[4280]; (void)SIZE(CUVIDPICPARAMS, 4280); memset(pic, 0, sizeof pic);
    int second = field && p->half, index = p->half_index;
    if (!second) {
        while (p->have > (p->kind == 1 ? 1 : DELAY)) show(p);
        for (index = 0; index < p->count && p->used[index]; index++) {} if (index == p->count) { MISUSE("no room for another picture"); return; }
        p->used[index] = 1;
    }
    I32(pic, AT(CUVIDPICPARAMS, PicWidthInMbs, 0)) = (p->w + 15) / 16; I32(pic, AT(CUVIDPICPARAMS, FrameHeightInMbs, 4)) = (p->h + 15) / 16;
    I32(pic, AT(CUVIDPICPARAMS, CurrPicIdx, 8)) = index; I32(pic, AT(CUVIDPICPARAMS, field_pic_flag, 12)) = field; I32(pic, AT(CUVIDPICPARAMS, second_field, 20)) = second; I32(pic, AT(CUVIDPICPARAMS, intra_pic_flag, 60)) = key;
    /* A real one has no time in here. This one paints it. */
    I64(pic, 4272) = at; U32(pic, AT(CUVIDPICPARAMS, nBitstreamDataLen, 24)) = n; PTR(pic, AT(CUVIDPICPARAMS, pBitstreamData, 32)) = (void *)d;
    if (p->coded(p->about, pic) == 0) { if (p->kind < 9) MISUSE("a picture wasn't taken"); p->used[index] = 0; p->refused = 1; return; }
    p->half = field && !second; p->half_index = index; p->half_at = at;
    if (field && !second) return;
    p->wait[p->have].index = index; p->wait[p->have].at = at; p->wait[p->have].whole = whole; p->wait[p->have++].top = top;
    if (p->kind == 1) while (p->have > 1) show(p);
}
/* These come without marks: a packet has one picture to show, and perhaps some that are never shown. */
static void whole_one(Parser *p, int64_t at, int key, int shown, int w, int h, const uint8_t *d, size_t n) {
    int new = !p->known || w != p->w || h != p->h; p->w = p->r = w; p->h = p->b = h; p->whole = 1; p->darw = w; p->darh = h;
    /* Not every reader says when the size changes without a keyframe: this one does for VP9, but not for AV1. */
    if (new && (key || p->kind != 11)) { while (p->have) show(p); p->known = 1; tell(p); }
    if (!p->known) { MISUSE("a picture before the headers"); return; } if (p->refused) return;
    picture(p, at, key, 1, 1, 0, d, n); if (p->refused || !p->have) return;
    if (shown) while (p->have) show(p); else { p->used[p->wait[--p->have].index] = 0; NOTE("a hidden picture"); }
}
static void vp8(Parser *p, int64_t at, const uint8_t *d, size_t n) { int key = !(d[0] & 1); p->bits = 0; p->chroma = 1; whole_one(p, at, key, d[0] >> 4 & 1, key ? (d[6] | d[7] << 8) & 16383 : p->w, key ? (d[8] | d[9] << 8) & 16383 : p->h, d, n); }
static void vp9(Parser *p, int64_t at, const uint8_t *d, size_t n) {
    uint8_t last = d[n - 1]; int count = 1, bytes = 0; size_t size = 0; if ((last & 0xe0) == 0xc0) { count = (last & 7) + 1; bytes = (last >> 3 & 3) + 1; size = 2 + count * bytes; if (n < size || d[n - size] != last) { count = 1; size = 0; } }
    const uint8_t *f = d; for (int i = 0; i < count; i++) {
        size_t m = size ? 0 : n; for (int k = 0; size && k < bytes; k++) m |= (size_t)d[n - size + 1 + i * bytes + k] << 8 * k; if (!m) continue;
        Bits b = {f, m, 0, 0}; b.zeros = -1000000; bits(&b, 2); int profile = bit(&b); profile |= bit(&b) << 1; if (profile == 3) bit(&b);
        if (bit(&b)) { int k = bits(&b, 3); NOTE("a picture again"); whole_one(p, at, 0, 1, p->slot_w[k], p->slot_h[k], f, m); f += m; continue; }
        int key = !bit(&b), shown = bit(&b), sturdy = bit(&b), w = p->w, h = p->h, renews = 255;
        if (key) { bits(&b, 24); p->bits = 0; if (profile >= 2) p->bits = bit(&b) ? 4 : 2; int c = bits(&b, 3); p->chroma = 1; if (c != 7) { bit(&b); if (profile & 1) p->chroma = bits(&b, 2) == 0 ? 3 : 2; } else p->chroma = 3; if (c == 7 || profile & 1) bit(&b); w = bits(&b, 16) + 1; h = bits(&b, 16) + 1; }
        else { int alone = shown ? 0 : bit(&b); if (!sturdy) bits(&b, 2);
            if (alone) { bits(&b, 24); if (profile) MISUSE("the made-up driver can't read this picture"); renews = bits(&b, 8); w = bits(&b, 16) + 1; h = bits(&b, 16) + 1; }
            else { renews = bits(&b, 8); int refs[3], got = 0; for (int k = 0; k < 3; k++) { refs[k] = bits(&b, 3); bit(&b); } for (int k = 0; k < 3 && !got; k++) if ((got = bit(&b))) { w = p->slot_w[refs[k]]; h = p->slot_h[refs[k]]; } if (!got) { w = bits(&b, 16) + 1; h = bits(&b, 16) + 1; } } }
        for (int k = 0; k < 8; k++) if (renews >> k & 1) { p->slot_w[k] = w; p->slot_h[k] = h; }
        whole_one(p, at, key, shown, w, h, f, m); f += m;
    }
}
static void av1(Parser *p, int64_t at, const uint8_t *d, size_t n) {
    size_t i = 0; while (i < n) {
        int what = d[i] >> 3 & 15, more = d[i] >> 2 & 1, sized = d[i] >> 1 & 1; i += 1 + more; size_t m = n - i; if (sized) { m = 0; for (int k = 0; k < 8; k++) { int x = d[i++]; m |= (size_t)(x & 127) << 7 * k; if (x < 128) break; } }
        Bits b = {d + i, m, 0, 0}; b.zeros = -1000000; const uint8_t *f = d + i; i += m;
        if (what == 1) {
            int profile = bits(&b, 3); bit(&b); p->s.small = bit(&b); p->s.timed = 0; if (p->s.small) bits(&b, 5); else {
                if (bit(&b)) { bits(&b, 32); bits(&b, 32); if (bit(&b)) ue(&b); p->s.timed = bit(&b); if (p->s.timed) MISUSE("the made-up driver can't read this series"); }
                int waits = bit(&b), points = bits(&b, 5) + 1; for (int k = 0; k < points; k++) { bits(&b, 12); if (bits(&b, 5) > 7) bit(&b); if (waits && bit(&b)) bits(&b, 4); } }
            p->s.wbits = bits(&b, 4) + 1; p->s.hbits = bits(&b, 4) + 1; p->series_w = bits(&b, p->s.wbits) + 1; p->series_h = bits(&b, p->s.hbits) + 1; p->s.ids = p->s.small ? 0 : bit(&b); if (p->s.ids) { p->s.id_less = bits(&b, 4) + 2; p->s.id_bits = bits(&b, 3) + 1 + p->s.id_less; }
            bits(&b, 3); p->s.screen = p->s.whole_moves = 2; p->s.order = 0; if (!p->s.small) { bits(&b, 4); int o = bit(&b); if (o) bits(&b, 2); p->s.screen = bit(&b) ? 2 : bit(&b); p->s.whole_moves = !p->s.screen || bit(&b) ? 2 : bit(&b); if (o) p->s.order = bits(&b, 3) + 1; }
            bits(&b, 3); int high = bit(&b), twelve = profile == 2 && high && bit(&b), gray = profile != 1 && bit(&b); p->bits = twelve ? 4 : high ? 2 : 0; p->chroma = gray ? 0 : profile == 0 ? 1 : 3; if (bit(&b)) { bits(&b, 8); p->light = bits(&b, 8); bits(&b, 8); }
        } else if (what == 3 || what == 6) {
            int type = 0, shown = 1, sturdy = 1, w = p->series_w, h = p->series_h, renews = 255;
            if (!p->s.small) {
                if (bit(&b)) { int k = bits(&b, 3); NOTE("a picture again"); whole_one(p, at, 0, 1, p->slot_w[k], p->slot_h[k], f, m); continue; }
                type = bits(&b, 2); shown = bit(&b); if (!shown) bit(&b); sturdy = type == 3 || (type == 0 && shown) || bit(&b); }
            bit(&b); int screen = p->s.screen == 2 ? bit(&b) : p->s.screen; if (screen && p->s.whole_moves == 2) bit(&b); if (p->s.ids) bits(&b, p->s.id_bits);
            int other = type == 3 ? 1 : p->s.small ? 0 : bit(&b); bits(&b, p->s.order); if (!(type == 0 || type == 2 || sturdy)) bits(&b, 3);
            if (!(type == 3 || (type == 0 && shown))) renews = bits(&b, 8);
            if ((type & 1 || renews != 255) && sturdy && p->s.order) for (int k = 0; k < 8; k++) if (bit(&b)) bits(&b, p->s.order);
            int got = 0; if (type & 1) { int brief = p->s.order ? bit(&b) : 0, refs[7]; if (brief) MISUSE("the made-up driver can't read this picture"); for (int k = 0; k < 7; k++) { refs[k] = bits(&b, 3); if (p->s.ids) bits(&b, p->s.id_less); } if (other && !sturdy) for (int k = 0; k < 7 && !got; k++) if ((got = bit(&b))) { w = p->slot_w[refs[k]]; h = p->slot_h[refs[k]]; } }
            if (other && !got) { w = bits(&b, p->s.wbits) + 1; h = bits(&b, p->s.hbits) + 1; }
            for (int k = 0; k < 8; k++) if (renews >> k & 1) { p->slot_w[k] = w; p->slot_h[k] = h; }
            whole_one(p, at, type == 0, shown, w, h, f, m);
        }
    }
}
/* The picture before this ends here. */
static void late(Parser *p) { if (!p->late) return; if (p->known && !p->refused) picture(p, p->late_at, p->late_key, p->whole, 1, 0, p->late, p->late_n); free(p->late); p->late = NULL; }
/* MPEG-4 and VC-1. */
static void marked(Parser *p, int64_t at, const uint8_t *d, size_t n) {
    int pictures = 0, key = 0, new = 0; size_t i = 0; late(p); Parser was = *p;
    while (i + 4 <= n) {
        if (d[i] || d[i + 1] || d[i + 2] != 1) { i++; continue; }
        size_t e = i + 3; while (e < n && !(e + 3 <= n && !d[e] && !d[e + 1] && d[e + 2] == 1)) e++;
        const uint8_t *s = d + i + 3; size_t m = e - i - 3; i = e;
        if (p->kind == 2 && s[0] >= 0x20 && s[0] <= 0x2f) { mpeg4(p, s + 1, m - 1); new = 1; }
        if (p->kind == 2 && s[0] == 0xb6) { pictures++; key = s[1] >> 6 == 0; Bits b = {s + 1, m - 1, 2, 0}; while (bit(&b)) {} bit(&b); bits(&b, p->tick_bits); bit(&b); if (!bit(&b)) MISUSE("a picture with nothing in it"); }
        if (p->kind == 3 && s[0] == 15) { vc1(p, s + 1, m - 1); new = 1; }
        if (p->kind == 3 && s[0] == 13) { pictures++; key = 0; }
    }
    p->chroma = 1; if (pictures != 1) MISUSE("a packet with %d pictures", pictures);
    if (new && (!was.known || was.w != p->w || was.h != p->h)) { while (p->have) show(p); p->known = 1; tell(p); }
    if (!p->known) { MISUSE("a picture before the headers"); return; }
    p->late = malloc(n); memcpy(p->late, d, n); p->late_n = n; p->late_at = at; p->late_key = key;
}
OUT int cuvidCreateVideoParser(void **out, const char *w) {
    (void)SIZE(CUVIDPARSERPARAMS, 136); Parser *p = calloc(1, sizeof *p);
    p->kind = U32(w, AT(CUVIDPARSERPARAMS, CodecType, 0)); p->count = U32(w, AT(CUVIDPARSERPARAMS, ulMaxNumDecodeSurfaces, 4)); p->about = PTR(w, AT(CUVIDPARSERPARAMS, pUserData, 40));
    p->header = PTR(w, AT(CUVIDPARSERPARAMS, pfnSequenceCallback, 48)); p->coded = PTR(w, AT(CUVIDPARSERPARAMS, pfnDecodePicture, 56)); p->shown = PTR(w, AT(CUVIDPARSERPARAMS, pfnDisplayPicture, 64));
    if (U32(w, AT(CUVIDPARSERPARAMS, ulClockRate, 8)) != 90000 || U32(w, AT(CUVIDPARSERPARAMS, ulErrorThreshold, 12)) != 100 || U32(w, AT(CUVIDPARSERPARAMS, ulMaxDisplayDelay, 16)) != 0) MISUSE("other settings for the reader than expected");
    for (int i = 72; i < 136; i += 8) if (U64(w, i)) MISUSE("something is set in the reader's settings that's reserved");
    p->chroma = 1; parsers++; *out = p; return 0;
}
OUT int cuvidDestroyVideoParser(Parser *p) { parsers--; free(p->late); free(p); return 0; }
OUT int cuvidParseVideoData(Parser *p, const char *k) {
    (void)SIZE(CUVIDSOURCEDATAPACKET, 32); check_context("cuvidParseVideoData");
    unsigned long how = U64(k, 0); size_t n = U64(k, AT(CUVIDSOURCEDATAPACKET, payload_size, 8)); const uint8_t *d = PTR(k, AT(CUVIDSOURCEDATAPACKET, payload, 16)); int64_t at = I64(k, AT(CUVIDSOURCEDATAPACKET, timestamp, 24));
    if (how & 1) { if (n) MISUSE("data at the end"); late(p); while (p->have) show(p); p->shown(p->about, NULL); p->known = 0; return 0; }
    int loose = p->kind == 2 || p->kind == 3 || p->kind >= 9; if (how != (loose ? 2 : 10)) MISUSE("a packet with flags %lu", how);
    if (loose) { if (!n) { MISUSE("an empty packet"); return 0; } if (p->kind < 9) marked(p, at, d, n); else if (p->kind == 9) vp8(p, at, d, n); else if (p->kind == 10) vp9(p, at, d, n); else av1(p, at, d, n); return 0; }
    int pictures = 0, key = 0, whole = p->whole, top = 1, field = 0, repeat = 0; size_t i = 0;
    while (i + 4 <= n) {
        if (d[i] || d[i + 1] || d[i + 2] != 1) { i++; continue; }
        size_t e = i + 3; while (e < n && !(e + 3 <= n && !d[e] && !d[e + 1] && d[e + 2] == 1)) e++;
        const uint8_t *s = d + i + 3; size_t m = e - i - 3; Parser was = *p; int head = 0;
        if (p->kind == 1) {
            if (s[0] == 179 && m > 8) { p->w = s[1] << 4 | s[2] >> 4; p->h = (s[2] & 15) << 8 | s[3]; p->l = p->t = 0; p->r = p->w; p->b = p->h; int a = s[4] >> 4; p->darw = a == 3 ? 16 : a == 2 ? 4 : p->w; p->darh = a == 3 ? 9 : a == 2 ? 3 : p->h; p->whole = 1; head = 1; }
            else if (s[0] == 181 && s[1] >> 4 == 1) { p->whole = s[2] >> 3 & 1; head = 1; }
            else if (s[0] == 0) { pictures++; key = (s[2] >> 3 & 7) == 1; }
            else if (s[0] == 181 && s[1] >> 4 == 8 && m > 5) { field = (s[3] & 3) != 3; top = s[4] >> 7; repeat = s[4] >> 1 & 1; whole = s[5] >> 7; }
        } else if (p->kind == 4) {
            int t = s[0] & 31; if (t == 7) { h264(p, s + 1, m - 1); head = 1; whole = p->whole; }
            if ((t == 1 || t == 5) && s[1] & 128) { pictures++; key = t == 5; if (!p->whole) { Bits b = {s + 1, m - 1, 0, 0}; ue(&b); ue(&b); ue(&b); bits(&b, p->number); field = bit(&b); whole = 0; } }
        } else { int t = s[0] >> 1 & 63; if (t == 33) { hevc(p, s + 2, m - 2); head = 1; } if (t < 32 && s[2] & 128) { pictures++; key = t >= 16; } whole = 1; }
        if (head) { int same = was.w == p->w && was.h == p->h && was.r == p->r && was.b == p->b && was.bits == p->bits && was.darw == p->darw && was.known; if (!same && p->kind != 1) { while (p->have) show(p); p->known = 1; tell(p); } }
        i = e;
        /* MPEG-2's header comes in two parts, so it's told with the first picture. */
        if (p->kind == 1 && s[0] == 0 && p->w && !p->known) { p->known = 1; tell(p); }
    }
    (void)repeat;
    if (pictures != 1) MISUSE("a packet with %d pictures", pictures);
    if (!p->known) { MISUSE("a picture before the headers"); return 0; }
    if (p->refused) return 0;
    picture(p, at, key, whole, top, field, d, n); return 0;
}
OUT int cuvidGetDecoderCaps(char *c) {
    (void)SIZE(CUVIDDECODECAPS, 88); check_context("cuvidGetDecoderCaps");
    int kind = U32(c, 0), chroma = U32(c, AT(CUVIDDECODECAPS, eChromaFormat, 4)), more = U32(c, AT(CUVIDDECODECAPS, nBitDepthMinus8, 8));
    int yes = chroma == 1 && ((kind == 1 && !more && !is("nompeg2")) || (kind == 4 && !more) || (kind == 8 && more <= 4) || (!is("older") && (((kind == 2 || kind == 3 || kind == 9) && !more) || (kind == 10 && more <= 4) || (kind == 11 && more <= 2)))) && !(more && is("eight")), most = is("small") ? 1000 : 4096;
    U8(c, AT(CUVIDDECODECAPS, bIsSupported, 24)) = yes; U16(c, AT(CUVIDDECODECAPS, nOutputFormatMask, 26)) = yes ? (more ? 3 : 1) : 0;
    U32(c, AT(CUVIDDECODECAPS, nMaxWidth, 28)) = most; U32(c, AT(CUVIDDECODECAPS, nMaxHeight, 32)) = most; U32(c, AT(CUVIDDECODECAPS, nMaxMBCount, 36)) = most * most / 256;
    U16(c, AT(CUVIDDECODECAPS, nMinWidth, 40)) = kind >= 10 ? 128 : 48; U16(c, AT(CUVIDDECODECAPS, nMinHeight, 42)) = kind >= 10 ? 128 : 16; return 0;
}
OUT int cuvidCreateDecoder(Decoder **out, const char *w) {
    (void)SIZE(CUVIDDECODECREATEINFO, 176); check_context("cuvidCreateDecoder"); if (is("nomemory")) return 2; Decoder *d = calloc(1, sizeof *d);
#define W(f, at) U64(w, AT(CUVIDDECODECREATEINFO, f, at))
    d->w = W(ulWidth, 0); d->h = W(ulHeight, 8); d->count = W(ulNumDecodeSurfaces, 16); d->kind = U32(w, AT(CUVIDDECODECREATEINFO, CodecType, 24)); d->bits = W(bitDepthMinus8, 40); d->output = U32(w, AT(CUVIDDECODECREATEINFO, OutputFormat, 88));
    int a = AT(CUVIDDECODECREATEINFO, display_area, 80); d->l = U16(w, a); d->t = U16(w, a + 2); d->r = U16(w, a + 4); d->b = U16(w, a + 6); d->wide = W(ulTargetWidth, 96); d->high = W(ulTargetHeight, 104);
    if (d->r - d->l != d->wide || d->b - d->t != d->high) MISUSE("the picture would be stretched: %d,%d,%d,%d to %dx%d", d->l, d->t, d->r, d->b, d->wide, d->high);
    if (d->r > d->w || d->b > d->h || d->wide & 1 || d->high & 1 || d->wide <= 0 || d->high <= 0) MISUSE("a wrong area");
    if (d->count < 6 || d->count > 32 || W(ulNumOutputSurfaces, 112) != 1 || W(ulMaxWidth, 56) != (unsigned)d->w || W(ulMaxHeight, 64) != (unsigned)d->h) MISUSE("a wrong number or size");
    if (W(ulCreationFlags, 32) != 4 || U32(w, AT(CUVIDDECODECREATEINFO, ChromaFormat, 28)) != 1 || U32(w, AT(CUVIDDECODECREATEINFO, DeinterlaceMode, 92)) != 0 || U64(w, AT(CUVIDDECODECREATEINFO, target_rect, 128)) || U64(w, 72) || U64(w, 48)) MISUSE("other settings for the decoder than expected");
    if (d->output && !d->bits) MISUSE("16 bits from 8, which this chip can't");
    d->pitch = (d->wide * (d->output ? 2 : 1) + 255) / 256 * 256; d->times = calloc(d->count, 8); d->state = calloc(d->count, 4); d->shown = malloc(d->pitch * d->high * 3 / 2);
    decoders++; *out = d; return 0;
}
OUT int cuvidDestroyDecoder(Decoder *d) { check_context("cuvidDestroyDecoder"); if (d->mapped) MISUSE("a decoder ends while its picture is looked at"); NOTE("decoder: %d pictures", d->seen); free(d->times); free(d->state); free(d->shown); free(d); decoders--; return 0; }
OUT int cuvidDecodePicture(Decoder *d, const char *p) {
    check_context("cuvidDecodePicture"); int i = I32(p, 8); if (i < 0 || i >= d->count) { MISUSE("picture %d of %d", i, d->count); return 1; }
    if (!U32(p, 24) || !PTR(p, 32)) MISUSE("a picture without data"); if (is("dies") && d->seen >= 25) { NOTE("refuses to decode"); return 999; }
    if (I32(p, 0) != (d->w + 15) / 16) MISUSE("a picture of another size than the decoder's");
    d->times[i] = I64(p, 4272); if (!I32(p, 20)) d->seen++; d->state[i] = is("damage") && d->seen % 10 == 0 ? 8 : 2; return 0;
}
OUT int cuvidGetDecodeStatus(Decoder *d, int i, char *s) { (void)SIZE(CUVIDGETDECODESTATUS, 192); check_context("cuvidGetDecodeStatus"); U32(s, 0) = d->state[i]; return 0; }
/* The brightness of a dot at x, y is 16 + (x + 2 y + time / 100) % 200, and its colours are 16 + (x / 2 + time / 100) % 200 and 16 + (y / 2 + time / 100) % 200. */
static void put(uint8_t *to, size_t x, int v, int deep) { if (deep) { to[2 * x] = (v & 3) << 6; to[2 * x + 1] = v; } else to[x] = v; }
OUT int cuvidMapVideoFrame64(Decoder *d, int i, uint64_t *at, unsigned *pitch, const char *how) {
    (void)SIZE(CUVIDPROCPARAMS, 264); check_context("cuvidMapVideoFrame"); if (d->mapped) { MISUSE("two pictures at once"); return 1; } if (i < 0 || i >= d->count) { MISUSE("a wrong picture"); return 1; } if (is("blind") && d->seen >= 25) { NOTE("refuses to show"); return 999; }
    for (int k = 16; k < 264; k += 8) if (U64(how, k)) MISUSE("something is set for a picture at %d", k);
    int64_t n = d->times[i] / 100; if (n < 0) n = 0; memset(d->shown, 0xAA, d->pitch * d->high * 3 / 2);
    for (int y = 0; y < d->high; y++) for (int x = 0; x < d->wide; x++) put(d->shown + y * d->pitch, x, 16 + (x + 2 * y + n) % 200, d->output);
    for (int y = 0; y < d->high / 2; y++) for (int x = 0; x < d->wide / 2; x++) { uint8_t *r = d->shown + (d->high + y) * d->pitch; put(r, 2 * x, 16 + (x + n) % 200, d->output); put(r, 2 * x + 1, 16 + (y + n) % 200, d->output); }
    d->mapped = 1; *at = (uint64_t)(uintptr_t)d->shown; *pitch = d->pitch; return 0;
}
OUT int cuvidUnmapVideoFrame64(Decoder *d, uint64_t at) { check_context("cuvidUnmapVideoFrame"); if (!d->mapped || at != (uint64_t)(uintptr_t)d->shown) MISUSE("a wrong picture is given back"); d->mapped = 0; memset(d->shown, 0x55, d->pitch * d->high * 3 / 2); return 0; }
AT_END { if (parsers || decoders) MISUSE("%d readers and %d decoders are left", parsers, decoders); }
#endif

#if PART == 3
typedef struct { uint32_t a; uint16_t b, c; uint8_t d[8]; } Id;
static const Id H264 = {0x6bc82762, 0x4e63, 0x4ca4, {0xaa, 0x85, 0x1e, 0x50, 0xf3, 0x21, 0xf6, 0xbf}}, AV1 = {0x0a352289, 0x0aa7, 0x4759, {0x86, 0x2d, 0x5d, 0x15, 0xcd, 0x16, 0xd2, 0x54}}, HEVC = {0x790cdc88, 0x4522, 0x4d7b, {0x94, 0x25, 0xbd, 0xa9, 0x97, 0x5f, 0x76, 0x03}};
static const Id HIGH = {0xe7cbc309, 0x4f7a, 0x4b89, {0xaf, 0x2a, 0xd5, 0x37, 0xc9, 0x2b, 0xe3, 0x10}}, MAIN = {0xb514c39a, 0xb55b, 0x40fa, {0x87, 0x8f, 0xf1, 0x25, 0x3b, 0x4d, 0xfd, 0xec}};
static const Id AV1_MAIN = {0x5f2a39f5, 0xf14e, 0x4f95, {0x9a, 0x9e, 0xb7, 0x6d, 0x56, 0x8f, 0xcf, 0x97}};
static const Id P4 = {0x90a7b826, 0xdf06, 0x4862, {0xb9, 0xd2, 0xcd, 0x6d, 0x73, 0xa0, 0x86, 0x81}};
static int same(const void *a, const Id *b) { return !memcmp(a, b, 16); }
typedef struct { uint8_t *d; size_t pitch; int open, busy; } In;
typedef struct { uint8_t *d; size_t n; int state, type, open; int64_t at; } Out; /* state: 0 empty, 1 waits for others, 2 done */
typedef struct {
    int ready, newer, av1, hevc, w, h, gop, between, repeat, sarw, sarh, prim, trc, mat, rate, since, frame, poc, idr, first, ins, outs; long count;
    struct { uint8_t *pic; int64_t at; int key; } held[4]; int have; Out *line[16]; int lined;
} Session;
static int sessions; static char mistake[200];
#define WRONG(code, ...) do { snprintf(mistake, sizeof mistake, __VA_ARGS__); NOTE("refused: %s", mistake); return code; } while (0)
static int check_context(const char *f) { if (!nvfake_current()) MISUSE("%s without a context", f); return 0; }
#define V1(s) (11u | 1u << 24 | (s) << 16 | 7u << 28)
#define V2(s) (V1(s) | 1u << 31)
/* The same for a session of version 12.0. */
#define N1(s) (12u | (s) << 16 | 7u << 28)
#define N2(s) (N1(s) | 1u << 31)
#define VERSION(old, new) (s->newer ? (new) : (old))

static uint32_t last_list;
static int open_session(const char *w, void **out) {
    (void)SIZE(NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS, 1552); check_context("OpenEncodeSessionEx"); *out = NULL;
    int newer = U32(w, 0) == N1(1); if (!is("anylist") && last_list != (newer ? N1(2) : V1(2))) { NOTE("refused: the list was last asked for with another version"); return 15; } if (!newer && U32(w, 0) != V1(1)) { MISUSE("version of the session %x", U32(w, 0)); return 15; }
    if (U32(w, AT(NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS, deviceType, 4)) != 1 || !PTR(w, AT(NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS, device, 8)) || U32(w, AT(NV_ENC_OPEN_ENCODE_SESSION_EX_PARAMS, apiVersion, 24)) != (newer ? 12 : 16777227)) { MISUSE("a wrong device or version"); return 4; }
    Session *s = calloc(1, sizeof *s); s->newer = newer; sessions++; *out = s; if (is("nosession")) return 10; return 0;
}
static int guid_count(Session *s, uint32_t *n) { *n = is("noencoder") ? 0 : 2 + (s->newer && is("newchip")); return 0; }
static int guids(Session *s, Id *all, uint32_t room, uint32_t *n) { if (room < 2) return 12; all[0] = HEVC; all[1] = H264; *n = 2; if (s->newer && is("newchip")) { if (room < 3) return 12; all[2] = AV1; *n = 3; } return 0; }
static int caps(Session *s, Id kind, const char *ask, int *v) {
    (void)SIZE(NV_ENC_CAPS_PARAM, 256); if (U32(ask, 0) != VERSION(V1(1), N1(1))) { MISUSE("version of the question"); return 15; } if (!same(&kind, &H264) && !same(&kind, &HEVC) && !(s->newer && same(&kind, &AV1))) MISUSE("asks about something unknown");
    switch (U32(ask, AT(NV_ENC_CAPS_PARAM, capsToQuery, 4))) { case 0: *v = same(&kind, &HEVC) || is("nob") ? 0 : 4; break; case 16: case 17: *v = is("small") ? 1000 : 4096; break; default: MISUSE("asks something else"); } return 0;
}
static int preset(Session *s, Id kind, Id which, uint32_t tuning, char *p) {
    (void)SIZE(NV_ENC_PRESET_CONFIG, 5128); (void)SIZE(NV_ENC_CONFIG, 3584); if (!same(&kind, &H264) && !same(&kind, &HEVC) && !(s->newer && same(&kind, &AV1))) MISUSE("settings for something unknown"); if (!same(&which, &P4) || tuning != 1) MISUSE("a wrong preset");
    if (U32(p, 0) != VERSION(V2(4), N2(4)) || U32(p, 8) != VERSION(V2(7), N2(8))) { MISUSE("versions of the preset %x %x", U32(p, 0), U32(p, 8)); return 15; }
    char *c = p + AT(NV_ENC_PRESET_CONFIG, presetCfg, 8), *r = c + AT(NV_ENC_CONFIG, rcParams, 40); U32(c, AT(NV_ENC_CONFIG, gopLength, 20)) = 250; U32(c, AT(NV_ENC_CONFIG, frameIntervalP, 24)) = 1; U32(c, AT(NV_ENC_CONFIG, frameFieldMode, 32)) = 1;
    /* Some that have to be switched off again. */
    U32(r, 36) = 1 << 5; U16(r, AT(NV_ENC_RC_PARAMS, lookaheadDepth, 90)) = 16; char *o = c + AT(NV_ENC_CONFIG, encodeCodecConfig, 168); if (same(&kind, &AV1)) U32(o, 16) = 1 << 4 | 1 << 8 | 1 << 9; else if (same(&kind, &H264)) U32(o, 0) = 1 << 6; else U32(o, 16) = 1 << 4 | 1 << 9; return 0;
}
static int initialize(Session *s, const char *i) {
    (void)SIZE(NV_ENC_INITIALIZE_PARAMS, 1808); check_context("InitializeEncoder"); if (U32(i, 0) != VERSION(V2(5), N2(5))) { MISUSE("version of the settings"); return 15; }
#define I(f, at) U32(i, AT(NV_ENC_INITIALIZE_PARAMS, f, at))
    const char *kind = i + AT(NV_ENC_INITIALIZE_PARAMS, encodeGUID, 4), *c = PTR(i, AT(NV_ENC_INITIALIZE_PARAMS, encodeConfig, 88)); s->hevc = same(kind, &HEVC); s->av1 = same(kind, &AV1); if (!s->hevc && !(s->av1 && s->newer) && !same(kind, &H264)) MISUSE("encodes something unknown");
    if (!same(i + AT(NV_ENC_INITIALIZE_PARAMS, presetGUID, 20), &P4) || I(tuningInfo, 136) != 1 || I(enablePTD, 64) != 1 || I(enableEncodeAsync, 60) || I(frameRateDen, 56) != 1) MISUSE("other settings than expected");
    s->w = I(encodeWidth, 36); s->h = I(encodeHeight, 40); s->rate = I(frameRateNum, 52); if (I(maxEncodeWidth, 96) != (unsigned)s->w || I(maxEncodeHeight, 100) != (unsigned)s->h) MISUSE("a wrong most size");
    if (!c || U32(c, 0) != VERSION(V2(7), N2(8))) { MISUSE("version of the configuration"); return 15; }
    if (!same(c + AT(NV_ENC_CONFIG, profileGUID, 4), s->av1 ? &AV1_MAIN : s->hevc ? &MAIN : &HIGH)) MISUSE("a wrong profile");
    const char *r = c + AT(NV_ENC_CONFIG, rcParams, 40), *o = c + AT(NV_ENC_CONFIG, encodeCodecConfig, 168); s->gop = U32(c, 20); s->between = U32(c, 24) - 1;
    if (U32(c, 32) != 1 || U32(r, AT(NV_ENC_RC_PARAMS, rateControlMode, 4)) != 1 || !(U32(r, 36) & 8) || U32(r, 36) & 32 || U16(r, 90)) MISUSE("another control of the bitrate than expected");
    unsigned a = U32(r, AT(NV_ENC_RC_PARAMS, averageBitRate, 20)), m = U32(r, AT(NV_ENC_RC_PARAMS, maxBitRate, 24)), v = U32(r, AT(NV_ENC_RC_PARAMS, vbvBufferSize, 28)); if ((s->av1 ? m != 0 : m < a) || v < a || !a) MISUSE("bitrates %u %u %u", a, m, v);
    const char *u; if (s->av1) {
        if (U32(o, 16) != (1 << 5 | 1 << 7)) MISUSE("bits of AV1 %x", U32(o, 16)); if (U32(o, AT12(NV_ENC_CONFIG_AV1, idrPeriod, 20)) != (unsigned)s->gop) MISUSE("another idrPeriod"); if (s->between) MISUSE("reordering for AV1"); s->repeat = 1;
        if (AT12(NV_ENC_CONFIG_AV1, colorPrimaries, 68) != 44 + 24 || AT12(NV_ENC_CONFIG_AV1, transferCharacteristics, 72) != 44 + 28 || AT12(NV_ENC_CONFIG_AV1, matrixCoefficients, 76) != 44 + 32 || U32(o, AT12(NV_ENC_CONFIG_AV1, colorRange, 80))) MISUSE("other colours for AV1"); u = o + 44;
    } else if (s->hevc) { if (U32(o, 16) != (1 << 9 | 1 << 7)) MISUSE("bits of HEVC %x", U32(o, 16)); if (U32(o, AT(NV_ENC_CONFIG_HEVC, idrPeriod, 20)) != (unsigned)s->gop) MISUSE("another idrPeriod"); u = o + AT(NV_ENC_CONFIG_HEVC, hevcVUIParameters, 64); s->repeat = 1; if (s->between) MISUSE("reordering that this chip can't"); }
    else { if (U32(o, 0) != 1 << 12) MISUSE("bits of H.264 %x", U32(o, 0)); if (U32(o, AT(NV_ENC_CONFIG_H264, idrPeriod, 8)) != (unsigned)s->gop) MISUSE("another idrPeriod"); u = o + AT(NV_ENC_CONFIG_H264, h264VUIParameters, 72); s->repeat = 1; }
    if (s->av1) { for (int k = 0; k < 24; k += 4) if (U32(u, k)) MISUSE("something is set for AV1 at %d", 44 + k); }
    else if (U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, videoSignalTypePresentFlag, 8)) != 1 || U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, colourDescriptionPresentFlag, 20)) != 1 || U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, videoFullRangeFlag, 16))) MISUSE("no colours");
    s->prim = U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, colourPrimaries, 24)); s->trc = U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, transferCharacteristics, 28)); s->mat = U32(u, AT(NV_ENC_CONFIG_H264_VUI_PARAMETERS, colourMatrix, 32));
    long x = (long)I(darWidth, 44) * s->h, y = (long)I(darHeight, 48) * s->w; if (!x || !y) { MISUSE("no shape"); x = y = 1; } long p = x, q = y; while (q) { long t = p % q; p = q; q = t; } s->sarw = x / p; s->sarh = y / p;
    if (s->w > (is("small") ? 1000 : 4096)) WRONG(8, "too wide");
    s->ready = 1; NOTE("encoder: %s, %dx%d, dots %d:%d, %u bits, every %d, %d between, %d a second", s->av1 ? "AV1" : s->hevc ? "HEVC" : "H.264", s->w, s->h, s->sarw, s->sarh, a, s->gop, s->between, s->rate); return 0;
}
static int new_in(Session *s, char *p) {
    (void)SIZE(NV_ENC_CREATE_INPUT_BUFFER, 776); if (!s->ready) MISUSE("a buffer before the settings"); if (U32(p, 0) != VERSION(V1(1), N1(1))) { MISUSE("version of a place"); return 15; } if ((int)U32(p, 4) != s->w || (int)U32(p, 8) != s->h || U32(p, AT(NV_ENC_CREATE_INPUT_BUFFER, bufferFmt, 16)) != 1) MISUSE("a place of another kind");
    In *b = calloc(1, sizeof *b); b->pitch = (s->w + 63) / 64 * 64 + 64; b->d = malloc(b->pitch * s->h * 3 / 2); memset(b->d, 0x99, b->pitch * s->h * 3 / 2); s->ins++; PTR(p, AT(NV_ENC_CREATE_INPUT_BUFFER, inputBuffer, 24)) = b; return 0;
}
static int end_in(Session *s, In *b) { if (b->open) MISUSE("a place ends while it's open"); free(b->d); free(b); s->ins--; return 0; }
static int new_out(Session *s, char *p) { (void)SIZE(NV_ENC_CREATE_BITSTREAM_BUFFER, 776); if (U32(p, 0) != VERSION(V1(1), N1(1))) { MISUSE("version of an output"); return 15; } for (int i = 4; i < 776; i += 4) if (U32(p, i) && i != 8 && i != 4) MISUSE("something is set for an output at %d", i); PTR(p, AT(NV_ENC_CREATE_BITSTREAM_BUFFER, bitstreamBuffer, 16)) = calloc(1, sizeof(Out)); s->outs++; return 0; }
static int end_out(Session *s, Out *o) { if (o->open) MISUSE("an output ends while it's open"); free(o->d); free(o); s->outs--; return 0; }
static int lock_in(Session *s, char *p) { (void)s; (void)SIZE(NV_ENC_LOCK_INPUT_BUFFER, 1544); if (U32(p, 0) != VERSION(V1(1), N1(1))) { MISUSE("version of an open place"); return 15; } In *b = PTR(p, AT(NV_ENC_LOCK_INPUT_BUFFER, inputBuffer, 8)); if (b->open) MISUSE("a place is opened twice"); b->open = 1; PTR(p, AT(NV_ENC_LOCK_INPUT_BUFFER, bufferDataPtr, 16)) = b->d; U32(p, AT(NV_ENC_LOCK_INPUT_BUFFER, pitch, 24)) = b->pitch; return 0; }
static int unlock_in(Session *s, In *b) { (void)s; if (!b->open) MISUSE("a place is closed twice"); b->open = 0; return 0; }

typedef struct { uint8_t *d; size_t n, room; int zeros, held, left; } Pen;
static void byte(Pen *p, int v) { if (p->n + 4 > p->room) p->d = realloc(p->d, p->room = p->room * 2 + 4096); if (p->zeros >= 2 && v <= 3) { p->d[p->n++] = 3; p->zeros = 0; } p->d[p->n++] = v; p->zeros = v ? 0 : p->zeros + 1; }
static void w(Pen *p, unsigned v, int n) { while (n--) { p->held = p->held << 1 | (v >> n & 1); if (++p->left == 8) { byte(p, p->held); p->held = p->left = 0; } } }
static void wue(Pen *p, unsigned v) { int n = 0; while ((v + 1) >> (n + 1)) n++; w(p, 0, n); w(p, v + 1, n + 1); }
static void mark(Pen *p, int head) { if (p->n + 8 > p->room) p->d = realloc(p->d, p->room = p->room * 2 + 4096); memcpy(p->d + p->n, "\0\0\0\1", 4); p->n += 4; p->zeros = 0; byte(p, head); }
static void stop(Pen *p) { w(p, 1, 1); while (p->left) w(p, 0, 1); }
static void write_out(Session *s, Out *o, uint8_t *pic, int64_t at, int type, int poc) {
    Pen p = {0}; int cols = (s->w + 15) / 16, rows = (s->h + 15) / 16; if (is("slow")) usleep(5000);
    /* Only the mark for a new picture, and what kind it is. */
    if (s->av1) { byte(&p, 0x12); byte(&p, 0); byte(&p, 0x7a); byte(&p, 1); byte(&p, type); }
    else if (s->hevc) { mark(&p, 64); byte(&p, 1); byte(&p, type); }
    else {
        if (type == 3) {
            mark(&p, 0x67); w(&p, 100, 8); w(&p, 0, 8); w(&p, 51, 8); wue(&p, 0); wue(&p, 1); wue(&p, 0); wue(&p, 0); w(&p, 0, 2); wue(&p, 4); wue(&p, 0); wue(&p, 4); wue(&p, 2); w(&p, 0, 1); wue(&p, cols - 1); wue(&p, rows - 1); w(&p, 1, 1); w(&p, 1, 1);
            int cr = cols * 16 - s->w, cb = rows * 16 - s->h; w(&p, cr || cb, 1); if (cr || cb) { wue(&p, 0); wue(&p, cr / 2); wue(&p, 0); wue(&p, cb / 2); }
            w(&p, 1, 1); w(&p, 1, 1); w(&p, 255, 8); w(&p, s->sarw, 16); w(&p, s->sarh, 16); w(&p, 0, 1); w(&p, 1, 1); w(&p, 5, 3); w(&p, 0, 1); w(&p, 1, 1); w(&p, s->prim, 8); w(&p, s->trc, 8); w(&p, s->mat, 8); w(&p, 0, 1); w(&p, 0, 1); w(&p, 0, 1); w(&p, 0, 1); w(&p, 0, 1);
            w(&p, 1, 1); w(&p, 1, 1); wue(&p, 0); wue(&p, 0); wue(&p, 16); wue(&p, 16); wue(&p, s->between ? 1 : 0); wue(&p, 2); stop(&p);
            mark(&p, 0x68); wue(&p, 0); wue(&p, 0); w(&p, 0, 2); wue(&p, 0); wue(&p, 0); wue(&p, 0); w(&p, 0, 3); wue(&p, 0); wue(&p, 0); wue(&p, 0); w(&p, 1, 1); w(&p, 0, 2); stop(&p);
            s->frame = 0; s->idr++;
        }
        int ref = type != 1; mark(&p, type == 3 ? 0x65 : ref ? 0x61 : 0x01); wue(&p, 0); wue(&p, 7); wue(&p, 0); w(&p, s->frame & 255, 8); if (type == 3) wue(&p, s->idr & 1); w(&p, poc * 2 & 255, 8);
        if (type == 3) w(&p, 0, 2); else if (ref) w(&p, 0, 1);
        wue(&p, 0); wue(&p, 1); if (ref) s->frame++;
        size_t base = s->w * s->h;
        for (int my = 0; my < rows; my++) for (int mx = 0; mx < cols; mx++) {
            wue(&p, 25); while (p.left) w(&p, 0, 1);
#define CLIP(v, m) ((v) < (m) ? (v) : (m) - 1)
            for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++) byte(&p, pic[CLIP(my * 16 + y, s->h) * s->w + CLIP(mx * 16 + x, s->w)]);
            for (int c = 0; c < 2; c++) for (int y = 0; y < 8; y++) for (int x = 0; x < 8; x++) byte(&p, pic[base + CLIP(my * 8 + y, s->h / 2) * s->w + CLIP(mx * 8 + x, s->w / 2) * 2 + c]);
        }
        stop(&p);
    }
    free(o->d); o->d = p.d; o->n = p.n; o->state = 2; o->type = type; o->at = at;
}
static void drain(Session *s, int all) {
    /* The last one held goes first, unless it's alone, and those before it are shown earlier. */
    while (s->have && (all || s->have > s->between || s->held[s->have - 1].key)) {
        int k = s->have - 1, key = s->held[k].key;
        /* Nothing before a keyframe may need it. */
        if (key && k > 0) { int keep = s->have; s->have = k; __typeof__(s->held[0]) last = s->held[k]; drain(s, 1); (void)keep; s->held[0] = last; s->have = 1; continue; }
        if (key) s->poc = 0; int base = s->poc;
        for (int i = -1; i < k; i++) { int j = i < 0 ? k : i; Out *o = s->line[0]; memmove(s->line, s->line + 1, --s->lined * sizeof *s->line); write_out(s, o, s->held[j].pic, s->held[j].at, key ? 3 : i < 0 ? 0 : 1, base + j); free(s->held[j].pic); }
        s->poc = base + s->have; s->have = 0;
    }
}
static int encode(Session *s, const char *p) {
    (void)SIZES(NV_ENC_PIC_PARAMS, 3344, 3360); check_context("EncodePicture"); if (U32(p, 0) != VERSION(V2(4), N2(6))) { MISUSE("version of a picture"); return 15; }
#define P(f, at) U32(p, AT(NV_ENC_PIC_PARAMS, f, at))
    unsigned flags = P(encodePicFlags, 16); if (flags & 8) { if (PTR(p, 40) || PTR(p, 48)) MISUSE("a picture with the end"); drain(s, 1); return 0; }
    In *b = PTR(p, AT(NV_ENC_PIC_PARAMS, inputBuffer, 40)); Out *o = PTR(p, AT(NV_ENC_PIC_PARAMS, outputBitstream, 48));
    if ((int)P(inputWidth, 4) != s->w || (int)P(inputHeight, 8) != s->h || P(inputPitch, 12) != b->pitch || P(bufferFmt, 64) != 1 || P(pictureStruct, 68) != 1 || b->open) MISUSE("a wrong picture");
    if (o->state || o->open) MISUSE("an output is used again before it was read"); o->state = 1; s->line[s->lined++] = o;
    int key = flags & 2 || s->since >= s->gop || !s->count; if (flags & 2 && !(flags & 4)) MISUSE("a keyframe without headers"); if (key) s->since = 0; s->since++; s->count++;
    uint8_t *pic = malloc(s->w * s->h * 3 / 2); for (int y = 0; y < s->h * 3 / 2; y++) memcpy(pic + y * s->w, b->d + y * b->pitch, s->w);
    s->held[s->have].pic = pic; s->held[s->have].at = I64(p, AT(NV_ENC_PIC_PARAMS, inputTimeStamp, 24)); s->held[s->have++].key = key; drain(s, 0); return s->have ? 17 : 0;
}
static int lock_out(Session *s, char *p) {
    (void)s; (void)SIZE(NV_ENC_LOCK_BITSTREAM, 1544); check_context("LockBitstream"); if (U32(p, 0) != VERSION(V1(1), N1(2))) { MISUSE("version of an open output"); return 15; } if (U32(p, 4)) MISUSE("doesn't wait"); Out *o = PTR(p, AT(NV_ENC_LOCK_BITSTREAM, outputBitstream, 8)); if (o->state != 2) { MISUSE("an output is opened before it's there"); return 8; } if (o->open) MISUSE("an output is opened twice"); o->open = 1;
    U32(p, AT(NV_ENC_LOCK_BITSTREAM, bitstreamSizeInBytes, 36)) = o->n; I64(p, AT(NV_ENC_LOCK_BITSTREAM, outputTimeStamp, 40)) = o->at; PTR(p, AT(NV_ENC_LOCK_BITSTREAM, bitstreamBufferPtr, 56)) = o->d; U32(p, AT(NV_ENC_LOCK_BITSTREAM, pictureType, 64)) = o->type; return 0;
}
static int unlock_out(Session *s, Out *o) { (void)s; if (!o->open) MISUSE("an output is closed twice"); o->open = 0; o->state = 0; return 0; }
static int end_session(Session *s) { check_context("DestroyEncoder"); if (s->ins || s->outs) MISUSE("%d places and %d outputs are left", s->ins, s->outs); if (s->have) MISUSE("ends without the end"); NOTE("encoder ends after %ld", s->count); free(s); sessions--; return 0; }
static const char *last(Session *s) { (void)s; return mistake; }

OUT int NvEncodeAPIGetMaxSupportedVersion(uint32_t *v) { *v = is("old") ? 10 << 4 : 13 << 4; return 0; }
OUT int NvEncodeAPICreateInstance(char *l) {
    (void)SIZE(NV_ENCODE_API_FUNCTION_LIST, 2552); last_list = U32(l, 0); if (U32(l, 0) != V1(2) && U32(l, 0) != N1(2)) { MISUSE("version of the list %x", U32(l, 0)); return 15; }
#define F(name, at, f) PTR(l, AT(NV_ENCODE_API_FUNCTION_LIST, name, at)) = f
    F(nvEncGetEncodeGUIDCount, 16, guid_count); F(nvEncGetEncodeGUIDs, 40, guids); F(nvEncGetEncodeCaps, 64, caps); F(nvEncInitializeEncoder, 96, initialize); F(nvEncCreateInputBuffer, 104, new_in); F(nvEncDestroyInputBuffer, 112, end_in);
    F(nvEncCreateBitstreamBuffer, 120, new_out); F(nvEncDestroyBitstreamBuffer, 128, end_out); F(nvEncEncodePicture, 136, encode); F(nvEncLockBitstream, 144, lock_out); F(nvEncUnlockBitstream, 152, unlock_out); F(nvEncLockInputBuffer, 160, lock_in); F(nvEncUnlockInputBuffer, 168, unlock_in);
    F(nvEncDestroyEncoder, 224, end_session); F(nvEncOpenEncodeSessionEx, 240, open_session); F(nvEncGetLastErrorString, 304, last); F(nvEncGetEncodePresetConfigEx, 320, preset); return 0;
}
AT_END { if (sessions) MISUSE("%d encoders are left", sessions); }
#endif
