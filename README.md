# nvcuda.dll stub for DaVinci Resolve on AMD / Intel GPUs

Fix for DaVinci Resolve 21 not starting on Windows PCs **without an NVIDIA graphics card** because of one of these errors:

> **Resolve.exe - System Error**
> The code execution cannot proceed because **nvcuda.dll** was not found.

![Resolve.exe - System Error: The code execution cannot proceed because nvcuda.dll was not found.](docs/images/error-nvcuda-dll-not-found.png)

Windows' generic advice in this dialog to reinstall the program does **not** fix this error. Reinstalling Resolve puts back the same files that need `nvcuda.dll`.

> **Resolve.exe - Entry Point Not Found**
> The procedure entry point **cuMemAddressReserve** could not be located in the dynamic link library C:\Program Files\Blackmagic Design\DaVinci Resolve\ggml-cuda.dll.

![Resolve.exe - Entry Point Not Found: The procedure entry point cuMemAddressReserve could not be located in the dynamic link library C:\Program Files\Blackmagic Design\DaVinci Resolve\ggml-cuda.dll.](docs/images/error-cumemaddressreserve-ggml-cuda.png)

**Quick answer:** download `nvcuda.dll` from the [latest release](../../releases/latest), copy it next to `Resolve.exe`, start Resolve, then set GPU Processing Mode to OpenCL. Details are below.

This repo gives you a tiny (4 KB) replacement `nvcuda.dll`. You drop it into the Resolve folder and Resolve can start again. It's free and open source (MIT), with no installer and no registry changes.

> **Unofficial.** This project is not affiliated with or endorsed by Blackmagic Design or NVIDIA. Use at your own risk, and please also report the bug to Blackmagic so they can fix it properly.

## Why it happens

Resolve 21 adds local AI features built on llama.cpp/ggml. In the affected build, the CUDA version of that library is a *hard* load-time dependency of `Resolve.exe`:

```
Resolve.exe ──> llama.dll ──> ggml.dll ──> ggml-cuda.dll ──> nvcuda.dll
```

`nvcuda.dll` is the CUDA driver. It only ships with the NVIDIA display driver, so on an AMD or Intel GPU Windows refuses to start Resolve at all. This happens before Resolve gets a chance to read its own GPU settings, so switching to OpenCL in Preferences doesn't help.

- **"nvcuda.dll was not found":** you've never had an NVIDIA driver, or you removed it.
- **"cuMemAddressReserve ... ggml-cuda.dll":** an *old* NVIDIA driver left an outdated `nvcuda.dll` in `C:\Windows\System32`. It's too old to have the functions Resolve 21 needs.

## How the stub works

The stub exports every CUDA driver function that Resolve's binaries import (71 functions in 21.2.0.6). Each one returns `CUDA_ERROR_NO_DEVICE`. Windows can now load `Resolve.exe`, and every CUDA code path in Resolve concludes there's no NVIDIA GPU and turns itself off. Image processing then runs on your GPU through **OpenCL**.

## Install

1. Download `nvcuda.dll` from the [latest release](../../releases/latest). GitHub Actions builds it from the source in this repo, and the `.sha256` file next to it lets you check the download. You can also [build it yourself](#build-from-source).
2. Close Resolve.
3. Copy `nvcuda.dll` into the Resolve install folder, next to `Resolve.exe`. This needs administrator rights. In an **Administrator** PowerShell, run this from the folder you downloaded to:

   ```powershell
   Copy-Item .\nvcuda.dll "C:\Program Files\Blackmagic Design\DaVinci Resolve\"
   ```

4. Start Resolve, then go to **Preferences → System → Memory and GPU** and set **GPU Processing Mode** to **OpenCL**. Resolve has no CPU-only mode and always needs a GPU.

### If you got the `cuMemAddressReserve` error

Uninstall the leftover NVIDIA driver/CUDA components from *Apps & features* first, or use DDU (Display Driver Uninstaller) in safe mode. Then check that `C:\Windows\System32\nvcuda.dll` is gone and install the stub as above.

> Only install the stub into the Resolve folder. **Never** copy it into `System32`.

## Uninstall / when to remove it

Delete `C:\Program Files\Blackmagic Design\DaVinci Resolve\nvcuda.dll`.

Remove it:
- **before installing a Resolve update.** Then check whether the new version starts without it.
- **if you install an NVIDIA GPU**, because the stub would hide the real driver from Resolve.

## Limitations

- CUDA-only features stay off: the NVIDIA hardware decoder, NVIDIA RTX Video Super Resolution / TrueHDR, and anything else that needs CUDA.
- The local AI features built on llama/ggml have no CUDA backend here. They may fall back to the CPU (slow) or not work at all.
- Tested on Windows 10 with DaVinci Resolve **21.2.0.6** and an AMD Radeon RX 6600. Other Resolve versions may import other CUDA functions. If you get a new *"entry point ... could not be located in nvcuda.dll"* error, regenerate the export list (below) and open an issue.

## FAQ

**Why does DaVinci Resolve 21 say nvcuda.dll is missing when I have an AMD Radeon card?**
Resolve 21's AI runtime (`llama.dll` → `ggml.dll` → `ggml-cuda.dll`) links directly against the NVIDIA CUDA driver, `nvcuda.dll`. AMD and Intel drivers don't include that file, so Windows stops Resolve from starting. Your GPU and your Resolve install are fine.

**Will reinstalling Resolve, updating AMD drivers, or reinstalling the Visual C++ runtime fix it?**
No. The missing file only comes with an NVIDIA driver. Reinstalling only brings back the same DLLs that ask for it.

**Can I switch Resolve to OpenCL or CPU mode to avoid it?**
Not before the first launch. Windows fails while it's loading `Resolve.exe`, which happens before Resolve reads its GPU preferences. With the stub installed, Resolve starts and you can choose OpenCL. Resolve has no CPU-only processing mode.

**I uninstalled an old NVIDIA driver and the error changed from `cuMemAddressReserve` to `nvcuda.dll was not found`. Is that worse?**
No, that's expected. The old driver's outdated `nvcuda.dll` produced the first error, and removing it produces the second. Install the stub.

**Should I download nvcuda.dll from a "DLL download" site or copy it from an NVIDIA driver?**
No. Random DLL sites are a malware risk, and a real driver DLL without NVIDIA hardware is unsupported. The stub is open source, 4 KB, built by GitHub Actions from this repo, and only depends on `kernel32.dll`.

**Does this affect Intel Arc / Intel integrated graphics too?**
Yes. Any Windows PC without an NVIDIA driver hits the same load chain, and the same fix applies.

**Which Resolve versions are affected?**
It's confirmed on DaVinci Resolve 21.2.0.6 (Windows). Resolve 19 doesn't have the `ggml-cuda.dll` dependency. If a later 21.x starts without the stub, Blackmagic has fixed it and you don't need this.

## Build from source

Requirements: Visual Studio 2019/2022 or Build Tools with the **Desktop development with C++** workload.

```bat
build.bat
```

The output is `build\nvcuda.dll`. It depends only on `kernel32.dll`.

### Update the export list for a newer Resolve

`src/nvcuda.def` lists the functions to export. To regenerate it from your own Resolve install (Python 3, no extra packages needed):

```bat
python tools\gen_def.py "C:\Program Files\Blackmagic Design\DaVinci Resolve"
build.bat
```

The script scans every 64-bit binary in the folder and collects all functions they import from `nvcuda.dll`, including delay-loaded ones. Pull requests with updated lists for new Resolve versions are welcome.

## License

[MIT](LICENSE)
