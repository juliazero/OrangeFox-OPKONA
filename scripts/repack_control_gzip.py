#!/usr/bin/env python3
"""Repack the verified control image using gzip -6, preserving its payload and AVB properties."""
import gzip
import re
import struct
import subprocess
import sys
import tempfile
from pathlib import Path
from audit_reference_images import unpack_image, decompress_ramdisk, kernel_config
from materialize_reference_kernel import COMPONENTS
import hashlib

original, out, host = map(Path, sys.argv[1:4])
raw, hdr, parts = unpack_image(original)
assert struct.unpack_from("<I", raw, 24)[0] == 0, "Unexpected second-stage payload"
assert len(raw) == 104857600
assert all(hashlib.sha256(parts[k]).hexdigest() == v for k,v in COMPONENTS.items())
assert "CONFIG_RD_GZIP=y" in kernel_config(parts["kernel"]).splitlines()
kind, cpio = decompress_ramdisk(parts["ramdisk"])
assert kind == "lzma"
avb = host / "avbtool"
mkbootimg = host / "mkbootimg"
def run(*args, capture=False):
    return subprocess.check_output([str(a) for a in args], text=True) if capture else subprocess.run([str(a) for a in args], check=True)
with tempfile.TemporaryDirectory(prefix='opkona-avb-') as d:
    reference = Path(d) / 'recovery.img'
    reference.write_bytes(raw)
    run(avb, "verify_image", "--image", reference)
info = run(avb, "info_image", "--image", original, capture=True)
assert re.search(r"^Algorithm:\s+NONE$",info,re.M)
assert re.search(r"^\s+Partition Name:\s+recovery$",info,re.M)
props = dict(re.findall(r"^\s+Prop: ([^ ]+) -> '([^']*)'$", info, re.M))
assert set(props) == {"com.android.build.recovery.fingerprint", "com.android.build.boot.os_version", "com.android.build.boot.security_patch"}
with tempfile.TemporaryDirectory(prefix="opkona-gzip-") as directory:
    tmp = Path(directory)
    for k in ("kernel","dtb","dtbo"):
        (tmp/k).write_bytes(parts[k])
    packed = gzip.compress(cpio, compresslevel=6, mtime=0)
    (tmp/"ramdisk").write_bytes(packed)
    target=tmp/"recovery.img"
    args=[mkbootimg,"--kernel",tmp/"kernel","--ramdisk",tmp/"ramdisk","--dtb",tmp/"dtb",
          "--recovery_dtbo",tmp/"dtbo","--cmdline",hdr["cmdline"],"--base","0",
          "--pagesize",hdr["page_size"],"--header_version","2",
          "--kernel_offset",hex(hdr["kernel_addr"]),"--ramdisk_offset",hex(hdr["ramdisk_addr"]),
          "--tags_offset",hex(hdr["tags_addr"]),"--dtb_offset",hex(hdr["dtb_addr"]),
          "--second_offset",hex(struct.unpack_from("<I",raw,28)[0]),
          "--board",raw[48:64].split(b"\0",1)[0].decode("ascii"),
          "--os_version",props["com.android.build.boot.os_version"],
          "--os_patch_level",props["com.android.build.boot.security_patch"],"--output",target]
    run(*args)
    payload=target.stat().st_size
    maxsize=int(run(avb,"add_hash_footer","--partition_size",len(raw),"--calc_max_image_size",capture=True))
    assert payload <= maxsize
    args=[avb,"add_hash_footer","--image",target,"--partition_size",len(raw),"--partition_name","recovery","--algorithm","NONE"]
    for k,v in props.items():
        args.extend(["--prop",k+":"+v])
    run(*args)
    run(avb,"verify_image","--image",target)
    newer, newhdr, newparts=unpack_image(target)
    assert len(newer)==len(raw) and newhdr==hdr
    assert newer[44:64] == raw[44:64]
    assert all(newparts[k]==parts[k] for k in COMPONENTS)
    assert decompress_ramdisk(newparts["ramdisk"]) == ("gzip",cpio)
    run(sys.executable,Path(__file__).with_name("verify_build_image.py"),target,"gzip")
    assert not out.exists(), "Refusing to overwrite an existing output"
    out.write_bytes(newer)
    print("GZIP -6 ramdisk:",len(packed),"bytes; unpadded image:",payload,"bytes; AVB max:",maxsize)
    print("SHA256:",hashlib.sha256(newer).hexdigest())
