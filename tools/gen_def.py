"""Regenerate src/nvcuda.def from the nvcuda.dll imports of an installed DaVinci Resolve.

Usage:  python tools/gen_def.py ["C:\Program Files\Blackmagic Design\DaVinci Resolve"]

Scans every 64-bit .dll/.exe/.ofx under the folder, collects every function imported
from nvcuda.dll (normal and delay-load imports), and writes src/nvcuda.def.
"""
import os, struct, sys

SPECIAL = {"cuInit", "cuDriverGetVersion", "cuDeviceGetCount", "cuGetErrorString", "cuGetErrorName"}

def load(path):
    b = open(path, "rb").read()
    if b[:2] != b"MZ": return None
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    if b[pe:pe + 4] != b"PE\0\0": return None
    nsec = struct.unpack_from("<H", b, pe + 6)[0]
    optsz = struct.unpack_from("<H", b, pe + 20)[0]
    opt = pe + 24
    if struct.unpack_from("<H", b, opt)[0] != 0x20B: return None  # PE32+ only
    secs = []
    for i in range(nsec):
        vsize, va, rsize, raw = struct.unpack_from("<IIII", b, opt + optsz + i * 40 + 8)
        secs.append((va, max(vsize, rsize), raw))
    return b, opt + 112, secs

def rva2off(secs, rva):
    for va, size, raw in secs:
        if va <= rva < va + size: return rva - va + raw
    raise ValueError("bad rva")

def cstr(b, o): return b[o:b.index(b"\0", o)].decode("ascii")

def nvcuda_imports(path):
    loaded = load(path)
    if not loaded: return set()
    b, dd, secs = loaded
    found = set()
    for idx, size in ((1, 20), (13, 32)):  # import table, delay-import table
        rva = struct.unpack_from("<I", b, dd + idx * 8)[0]
        if not rva: continue
        o = rva2off(secs, rva)
        while True:
            e = struct.unpack_from("<5I" if size == 20 else "<8I", b, o)
            if not any(e): break
            name = cstr(b, rva2off(secs, e[3] if size == 20 else e[1]))
            if name.lower() == "nvcuda.dll":
                thunk = (e[0] or e[4]) if size == 20 else e[4]
                t = rva2off(secs, thunk)
                while True:
                    v = struct.unpack_from("<Q", b, t)[0]
                    if not v: break
                    if not v >> 63:  # skip ordinal imports
                        found.add(cstr(b, rva2off(secs, v & 0x7FFFFFFF) + 2))
                    t += 8
            o += size
    return found

def main():
    root = sys.argv[1] if len(sys.argv) > 1 else r"C:\Program Files\Blackmagic Design\DaVinci Resolve"
    funcs, users = set(), set()
    for d, _, files in os.walk(root):
        for f in files:
            if f.lower().endswith((".dll", ".exe", ".ofx")):
                p = os.path.join(d, f)
                try: got = nvcuda_imports(p)
                except Exception: continue
                if got: users.add(os.path.relpath(p, root)); funcs |= got
    funcs |= {"cuGetErrorName"}
    out = os.path.join(os.path.dirname(__file__), "..", "src", "nvcuda.def")
    with open(out, "w", newline="\n") as fh:
        fh.write("LIBRARY nvcuda\nEXPORTS\n")
        for fn in sorted(funcs):
            fh.write(f"  {fn}=stub_{fn}\n" if fn in SPECIAL else f"  {fn}=stub_generic\n")
    print("importers:", ", ".join(sorted(users)))
    print(f"{len(funcs)} exports written to {os.path.normpath(out)}")

if __name__ == "__main__":
    main()
