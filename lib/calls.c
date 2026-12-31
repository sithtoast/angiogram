/* Passes calls on to NVIDIA's driver, and to VA-API for AMD's and Intel's. A program that is linked with their libraries doesn't
   start on a computer without them, so they're only looked for while it runs, and Blood can't call an address that it finds
   then. So each function here calls what a table has for it, and does nothing else. `nvidia_find` in src/nvidia.blood and
   `va_find` in src/va.blood fill the tables. Until then each function only answers 999, CUDA's "unknown", or no address.

   On Windows, only NVIDIA's part is there, and without its decoder: lib/windows.c leads to all chips that decode.

   Addresses are numbers here, as they are in Blood. */

/* Blood lets no package that it fetches include files from elsewhere, so these come from the compiler itself. */
typedef __INT32_TYPE__ int32_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;

#ifdef _WIN32
#define HIDDEN
#else
#define HIDDEN __attribute__((visibility("hidden")))
#endif
typedef uint64_t at;

/* For each function its name, or its place in the encoder's own list, and then its address. A 0 at the start ends a table. */
struct row { const void *what; void (*call)(void); };

#define PASS(table, answer, otherwise, name, takes, gives) \
    HIDDEN answer angiogram_##name takes { answer (*f) takes = (answer (*) takes)table[name].call; return f ? f gives : otherwise; }

/* Found by their names in the libraries. Which card is which can only be asked on Windows. */
#ifdef _WIN32
#define NAMED(X) SHARED(X) \
    X(cuDeviceGetCount, (at a), (a)) \
    X(cuDeviceGetLuid, (at a, at b, int32_t c), (a, b, c))
#else
#define NAMED(X) SHARED(X) DECODER(X)
#endif
#define SHARED(X) \
    X(cuInit, (uint32_t a), (a)) \
    X(cuDeviceGet, (at a, int32_t b), (a, b)) \
    X(cuDeviceGetName, (at a, int32_t b, int32_t c), (a, b, c)) \
    X(cuDevicePrimaryCtxRetain, (at a, int32_t b), (a, b)) \
    X(cuDevicePrimaryCtxRelease, (int32_t a), (a)) \
    X(cuCtxPushCurrent_v2, (at a), (a)) \
    X(cuCtxPopCurrent_v2, (at a), (a)) \
    X(NvEncodeAPIGetMaxSupportedVersion, (at a), (a)) \
    X(NvEncodeAPICreateInstance, (at a), (a))
#define DECODER(X) \
    X(cuMemAllocHost_v2, (at a, uint64_t b), (a, b)) \
    X(cuMemFreeHost, (at a), (a)) \
    X(cuMemcpy2D_v2, (at a), (a)) \
    X(cuvidCreateVideoParser, (at a, at b), (a, b)) \
    X(cuvidParseVideoData, (at a, at b), (a, b)) \
    X(cuvidDestroyVideoParser, (at a), (a)) \
    X(cuvidGetDecoderCaps, (at a), (a)) \
    X(cuvidCreateDecoder, (at a, at b), (a, b)) \
    X(cuvidDestroyDecoder, (at a), (a)) \
    X(cuvidDecodePicture, (at a, at b), (a, b)) \
    X(cuvidGetDecodeStatus, (at a, int32_t b, at c), (a, b, c)) \
    X(cuvidMapVideoFrame64, (at a, int32_t b, at c, at d, at e), (a, b, c, d, e)) \
    X(cuvidUnmapVideoFrame64, (at a, at b), (a, b))

#define NAME(name, takes, gives) name,
#define ROW(name, takes, gives) { #name, 0 },
#define CALL(name, takes, gives) PASS(named, int32_t, 999, name, takes, gives)
enum { NAMED(NAME) NAMED_COUNT };
static struct row named[] = { NAMED(ROW) { 0, 0 } };
NAMED(CALL)

/* The encoder's, with their places in its list. ID is for those that take GUIDs. */
#define LISTED(X, ID) \
    X(nvEncGetEncodeGUIDCount, 16, int32_t, (at a, at b), (a, b)) \
    X(nvEncGetEncodeGUIDs, 40, int32_t, (at a, at b, uint32_t c, at d), (a, b, c, d)) \
    ID(nvEncGetEncodeCaps, 64) \
    X(nvEncInitializeEncoder, 96, int32_t, (at a, at b), (a, b)) \
    X(nvEncCreateInputBuffer, 104, int32_t, (at a, at b), (a, b)) \
    X(nvEncDestroyInputBuffer, 112, int32_t, (at a, at b), (a, b)) \
    X(nvEncCreateBitstreamBuffer, 120, int32_t, (at a, at b), (a, b)) \
    X(nvEncDestroyBitstreamBuffer, 128, int32_t, (at a, at b), (a, b)) \
    X(nvEncEncodePicture, 136, int32_t, (at a, at b), (a, b)) \
    X(nvEncLockBitstream, 144, int32_t, (at a, at b), (a, b)) \
    X(nvEncUnlockBitstream, 152, int32_t, (at a, at b), (a, b)) \
    X(nvEncLockInputBuffer, 160, int32_t, (at a, at b), (a, b)) \
    X(nvEncUnlockInputBuffer, 168, int32_t, (at a, at b), (a, b)) \
    X(nvEncDestroyEncoder, 224, int32_t, (at a), (a)) \
    X(nvEncOpenEncodeSessionEx, 240, int32_t, (at a, at b), (a, b)) \
    X(nvEncGetLastErrorString, 304, at, (at a), (a)) \
    ID(nvEncGetEncodePresetConfigEx, 320)

#define LIST_NAME(name, place, answer, takes, gives) name,
#define LIST_ROW(name, place, answer, takes, gives) { (const void *)place, 0 },
#define LIST_CALL(name, place, answer, takes, gives) PASS(listed, answer, sizeof(answer) == 8 ? 0 : 999, name, takes, gives)
#define ID_NAME(name, place) name,
#define ID_ROW(name, place) { (const void *)place, 0 },
#define ID_CALL(name, place)
enum { LISTED(LIST_NAME, ID_NAME) LISTED_COUNT };
static struct row listed[] = { LISTED(LIST_ROW, ID_ROW) { 0, 0 } };
LISTED(LIST_CALL, ID_CALL)

/* A GUID has 16 bytes, which come from Blood as two numbers of 8. Linux and Windows hand such a thing over in different ways, so the
   compiler has to know that it's one. */
struct id { uint64_t half[2]; };

HIDDEN int32_t angiogram_nvEncGetEncodeCaps(at a, uint64_t b, uint64_t b_2, at c, at d) {
    int32_t (*f)(at, struct id, at, at) = (int32_t (*)(at, struct id, at, at))listed[nvEncGetEncodeCaps].call;
    struct id kind = { { b, b_2 } };
    return f ? f(a, kind, c, d) : 999;
}

HIDDEN int32_t angiogram_nvEncGetEncodePresetConfigEx(at a, uint64_t b, uint64_t b_2, uint64_t c, uint64_t c_2, uint32_t d, at e) {
    int32_t (*f)(at, struct id, struct id, uint32_t, at) = (int32_t (*)(at, struct id, struct id, uint32_t, at))listed[nvEncGetEncodePresetConfigEx].call;
    struct id kind = { { b, b_2 } }, preset = { { c, c_2 } };
    return f ? f(a, kind, preset, d, e) : 999;
}

HIDDEN at angiogram_nvidia_table(void) { return (at)named; }
HIDDEN at angiogram_nvidia_encoder_table(void) { return (at)listed; }

#ifndef _WIN32
/* VA-API's, found by their names in its two libraries. */
#define VA(X) \
    X(vaGetDisplayDRM, at, (int32_t a), (a)) \
    X(vaSetInfoCallback, at, (at a, at b, at c), (a, b, c)) \
    X(vaInitialize, int32_t, (at a, at b, at c), (a, b, c)) \
    X(vaTerminate, int32_t, (at a), (a)) \
    X(vaErrorStr, at, (int32_t a), (a)) \
    X(vaQueryVendorString, at, (at a), (a)) \
    X(vaMaxNumEntrypoints, int32_t, (at a), (a)) \
    X(vaQueryConfigEntrypoints, int32_t, (at a, int32_t b, at c, at d), (a, b, c, d)) \
    X(vaGetConfigAttributes, int32_t, (at a, int32_t b, int32_t c, at d, int32_t e), (a, b, c, d, e)) \
    X(vaCreateConfig, int32_t, (at a, int32_t b, int32_t c, at d, int32_t e, at f_), (a, b, c, d, e, f_)) \
    X(vaDestroyConfig, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaCreateSurfaces, int32_t, (at a, uint32_t b, uint32_t c, uint32_t d, at e, uint32_t f_, at g, uint32_t h), (a, b, c, d, e, f_, g, h)) \
    X(vaDestroySurfaces, int32_t, (at a, at b, int32_t c), (a, b, c)) \
    X(vaCreateContext, int32_t, (at a, uint32_t b, int32_t c, int32_t d, int32_t e, at f_, int32_t g, at h), (a, b, c, d, e, f_, g, h)) \
    X(vaDestroyContext, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaCreateBuffer, int32_t, (at a, uint32_t b, int32_t c, uint32_t d, uint32_t e, at f_, at g), (a, b, c, d, e, f_, g)) \
    X(vaDestroyBuffer, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaMapBuffer, int32_t, (at a, uint32_t b, at c), (a, b, c)) \
    X(vaUnmapBuffer, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaBeginPicture, int32_t, (at a, uint32_t b, uint32_t c), (a, b, c)) \
    X(vaRenderPicture, int32_t, (at a, uint32_t b, at c, int32_t d), (a, b, c, d)) \
    X(vaEndPicture, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaSyncSurface, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaCreateImage, int32_t, (at a, at b, int32_t c, int32_t d, at e), (a, b, c, d, e)) \
    X(vaDestroyImage, int32_t, (at a, uint32_t b), (a, b)) \
    X(vaPutImage, int32_t, (at a, uint32_t b, uint32_t c, int32_t d, int32_t e, uint32_t f_, uint32_t g, int32_t h, int32_t i, uint32_t j, uint32_t k), (a, b, c, d, e, f_, g, h, i, j, k)) \
    X(vaGetImage, int32_t, (at a, uint32_t b, int32_t c, int32_t d, uint32_t e, uint32_t f_, uint32_t g), (a, b, c, d, e, f_, g))

#define VA_ROW(name, answer, takes, gives) { #name, 0 },
#define VA_NAME(name, answer, takes, gives) name,
#define VA_CALL(name, answer, takes, gives) PASS(va, answer, sizeof(answer) == 8 ? 0 : 999, name, takes, gives)
enum { VA(VA_NAME) VA_COUNT };
static struct row va[] = { VA(VA_ROW) { 0, 0 } };
VA(VA_CALL)

HIDDEN at angiogram_va_table(void) { return (at)va; }
#endif
