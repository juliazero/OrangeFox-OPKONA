#!/usr/bin/env python3
"""Check that the experimental output retained the exact V34 hardware tuple."""
import sys
from pathlib import Path
from audit_reference_images import unpack_image, sha, decompress_ramdisk, cpio_files
from materialize_reference_kernel import COMPONENTS

p = Path(sys.argv[1])
raw, header, components = unpack_image(p)
assert len(raw) <= 104857600, "Recovery partition limit exceeded"
assert header["page_size"] == 4096
for name, digest in COMPONENTS.items():
    assert sha(components[name]) == digest, f"Unexpected {name} in built recovery"
compression, ramdisk = decompress_ramdisk(components["ramdisk"])
expected = sys.argv[2] if len(sys.argv) > 2 else "gzip"
assert expected in ("gzip", "lzma"), f"Unsupported expected compression {expected}"
assert compression == expected, f"Unexpected ramdisk compression {compression}, expected {expected}"
files = cpio_files(ramdisk)
for name in ("system/bin/recovery", "system/etc/recovery.fstab", "system/etc/twrp.flags",
             "system/bin/make-fake-partitions-service.sh"):
    assert name in files, f"Missing {name}"
assert "sbin/foxstart.sh" in files, "OrangeFox startup script missing"
assert files["sbin/foxstart.sh"][0] & 0o111, "OrangeFox startup script not executable"
assert b"wrappedkey_v0" in files["system/etc/recovery.fstab"][1]
assert b"grep -Fq" in files["system/bin/make-fake-partitions-service.sh"][1]
print("PASS: header v2, partition limit, V34 hardware tuple, expected ramdisk files")
