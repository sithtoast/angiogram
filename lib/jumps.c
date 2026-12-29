/* What Angiogram calls of NVIDIA's driver. A program that is linked with the driver's libraries doesn't start on a computer
   without them. So each function here is one jump to an address in a table, and `nvidia_find` in src/nvidia.blood fills the
   tables once the libraries are there. Until then each function only answers 999, CUDA's "unknown".

   There is no C in this file. It's assembler, and only ends in .c because Blood takes nothing else. */

__asm__(
"    .macro jump name what\n"
"    .text\n"
"    .p2align 4\n"
"    .globl angiogram_\\name\n"
"    .hidden angiogram_\\name\n"
"    .type angiogram_\\name, %function\n"
"angiogram_\\name:\n"
#if defined(__aarch64__)
"    adrp x16, .Lat_\\name\n"
"    ldr x16, [x16, :lo12:.Lat_\\name]\n"
"    br x16\n"
#else
"    jmpq *.Lat_\\name(%rip)\n"
#endif
"    .size angiogram_\\name, . - angiogram_\\name\n"
"    .data\n"
"    .quad \\what\n"
".Lat_\\name:\n"
"    .quad .Lnone\n"
"    .endm\n"

/* Found by its name in one of the libraries. */
"    .macro named name\n"
"    .section .rodata\n"
".Lname_\\name:\n"
"    .asciz \"\\name\"\n"
"    jump \\name .Lname_\\name\n"
"    .endm\n"

/* Where a table is: for each function its name's address, or its place in the encoder's own list, and then the address of
   the function itself. A 0 ends it. */
"    .macro table name\n"
"    .text\n"
"    .p2align 4\n"
"    .globl angiogram_\\name\n"
"    .hidden angiogram_\\name\n"
"    .type angiogram_\\name, %function\n"
"angiogram_\\name:\n"
#if defined(__aarch64__)
"    adrp x0, .L\\name\n"
"    add x0, x0, :lo12:.L\\name\n"
#else
"    leaq .L\\name(%rip), %rax\n"
#endif
"    ret\n"
"    .size angiogram_\\name, . - angiogram_\\name\n"
"    .data\n"
"    .p2align 3\n"
".L\\name:\n"
"    .endm\n"

"    .text\n"
"    .p2align 4\n"
".Lnone:\n"
#if defined(__aarch64__)
"    mov w0, #999\n"
#else
"    movl $999, %eax\n"
#endif
"    ret\n"

"    table nvidia_table\n"
"    named cuInit\n"
"    named cuDeviceGet\n"
"    named cuDeviceGetName\n"
"    named cuDevicePrimaryCtxRetain\n"
"    named cuDevicePrimaryCtxRelease\n"
"    named cuCtxPushCurrent_v2\n"
"    named cuCtxPopCurrent_v2\n"
"    named cuMemAllocHost_v2\n"
"    named cuMemFreeHost\n"
"    named cuMemcpy2D_v2\n"
"    named cuvidCreateVideoParser\n"
"    named cuvidParseVideoData\n"
"    named cuvidDestroyVideoParser\n"
"    named cuvidGetDecoderCaps\n"
"    named cuvidCreateDecoder\n"
"    named cuvidDestroyDecoder\n"
"    named cuvidDecodePicture\n"
"    named cuvidGetDecodeStatus\n"
"    named cuvidMapVideoFrame64\n"
"    named cuvidUnmapVideoFrame64\n"
"    named NvEncodeAPIGetMaxSupportedVersion\n"
"    named NvEncodeAPICreateInstance\n"
"    .quad 0\n"

"    table nvidia_encoder_table\n"
"    jump nvEncGetEncodeGUIDCount 16\n"
"    jump nvEncGetEncodeGUIDs 40\n"
"    jump nvEncGetEncodeCaps 64\n"
"    jump nvEncInitializeEncoder 96\n"
"    jump nvEncCreateInputBuffer 104\n"
"    jump nvEncDestroyInputBuffer 112\n"
"    jump nvEncCreateBitstreamBuffer 120\n"
"    jump nvEncDestroyBitstreamBuffer 128\n"
"    jump nvEncEncodePicture 136\n"
"    jump nvEncLockBitstream 144\n"
"    jump nvEncUnlockBitstream 152\n"
"    jump nvEncLockInputBuffer 160\n"
"    jump nvEncUnlockInputBuffer 168\n"
"    jump nvEncDestroyEncoder 224\n"
"    jump nvEncOpenEncodeSessionEx 240\n"
"    jump nvEncGetLastErrorString 304\n"
"    jump nvEncGetEncodePresetConfigEx 320\n"
"    .quad 0\n"
"    .text\n"
"    .section .note.GNU-stack,\"\",%progbits\n"
"    .text\n"
);
