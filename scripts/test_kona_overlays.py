"""Apply actual compiled Kona overlays to all base DTBs using kernel libfdt.

Offline, no device access. This tests fixup resolution and project identity,
not bootloader selection, electrical hardware or firmware compatibility.
"""
from pathlib import Path
import ctypes as C
import subprocess,sys,tempfile
from package_lineage_kernel import verify_bundle,split_dtb,split_dtbo,root_props,ids,PROJECTS,BASE_NAMES
root,bundle=map(Path,sys.argv[1:3])
manifest=verify_bundle(bundle)
assert manifest.get("clang_target")=="aarch64-linux-gnu"
lib=root/"kernel/oneplus/sm8250-known-good/scripts/dtc/libfdt"
bases=split_dtb((bundle/"dtb.img").read_bytes())
overlays=split_dtbo((bundle/"dtbo.img").read_bytes())
with tempfile.TemporaryDirectory() as d:
    so=Path(d)/"libfdt.so"
    subprocess.run(["cc","-shared","-fPIC","-O2","-include","limits.h","-I"+str(lib),*[str(p) for p in sorted(lib.glob("*.c"))],"-o",str(so)],check=True)
    f=C.CDLL(str(so))
    f.fdt_open_into.argtypes=[C.c_void_p,C.c_void_p,C.c_int]
    f.fdt_overlay_apply.argtypes=[C.c_void_p,C.c_void_p]
    f.fdt_pack.argtypes=[C.c_void_p]
    f.fdt_strerror.argtypes=[C.c_int];f.fdt_strerror.restype=C.c_char_p
    def check(rc):
        assert rc==0,f.fdt_strerror(rc).decode()
    for bname,base in zip(BASE_NAMES,bases):
        for oname,overlay in zip(sorted(PROJECTS),overlays):
            b=C.create_string_buffer(base)
            o=C.create_string_buffer(overlay)
            merged=C.create_string_buffer(len(base)+len(overlay)+1048576)
            check(f.fdt_open_into(b,merged,len(merged)))
            check(f.fdt_overlay_apply(merged,o))
            check(f.fdt_pack(merged))
            raw=merged.raw[:int.from_bytes(merged.raw[4:8],"big")]
            assert set(PROJECTS[oname]).issubset(ids(raw)), (bname,oname,ids(raw))
            props=root_props(raw)
            assert props.get("compatible") and props.get("model")
            model=props["model"].rstrip(b"\0").decode()
            print(f"{bname} + {oname}: PASS {ids(raw)} {model}")
print(f"OPKONA_OVERLAY_APPLY_PASS: {len(bases)*len(overlays)} actual overlays")
