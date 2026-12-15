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
if len(sys.argv) > 3:
    from package_lineage_kernel import verify_bundle, verify_tuple
    bundle = verify_bundle(Path(sys.argv[3]))
    verify_tuple(components,bundle["source_revision"])
    expected_parts = {k:v["sha256"] for k,v in bundle["components"].items()}
else:
    expected_parts = COMPONENTS
for name, digest in expected_parts.items():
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
assert b"on early-boot" in files["init.recovery.qcom.rc"][1]
assert b"/system/bin/sh /system/bin/opkona-first-api.sh" in files["init.recovery.qcom.rc"][1]
assert b"resetprop ro.product.first_api_level 29" in files["system/bin/opkona-first-api.sh"][1]
assert b"ro.product.first_api_level=30" in files["prop.default"][1]
assert b"grep -Fq" in files["system/bin/make-fake-partitions-service.sh"][1]
init = files["system/etc/init/hw/init.rc"][1]
assert b"on property:sys.usb.config=fastboot\n    start health-hal-2-1\n    start fastbootd" in init
assert b"write /config/usb_gadget/g1/idProduct 0xD00D\n    write /config/usb_gadget/g1/configs/b.1/strings/0x409/configuration \"fastboot\"" in init
assert b"service health-hal-2-1 " in files["system/etc/init/android.hardware.health@2.1-service.rc"][1]
assert "system/bin/android.hardware.health@2.1-service" in files
print("OPKONA_FASTBOOTD_PACKED_PASS")
asset = Path(__file__).with_name("assets")/"opkona-reflash.sh"
assert files["sbin/opkona-reflash.sh"][1] == asset.read_bytes()
assert files["sbin/opkona-reflash.sh"][0] & 0o111
recovery = files["system/bin/recovery"][1]
for command in (b"/sbin/opkona-reflash.sh capture", b"/sbin/opkona-reflash.sh restore",
                b"/sbin/opkona-reflash.sh manual", b"ROM was installed, but recovery reinstall failed."):
    assert command in recovery, f"Missing compiled reinstall path: {command}"
print("OPKONA_REFLASH_PACKED_PASS")
print("PASS: header v2, partition limit, verified hardware tuple, expected ramdisk files")
