/* Passes calls on to NVIDIA's driver. A program that is linked with the driver's libraries doesn't start on a computer without
   them, so they're only looked for while it runs, and Blood can't call an address that it finds then. So each function here
   calls what a table has for it, and does nothing else. `nvidia_find` in src/nvidia.blood fills the tables. Until then each
   function only answers 999, CUDA's "unknown", or no address.

   Addresses are numbers here, as they are in Blood. A GUID, which has 16 bytes, is handed over like two numbers of 8. */

/* Blood lets no package that it fetches include files from elsewhere, so these come from the compiler itself. */
typedef __INT32_TYPE__ int32_t;
typedef __UINT32_TYPE__ uint32_t;
typedef __UINT64_TYPE__ uint64_t;

#define HIDDEN __attribute__((visibility("hidden")))
typedef uint64_t at;

/* For each function its name, or its place in the encoder's own list, and then its address. A 0 at the start ends a table. */
struct row { const void *what; void (*call)(void); };

#define PASS(table, answer, otherwise, name, takes, gives) \
    HIDDEN answer angiogram_##name takes { answer (*f) takes = (answer (*) takes)table[name].call; return f ? f gives : otherwise; }

/* Found by their names in the libraries. */
#define NAMED(X) \
    X(cuInit, (uint32_t a), (a)) \
    X(cuDeviceGet, (at a, int32_t b), (a, b)) \
    X(cuDeviceGetName, (at a, int32_t b, int32_t c), (a, b, c)) \
    X(cuDevicePrimaryCtxRetain, (at a, int32_t b), (a, b)) \
    X(cuDevicePrimaryCtxRelease, (int32_t a), (a)) \
    X(cuCtxPushCurrent_v2, (at a), (a)) \
    X(cuCtxPopCurrent_v2, (at a), (a)) \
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
    X(cuvidUnmapVideoFrame64, (at a, at b), (a, b)) \
    X(NvEncodeAPIGetMaxSupportedVersion, (at a), (a)) \
    X(NvEncodeAPICreateInstance, (at a), (a))

#define NAME(name, takes, gives) name,
#define ROW(name, takes, gives) { #name, 0 },
#define CALL(name, takes, gives) PASS(named, int32_t, 999, name, takes, gives)
enum { NAMED(NAME) NAMED_COUNT };
static struct row named[] = { NAMED(ROW) { 0, 0 } };
NAMED(CALL)

/* The encoder's, with their places in its list. */
#define LISTED(X) \
    X(nvEncGetEncodeGUIDCount, 16, int32_t, (at a, at b), (a, b)) \
    X(nvEncGetEncodeGUIDs, 40, int32_t, (at a, at b, uint32_t c, at d), (a, b, c, d)) \
    X(nvEncGetEncodeCaps, 64, int32_t, (at a, uint64_t b, uint64_t c, at d, at e), (a, b, c, d, e)) \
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
    X(nvEncGetEncodePresetConfigEx, 320, int32_t, (at a, uint64_t b, uint64_t c, uint64_t d, uint64_t e, uint32_t f_, at g), (a, b, c, d, e, f_, g))

#define LIST_NAME(name, place, answer, takes, gives) name,
#define LIST_ROW(name, place, answer, takes, gives) { (const void *)place, 0 },
#define LIST_CALL(name, place, answer, takes, gives) PASS(listed, answer, sizeof(answer) == 8 ? 0 : 999, name, takes, gives)
enum { LISTED(LIST_NAME) LISTED_COUNT };
static struct row listed[] = { LISTED(LIST_ROW) { 0, 0 } };
LISTED(LIST_CALL)

HIDDEN at angiogram_nvidia_table(void) { return (at)named; }
HIDDEN at angiogram_nvidia_encoder_table(void) { return (at)listed; }
