/* Asks every graphics card of a Windows computer what it can decode, once through Direct3D 11 and once through Vulkan's video
   extensions. It changes nothing, and is no part of Angiogram: it's for choosing between the two, and for looking at other cards.

   With clang, on Windows, and Vulkan's headers (vulkan/ and vk_video/) in INC:
     clang -O1 -IINC ask.c -o ask.exe -ldxgi -ld3d11

   Usage: ask              all of it, each question in a process of its own, as a driver may crash
          ask d3d CARD KIND | ask vk CARD KIND | ask cards    one of them */
#define COBJMACROS
#define INITGUID
#include <windows.h>
#include <initguid.h>
#include <d3d11.h>
#include <dxgi1_2.h>
#include <stdio.h>
#include <stdlib.h>
#define VK_NO_PROTOTYPES
#include <vulkan/vulkan.h>

/* What's asked for: its name, how many bits, Direct3D's profile, and Vulkan's extension, operation and profile. */
enum { H264, H265, VP9, AV1 };
static const struct kind { const char *name; int bits, codec; const GUID *id; const char *extension; uint32_t operation; int profile; } KINDS[] = {
    { "H.264", 8, H264, &D3D11_DECODER_PROFILE_H264_VLD_NOFGT, "VK_KHR_video_decode_h264", VK_VIDEO_CODEC_OPERATION_DECODE_H264_BIT_KHR, STD_VIDEO_H264_PROFILE_IDC_HIGH },
    { "H.265", 8, H265, &D3D11_DECODER_PROFILE_HEVC_VLD_MAIN, "VK_KHR_video_decode_h265", VK_VIDEO_CODEC_OPERATION_DECODE_H265_BIT_KHR, STD_VIDEO_H265_PROFILE_IDC_MAIN },
    { "H.265", 10, H265, &D3D11_DECODER_PROFILE_HEVC_VLD_MAIN10, "VK_KHR_video_decode_h265", VK_VIDEO_CODEC_OPERATION_DECODE_H265_BIT_KHR, STD_VIDEO_H265_PROFILE_IDC_MAIN_10 },
    { "VP9", 8, VP9, &D3D11_DECODER_PROFILE_VP9_VLD_PROFILE0, "VK_KHR_video_decode_vp9", VK_VIDEO_CODEC_OPERATION_DECODE_VP9_BIT_KHR, STD_VIDEO_VP9_PROFILE_0 },
    { "VP9", 10, VP9, &D3D11_DECODER_PROFILE_VP9_VLD_10BIT_PROFILE2, "VK_KHR_video_decode_vp9", VK_VIDEO_CODEC_OPERATION_DECODE_VP9_BIT_KHR, STD_VIDEO_VP9_PROFILE_2 },
    { "AV1", 8, AV1, &D3D11_DECODER_PROFILE_AV1_VLD_PROFILE0, "VK_KHR_video_decode_av1", VK_VIDEO_CODEC_OPERATION_DECODE_AV1_BIT_KHR, STD_VIDEO_AV1_PROFILE_MAIN },
    { "AV1", 10, AV1, &D3D11_DECODER_PROFILE_AV1_VLD_PROFILE0, "VK_KHR_video_decode_av1", VK_VIDEO_CODEC_OPERATION_DECODE_AV1_BIT_KHR, STD_VIDEO_AV1_PROFILE_MAIN },
};
#define KIND_COUNT (sizeof KINDS / sizeof *KINDS)
static const unsigned SIZES[][2] = { { 16, 16 }, { 32, 32 }, { 48, 48 }, { 64, 64 }, { 128, 128 }, { 256, 256 }, { 640, 368 }, { 1920, 1088 }, { 3840, 2176 }, { 4096, 2176 }, { 4096, 2304 }, { 4096, 4096 }, { 7680, 4352 }, { 8192, 4352 }, { 8192, 8192 }, { 16384, 8704 }, { 16384, 16384 } };
#define SIZE_COUNT (sizeof SIZES / sizeof *SIZES)

static IDXGIAdapter1 *card(int n) {
    IDXGIFactory1 *f = 0; IDXGIAdapter1 *a = 0;
    if (FAILED(CreateDXGIFactory1(&IID_IDXGIFactory1, (void **)&f))) return 0;
    if (FAILED(IDXGIFactory1_EnumAdapters1(f, n, &a))) a = 0;
    IDXGIFactory1_Release(f);
    return a;
}

static ID3D11Device *device(int n, ID3D11DeviceContext **c) {
    IDXGIAdapter1 *a = card(n); ID3D11Device *d = 0;
    if (!a) return 0;
    HRESULT r = D3D11CreateDevice((IDXGIAdapter *)a, D3D_DRIVER_TYPE_UNKNOWN, 0, D3D11_CREATE_DEVICE_VIDEO_SUPPORT, 0, 0, D3D11_SDK_VERSION, &d, 0, c);
    if (FAILED(r)) printf("  no device: %08lx\n", r);
    IDXGIAdapter1_Release(a);
    return d;
}

static double now(void) { LARGE_INTEGER t, f; QueryPerformanceCounter(&t); QueryPerformanceFrequency(&f); return t.QuadPart * 1000.0 / f.QuadPart; }

/* Gets a decoder and all its pictures at one size, as decoding would. */
static HRESULT try_size(ID3D11Device *d, ID3D11VideoDevice *v, const GUID *id, DXGI_FORMAT form, unsigned w, unsigned h, unsigned count, D3D11_VIDEO_DECODER_CONFIG *config) {
    D3D11_VIDEO_DECODER_DESC about = { *id, w, h, form };
    D3D11_TEXTURE2D_DESC t = { w, h, 1, count, form, { 1, 0 }, D3D11_USAGE_DEFAULT, D3D11_BIND_DECODER, 0, 0 };
    ID3D11VideoDecoder *dec = 0; ID3D11Texture2D *tex = 0;
    HRESULT r = ID3D11VideoDevice_CreateVideoDecoder(v, &about, config, &dec);
    if (SUCCEEDED(r)) r = ID3D11Device_CreateTexture2D(d, &t, 0, &tex);
    for (unsigned i = 0; SUCCEEDED(r) && i < count; i++) {
        D3D11_VIDEO_DECODER_OUTPUT_VIEW_DESC o = { *id, D3D11_VDOV_DIMENSION_TEXTURE2D, { { i } } }; ID3D11VideoDecoderOutputView *view = 0;
        r = ID3D11VideoDevice_CreateVideoDecoderOutputView(v, (ID3D11Resource *)tex, &o, &view);
        if (view) ID3D11VideoDecoderOutputView_Release(view);
    }
    if (tex) ID3D11Texture2D_Release(tex);
    if (dec) ID3D11VideoDecoder_Release(dec);
    return r;
}

static void ask_d3d(int n, const struct kind *k) {
    ID3D11DeviceContext *c = 0; ID3D11Device *d = device(n, &c); ID3D11VideoDevice *v = 0;
    if (!d) return;
    if (FAILED(ID3D11Device_QueryInterface(d, &IID_ID3D11VideoDevice, (void **)&v))) { printf("  no video device\n"); return; }
    BOOL there = 0; GUID g; unsigned all = ID3D11VideoDevice_GetVideoDecoderProfileCount(v);
    for (unsigned i = 0; i < all; i++) if (SUCCEEDED(ID3D11VideoDevice_GetVideoDecoderProfile(v, i, &g)) && IsEqualGUID(&g, k->id)) there = 1;
    DXGI_FORMAT form = k->bits > 8 ? DXGI_FORMAT_P010 : DXGI_FORMAT_NV12; BOOL takes = 0;
    HRESULT r = ID3D11VideoDevice_CheckVideoDecoderFormat(v, k->id, form, &takes);
    printf("  profile %s, %s %s", there ? "yes" : "NO", k->bits > 8 ? "P010" : "NV12", SUCCEEDED(r) && takes ? "yes" : "NO");
    if (!there || FAILED(r) || !takes) { printf("\n"); return; }
    for (unsigned s = 0; s < SIZE_COUNT; s++) {
        D3D11_VIDEO_DECODER_DESC about = { *k->id, SIZES[s][0], SIZES[s][1], form }; unsigned count = 0; D3D11_VIDEO_DECODER_CONFIG best = { 0 }, one; int found = 0;
        if (FAILED(ID3D11VideoDevice_GetVideoDecoderConfigCount(v, &about, &count))) count = 0;
        if (s == 7) printf("; ways at 1920x1088:");
        for (unsigned i = 0; i < count; i++) {
            if (FAILED(ID3D11VideoDevice_GetVideoDecoderConfig(v, &about, i, &one))) continue;
            if (s == 7) printf(" (raw %u, specific %#x, least pictures %u)", one.ConfigBitstreamRaw, one.ConfigDecoderSpecific, one.ConfigMinRenderTargetBuffCount);
            if (!found || one.ConfigBitstreamRaw > best.ConfigBitstreamRaw) best = one;
            found = 1;
        }
        if (!found) { printf("\n    %ux%u: no way offered", SIZES[s][0], SIZES[s][1]); continue; }
        r = try_size(d, v, k->id, form, SIZES[s][0], SIZES[s][1], SIZES[s][0] > 8192 ? 9 : 18, &best);
        printf("\n    %ux%u: %s", SIZES[s][0], SIZES[s][1], SUCCEEDED(r) ? "yes" : "NO"); if (FAILED(r)) printf(" %08lx", r);
        fflush(stdout);
    }
    printf("\n");
}

/* How long it takes to bring a picture back to the computer's memory. */
static void ask_copy(int n) {
    ID3D11DeviceContext *c = 0; ID3D11Device *d = device(n, &c);
    if (!d) return;
    static const struct { unsigned w, h; DXGI_FORMAT form; const char *name; } all[] = { { 1920, 1088, DXGI_FORMAT_NV12, "1920x1088, 8 bits" }, { 3840, 2176, DXGI_FORMAT_P010, "3840x2176, 10 bits" } };
    for (int i = 0; i < 2; i++) {
        unsigned size = all[i].w * all[i].h * 3 / 2 * (all[i].form == DXGI_FORMAT_P010 ? 2 : 1), row = size / (all[i].h * 3 / 2);
        D3D11_TEXTURE2D_DESC t = { all[i].w, all[i].h, 1, 4, all[i].form, { 1, 0 }, D3D11_USAGE_DEFAULT, D3D11_BIND_DECODER, 0, 0 }, s = t;
        s.ArraySize = 1; s.Usage = D3D11_USAGE_STAGING; s.BindFlags = 0; s.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
        ID3D11Texture2D *from = 0, *to = 0; char *out = malloc(size);
        if (FAILED(ID3D11Device_CreateTexture2D(d, &t, 0, &from)) || FAILED(ID3D11Device_CreateTexture2D(d, &s, 0, &to))) { printf("  %s: no textures\n", all[i].name); continue; }
        double wait = 0, read = 0; int runs = 60;
        for (int k = -10; k < runs; k++) {
            D3D11_MAPPED_SUBRESOURCE m; double a = now();
            ID3D11DeviceContext_CopySubresourceRegion(c, (ID3D11Resource *)to, 0, 0, 0, 0, (ID3D11Resource *)from, k & 3, 0);
            if (FAILED(ID3D11DeviceContext_Map(c, (ID3D11Resource *)to, 0, D3D11_MAP_READ, 0, &m))) { printf("  no map\n"); break; }
            double b = now();
            for (unsigned y = 0; y < all[i].h * 3 / 2; y++) memcpy(out + y * row, (char *)m.pData + y * m.RowPitch, row);
            /* Looked at, so that the compiler doesn't leave the copying out. */
            __asm__ volatile("" : : "r"(out) : "memory");
            double e = now(); ID3D11DeviceContext_Unmap(c, (ID3D11Resource *)to, 0);
            if (k >= 0) { wait += b - a; read += e - b; }
        }
        printf("  %s: %.2f ms from the card and %.2f ms out of its copy, for each picture\n", all[i].name, wait / runs, read / runs);
        free(out);
    }
}

/* Vulkan. */
static PFN_vkGetInstanceProcAddr vk;
#define VK(name) PFN_##name name = (PFN_##name)vk(instance, #name)
static VkInstance instance;

static int vulkan(void) {
    HMODULE l = LoadLibraryA("vulkan-1.dll");
    if (!l || !(vk = (PFN_vkGetInstanceProcAddr)(void *)GetProcAddress(l, "vkGetInstanceProcAddr"))) return 0;
    PFN_vkCreateInstance make = (PFN_vkCreateInstance)vk(0, "vkCreateInstance");
    VkApplicationInfo app = { VK_STRUCTURE_TYPE_APPLICATION_INFO, 0, "ask", 1, 0, 0, VK_API_VERSION_1_3 };
    VkInstanceCreateInfo i = { VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, 0, 0, &app };
    return make(&i, 0, &instance) == VK_SUCCESS;
}

static VkPhysicalDevice vk_card(uint32_t n) {
    VK(vkEnumeratePhysicalDevices); VkPhysicalDevice all[16]; uint32_t count = 16;
    vkEnumeratePhysicalDevices(instance, &count, all);
    return n < count ? all[n] : 0;
}

static void ask_vk(int n, const struct kind *k) {
    if (!vulkan()) { printf("  no Vulkan\n"); return; }
    VkPhysicalDevice p = vk_card(n);
    if (!p) return;
    VK(vkEnumerateDeviceExtensionProperties); VK(vkGetPhysicalDeviceVideoCapabilitiesKHR); VK(vkGetPhysicalDeviceVideoFormatPropertiesKHR); VK(vkGetPhysicalDeviceQueueFamilyProperties2);
    uint32_t count = 0; vkEnumerateDeviceExtensionProperties(p, 0, &count, 0);
    VkExtensionProperties *e = calloc(count, sizeof *e); vkEnumerateDeviceExtensionProperties(p, 0, &count, e);
    int has = 0; for (uint32_t i = 0; i < count; i++) if (!strcmp(e[i].extensionName, k->extension)) has = 1;
    printf("  extension %s", has ? "yes" : "NO"); fflush(stdout);
    if (!has) { printf("\n"); return; }
    uint32_t fams = 0; vkGetPhysicalDeviceQueueFamilyProperties2(p, &fams, 0);
    VkQueueFamilyVideoPropertiesKHR fv[16]; VkQueueFamilyProperties2 f[16]; memset(fv, 0, sizeof fv); memset(f, 0, sizeof f); if (fams > 16) fams = 16;
    for (uint32_t i = 0; i < fams; i++) { fv[i].sType = VK_STRUCTURE_TYPE_QUEUE_FAMILY_VIDEO_PROPERTIES_KHR; f[i].sType = VK_STRUCTURE_TYPE_QUEUE_FAMILY_PROPERTIES_2; f[i].pNext = &fv[i]; }
    vkGetPhysicalDeviceQueueFamilyProperties2(p, &fams, f);
    int queue = -1; for (uint32_t i = 0; i < fams; i++) if (fv[i].videoCodecOperations & k->operation) queue = i;
    printf(", queue %s", queue >= 0 ? "yes" : "NO");
    for (int grain = 0; grain < (k->codec == AV1 ? 2 : 1); grain++) {
        VkVideoDecodeH264ProfileInfoKHR p4 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_H264_PROFILE_INFO_KHR, 0, k->profile, VK_VIDEO_DECODE_H264_PICTURE_LAYOUT_PROGRESSIVE_KHR };
        VkVideoDecodeH265ProfileInfoKHR p5 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_H265_PROFILE_INFO_KHR, 0, k->profile };
        VkVideoDecodeVP9ProfileInfoKHR p9 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_VP9_PROFILE_INFO_KHR, 0, k->profile };
        VkVideoDecodeAV1ProfileInfoKHR p1 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_AV1_PROFILE_INFO_KHR, 0, k->profile, grain };
        void *own[] = { &p4, &p5, &p9, &p1 };
        int depth = k->bits > 8 ? VK_VIDEO_COMPONENT_BIT_DEPTH_10_BIT_KHR : VK_VIDEO_COMPONENT_BIT_DEPTH_8_BIT_KHR;
        VkVideoProfileInfoKHR profile = { VK_STRUCTURE_TYPE_VIDEO_PROFILE_INFO_KHR, own[k->codec], k->operation, VK_VIDEO_CHROMA_SUBSAMPLING_420_BIT_KHR, depth, depth };
        VkVideoDecodeH264CapabilitiesKHR c4 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_H264_CAPABILITIES_KHR };
        VkVideoDecodeH265CapabilitiesKHR c5 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_H265_CAPABILITIES_KHR };
        VkVideoDecodeVP9CapabilitiesKHR c9 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_VP9_CAPABILITIES_KHR };
        VkVideoDecodeAV1CapabilitiesKHR c1 = { VK_STRUCTURE_TYPE_VIDEO_DECODE_AV1_CAPABILITIES_KHR };
        void *more[] = { &c4, &c5, &c9, &c1 };
        VkVideoDecodeCapabilitiesKHR dc = { VK_STRUCTURE_TYPE_VIDEO_DECODE_CAPABILITIES_KHR, more[k->codec] };
        VkVideoCapabilitiesKHR caps = { VK_STRUCTURE_TYPE_VIDEO_CAPABILITIES_KHR, &dc };
        VkResult r = vkGetPhysicalDeviceVideoCapabilitiesKHR(p, &profile, &caps);
        printf("\n    %s", k->codec != AV1 ? "" : grain ? "with grain: " : "without grain: ");
        if (r) { printf("NO, %d", r); continue; }
        printf("%ux%u to %ux%u, %u slots, %u referred to, level %d, output %s", caps.minCodedExtent.width, caps.minCodedExtent.height, caps.maxCodedExtent.width, caps.maxCodedExtent.height, caps.maxDpbSlots, caps.maxActiveReferencePictures,
            k->codec == H264 ? (int)c4.maxLevelIdc : k->codec == H265 ? (int)c5.maxLevelIdc : k->codec == VP9 ? (int)c9.maxLevel : (int)c1.maxLevel, dc.flags & 1 ? dc.flags & 2 ? "same or apart" : "same" : "apart");
        fflush(stdout);
        VkVideoProfileListInfoKHR list = { VK_STRUCTURE_TYPE_VIDEO_PROFILE_LIST_INFO_KHR, 0, 1, &profile };
        VkPhysicalDeviceVideoFormatInfoKHR ask = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VIDEO_FORMAT_INFO_KHR, &list, VK_IMAGE_USAGE_VIDEO_DECODE_DST_BIT_KHR | VK_IMAGE_USAGE_TRANSFER_SRC_BIT | (dc.flags & 1 ? VK_IMAGE_USAGE_VIDEO_DECODE_DPB_BIT_KHR : 0) };
        VkVideoFormatPropertiesKHR forms[16]; memset(forms, 0, sizeof forms); for (int i = 0; i < 16; i++) forms[i].sType = VK_STRUCTURE_TYPE_VIDEO_FORMAT_PROPERTIES_KHR;
        uint32_t many = 16; r = vkGetPhysicalDeviceVideoFormatPropertiesKHR(p, &ask, &many, forms);
        printf(", copied out as"); if (r) printf(" nothing, %d", r); else for (uint32_t i = 0; i < many; i++) printf(" %s", forms[i].format == VK_FORMAT_G8_B8R8_2PLANE_420_UNORM ? "NV12" : forms[i].format == VK_FORMAT_G10X6_B10X6R10X6_2PLANE_420_UNORM_3PACK16 ? "P010" : "other");
        if (queue < 0) continue;
        /* A decoder for the largest size. */
        VK(vkCreateDevice); VK(vkGetDeviceProcAddr); float first = 1; VkDevice d;
        VkDeviceQueueCreateInfo q = { VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, 0, 0, queue, 1, &first };
        const char *names[] = { "VK_KHR_video_queue", "VK_KHR_video_decode_queue", k->extension };
        VkPhysicalDeviceVideoDecodeVP9FeaturesKHR vp9 = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_VIDEO_DECODE_VP9_FEATURES_KHR, 0, 1 };
        VkPhysicalDeviceSynchronization2Features sync = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SYNCHRONIZATION_2_FEATURES, k->codec == VP9 ? &vp9 : 0, 1 };
        VkDeviceCreateInfo di = { VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, &sync, 0, 1, &q, 0, 0, 3, names };
        r = vkCreateDevice(p, &di, 0, &d);
        if (r) { printf(", no device, %d", r); continue; }
        PFN_vkCreateVideoSessionKHR make = (PFN_vkCreateVideoSessionKHR)vkGetDeviceProcAddr(d, "vkCreateVideoSessionKHR"); VkVideoSessionKHR s = 0;
        VkFormat form = many ? forms[0].format : VK_FORMAT_G8_B8R8_2PLANE_420_UNORM;
        VkVideoSessionCreateInfoKHR si = { VK_STRUCTURE_TYPE_VIDEO_SESSION_CREATE_INFO_KHR, 0, queue, 0, &profile, form, caps.maxCodedExtent, form, caps.maxDpbSlots, caps.maxActiveReferencePictures, &caps.stdHeaderVersion };
        fflush(stdout); r = make(d, &si, 0, &s); printf(", decoder at the largest size %s", r ? "NO" : "yes"); if (r) printf(" %d", r);
        fflush(stdout);
    }
    printf("\n");
}

static void ask_cards(void) {
    for (int n = 0; ; n++) {
        IDXGIAdapter1 *a = card(n); DXGI_ADAPTER_DESC1 d; LARGE_INTEGER v = { 0 };
        if (!a) break;
        IDXGIAdapter1_GetDesc1(a, &d); IDXGIAdapter1_CheckInterfaceSupport(a, &IID_IDXGIDevice, &v);
        printf("Direct3D card %d: %ls, maker %04x, model %04x, number %08lx, %s, driver %d.%d.%d.%d\n", n, d.Description, d.VendorId, d.DeviceId, d.AdapterLuid.LowPart, d.Flags & DXGI_ADAPTER_FLAG_SOFTWARE ? "software" : "real", HIWORD(v.HighPart), LOWORD(v.HighPart), HIWORD(v.LowPart), LOWORD(v.LowPart));
    }
    if (!vulkan()) { printf("no Vulkan\n"); return; }
    VK(vkGetPhysicalDeviceProperties2);
    for (int n = 0; ; n++) {
        VkPhysicalDevice p = vk_card(n);
        if (!p) break;
        VkPhysicalDeviceDriverProperties r = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES }; VkPhysicalDeviceProperties2 q = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, &r };
        vkGetPhysicalDeviceProperties2(p, &q); uint32_t a = q.properties.apiVersion;
        printf("Vulkan card %d: %s, maker %04x, Vulkan %u.%u.%u, driver %s %s\n", n, q.properties.deviceName, q.properties.vendorID, VK_API_VERSION_MAJOR(a), VK_API_VERSION_MINOR(a), VK_API_VERSION_PATCH(a), r.driverName, r.driverInfo);
    }
}

static int run(const char *what, int n, int k) {
    char me[MAX_PATH], line[MAX_PATH + 60]; GetModuleFileNameA(0, me, sizeof me); snprintf(line, sizeof line, "\"%s\" %s %d %d", me, what, n, k);
    STARTUPINFOA s = { sizeof s }; PROCESS_INFORMATION p; DWORD code = 0; fflush(stdout);
    if (!CreateProcessA(0, line, 0, 0, 1, 0, 0, 0, &s, &p)) return 0;
    if (WaitForSingleObject(p.hProcess, 20000) == WAIT_TIMEOUT) { TerminateProcess(p.hProcess, 1); printf("  HUNG\n"); }
    GetExitCodeProcess(p.hProcess, &code); CloseHandle(p.hProcess); CloseHandle(p.hThread);
    if (code) printf("  ENDED WITH %08lx\n", code);
    return code == 0;
}

int main(int n, char **a) {
    /* A crash shows no window. */
    SetErrorMode(SEM_FAILCRITICALERRORS | SEM_NOGPFAULTERRORBOX);
    if (n == 2 && !strcmp(a[1], "cards")) { ask_cards(); return 0; }
    if (n == 4) {
        const struct kind *k = &KINDS[atoi(a[3]) % KIND_COUNT];
        if (!strcmp(a[1], "d3d")) ask_d3d(atoi(a[2]), k); else if (!strcmp(a[1], "vk")) ask_vk(atoi(a[2]), k); else ask_copy(atoi(a[2]));
        fflush(stdout); ExitProcess(0);
    }
    ask_cards();
    for (int c = 0; ; c++) {
        IDXGIAdapter1 *one = card(c); DXGI_ADAPTER_DESC1 d;
        if (!one) break;
        IDXGIAdapter1_GetDesc1(one, &d);
        /* Windows lists a card once more for each screen that something else makes, such as one over USB. */
        int seen = 0; for (int i = 0; i < c; i++) { IDXGIAdapter1 *o = card(i); DXGI_ADAPTER_DESC1 q; IDXGIAdapter1_GetDesc1(o, &q); if (q.VendorId == d.VendorId && q.DeviceId == d.DeviceId && q.SubSysId == d.SubSysId) seen = 1; IDXGIAdapter1_Release(o); }
        if (d.Flags & DXGI_ADAPTER_FLAG_SOFTWARE || seen) continue;
        for (int k = 0; k < (int)KIND_COUNT; k++) { printf("\nDirect3D, %ls, %s with %d bits\n", d.Description, KINDS[k].name, KINDS[k].bits); run("d3d", c, k); }
        printf("\nCopying, %ls\n", d.Description); run("copy", c, 0);
    }
    if (!instance) return 0;
    for (int c = 0; vk_card(c); c++) for (int k = 0; k < (int)KIND_COUNT; k++) { printf("\nVulkan, card %d, %s with %d bits\n", c, KINDS[k].name, KINDS[k].bits); run("vk", c, k); }
    return 0;
}
