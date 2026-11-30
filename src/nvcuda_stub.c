/*
 * nvcuda.dll stub for DaVinci Resolve on non-NVIDIA (AMD / Intel) systems.
 *
 * Resolve 21.x hard-links its local AI runtime (llama.dll -> ggml.dll -> ggml-cuda.dll)
 * against nvcuda.dll, which only ships with the NVIDIA display driver. Without it,
 * Resolve.exe cannot even start. This DLL satisfies those load-time imports; every
 * function reports CUDA_ERROR_NO_DEVICE, so all CUDA code paths disable themselves.
 *
 * Exports are listed in nvcuda.def (regenerate with tools/gen_def.py).
 */
#include <windows.h>

#define CUDA_SUCCESS          0
#define CUDA_ERROR_NO_DEVICE  100

/* x64 has a single calling convention, so one argument-less function can safely
   stand in for any CUDA driver API call that is only expected to fail. */
int stub_generic(void) { return CUDA_ERROR_NO_DEVICE; }

int stub_cuInit(unsigned int flags) { (void)flags; return CUDA_ERROR_NO_DEVICE; }

int stub_cuDriverGetVersion(int *version) {
    if (version) *version = 0;
    return CUDA_ERROR_NO_DEVICE;
}

int stub_cuDeviceGetCount(int *count) {
    if (count) *count = 0;
    return CUDA_ERROR_NO_DEVICE;
}

/* Callers often print the error string after a failure, so return a valid pointer. */
int stub_cuGetErrorString(int error, const char **str) {
    (void)error;
    if (str) *str = "CUDA unavailable (nvcuda.dll stub, no NVIDIA driver)";
    return CUDA_SUCCESS;
}

int stub_cuGetErrorName(int error, const char **str) {
    (void)error;
    if (str) *str = "CUDA_ERROR_NO_DEVICE";
    return CUDA_SUCCESS;
}

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved) {
    (void)inst; (void)reason; (void)reserved;
    return TRUE;
}
