"""Reject images containing stale libminuitwrp after incremental builds."""
from pathlib import Path
import sys
from audit_reference_images import unpack_image,decompress_ramdisk,cpio_files,sha
p=Path(sys.argv[1])
src=Path(sys.argv[2]).read_bytes()
_,_,parts=unpack_image(p)
_,ramdisk=decompress_ramdisk(parts["ramdisk"])
files=cpio_files(ramdisk)
actual=files["system/lib64/libminuitwrp.so"][1]
assert actual==src, f"Stale packed minui: {sha(actual)} != {sha(src)}"
assert b"OPKONA_EDGE:" not in actual,"Temporary edge diagnostic still packed"
print("OPKONA_MINUI_PACKED_PASS",sha(actual))
