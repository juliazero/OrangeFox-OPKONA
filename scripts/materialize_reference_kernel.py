#!/usr/bin/env python3
"""Materialize the verified V34 kernel for a private experimental build."""
import argparse
from pathlib import Path
from audit_reference_images import unpack_image, sha, decompress_ramdisk, cpio_files

IMAGE_SHA = "2c3a91705560b918d6a35e4948fa0f4270cf3756e5dcb88ccf3d7459d60175f5"
COMPONENTS = {
    "kernel": "788be2c62da9d2760445808dc4cbe2c8f380a3900c650a423ed093b511f2fa87",
    "dtb": "ffa5b5086f60af6483e8aab69a75c195fcf0f93828698a224abd87d2d960dc02",
    "dtbo": "72f95410830d9e81100f74973b0a0277bd2ca58ee32f476935befb95853d45ef",
}

def stage(image, tree, check_only=False):
    raw, header, components = unpack_image(image)
    if sha(raw) != IMAGE_SHA:
        raise ValueError("Not the pinned V34 release image")
    for name, digest in COMPONENTS.items():
        if sha(components[name]) != digest:
            raise ValueError(f"{name} checksum mismatch")
    if components["kernel"][56:60] != b"ARM\x64":
        raise ValueError("Expected uncompressed ARM64 Image")
    for name in ("dtb", "dtbo"):
        if sha((tree / "prebuilt" / (name + ".img")).read_bytes()) != COMPONENTS[name]:
            raise ValueError(f"Device tree {name} differs from V34")
    _, ramdisk = decompress_ramdisk(components["ramdisk"])
    modules = [name for name, (mode, _) in cpio_files(ramdisk).items()
               if name.endswith(".ko") and mode & 0o170000 == 0o100000]
    if modules:
        raise ValueError(f"V34 contains kernel modules: {modules}; audit them before building")
    if not check_only:
        dest = tree / "prebuilt/Image"
        if dest.exists() and sha(dest.read_bytes()) != COMPONENTS["kernel"]:
            raise ValueError("Refusing to overwrite an unrelated kernel")
        dest.write_bytes(components["kernel"])
    print("Verified V34 kernel, DTB, DTBO; no ramdisk kernel modules")

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("image", type=Path)
    p.add_argument("tree", type=Path)
    p.add_argument("--check-only", action="store_true")
    args = p.parse_args()
    stage(args.image, args.tree, args.check_only)
