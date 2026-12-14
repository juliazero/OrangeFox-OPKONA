#!/usr/bin/env python3
"""Read-only inventory of published OPKONA Android boot v2 reference images."""
import argparse
import gzip
import hashlib
import json
import lzma
from pathlib import Path
import re
import struct
import zlib

def sha(data):
    return hashlib.sha256(data).hexdigest()

def unpack_image(image):
    raw = image.read_bytes()
    if len(raw) < 1660 or raw[:8] != b"ANDROID!":
        raise ValueError(f"{image}: not an Android boot image")
    ks, ka, rs, ra, ss, sa, ta, page, version = struct.unpack_from("<9I", raw, 8)
    if version != 2 or page not in (2048, 4096, 8192, 16384):
        raise ValueError(f"{image}: unsupported header v{version}, page {page}")
    recovery_dtbo_size, recovery_dtbo_offset, header_size, dtb_size, dtb_addr = struct.unpack_from("<IQIIQ", raw, 1632)
    if header_size != 1660:
        raise ValueError(f"{image}: unexpected header size")
    def align(x):
        return (x + page - 1) // page * page
    def take(offset, size):
        if offset < 0 or offset + size > len(raw):
            raise ValueError(f"{image}: component outside image")
        return raw[offset:offset+size]
    kernel = take(page, ks)
    ramdisk_offset = page + align(ks)
    ramdisk = take(ramdisk_offset, rs)
    after_second = ramdisk_offset + align(rs) + align(ss)
    if recovery_dtbo_size:
        if recovery_dtbo_offset != after_second:
            raise ValueError(f"{image}: invalid recovery DTBO offset")
        dtbo = take(recovery_dtbo_offset, recovery_dtbo_size)
    else:
        dtbo = b""
    dtb = take(after_second + align(recovery_dtbo_size), dtb_size)
    cmdline = raw[64:576].split(b"\0", 1)[0] + raw[608:1632].split(b"\0", 1)[0]
    return raw, {"header_version": version, "page_size": page,
                 "kernel_addr": ka, "ramdisk_addr": ra, "tags_addr": ta,
                 "dtb_addr": dtb_addr, "cmdline": cmdline.decode("ascii", "replace")}, {
                 "kernel": kernel, "ramdisk": ramdisk, "dtb": dtb, "dtbo": dtbo}

def decompress_ramdisk(data):
    if data.startswith(b"070701") or data.startswith(b"070702"):
        return "cpio", data
    if data.startswith(b"\x1f\x8b"):
        return "gzip", gzip.decompress(data)
    if data.startswith(b"\xfd7zXZ\x00"):
        return "xz", lzma.decompress(data)
    return "lzma", lzma.decompress(data, format=lzma.FORMAT_ALONE)

def cpio_files(raw):
    """Parse newc without writing paths, creating devices or following links."""
    pos, files = 0, {}
    while True:
        if pos + 110 > len(raw) or raw[pos:pos+6] not in (b"070701", b"070702"):
            raise ValueError(f"invalid newc header at {pos}")
        vals = [int(raw[pos+6+i*8:pos+14+i*8], 16) for i in range(13)]
        size, namesize = vals[6], vals[11]
        pos += 110
        if namesize < 1 or pos + namesize > len(raw) or raw[pos+namesize-1] != 0:
            raise ValueError("invalid cpio name")
        name = raw[pos:pos+namesize-1].decode("utf-8", "surrogateescape")
        pos = (pos + namesize + 3) & ~3
        if pos + size > len(raw):
            raise ValueError("truncated cpio entry")
        if name == "TRAILER!!!":
            return files
        while name.startswith("./"):
            name = name[2:]
        if name in files:
            raise ValueError(f"duplicate cpio name: {name}")
        files[name] = (vals[1], raw[pos:pos+size])
        pos = (pos + size + 3) & ~3

def kernel_version(kernel):
    match = re.search(rb"Linux version [ -~]{10,500}", kernel)
    return match.group().decode("ascii") if match else None

def kernel_config(kernel):
    start = kernel.find(b"IKCFG_ST")
    end = kernel.find(b"IKCFG_ED", start+8) if start >= 0 else -1
    if end < 0:
        return None
    try:
        return gzip.decompress(kernel[start+8:end]).decode("ascii")
    except (OSError, EOFError, zlib.error, UnicodeError):
        return None

def audit(image):
    raw, header, components = unpack_image(image)
    compression, ramdisk = decompress_ramdisk(components["ramdisk"])
    files = cpio_files(ramdisk)
    config = kernel_config(components["kernel"])
    interesting = re.compile(r"(keymaster|keymint|gatekeeper|cryptoeng|qseecom|keystore|fscrypt|vold|libcrypt|libkey|weaver|/recovery$|recovery\.fstab|twrp\.flags|prepdecrypt|fstab\.qcom)", re.I)
    selected = {}
    for name, (mode, content) in sorted(files.items()):
        if interesting.search(name) and mode & 0o170000 in (0o100000, 0o120000):
            selected[name] = {"size": len(content), "sha256": sha(content)}
    config_lines = {}
    for line in (config or "").splitlines():
        if re.search(r"(FS_ENCRYPTION|INLINE_CRYPT|BLK_INLINE|QCOM_ICE|SCSI_UFS_CRYPTO|F2FS_FS|EXT4_FS|EROFS_FS|CRYPTO_ADIANTUM|CRYPTO_XTS|CRYPTO_HCTR2|DRM_MSM|DM_DEFAULT_KEY|DM_CRYPT)", line):
            key = line.split("=", 1)[0] if not line.startswith("# ") else line[2:].split(" ", 1)[0]
            config_lines[key] = line
    configs = {}
    for name, (mode, content) in sorted(files.items()):
        if mode & 0o170000 == 0o100000 and re.search(r"(fstab|twrp\.flags|(?:^|/)(?:default|build|system|prop\.default)\.prop$|(?:^|/)prop\.default$)", name) and len(content) < 300000:
            lines = [line for line in content.decode("utf-8", "replace").splitlines()
                     if re.search(r"(/data\s|/metadata\s|fileencryption|metadata_encryption|wrappedkey|ro\.crypto|ro\.product\.first_api_level|ro\.virtual_ab|ro\.build\.version\.release|ro\.vendor\.build\.security_patch|ro\.build\.version\.security_patch|ro\.build\.version\.sdk)", line)]
            if lines:
                configs[name] = lines
    return {"image": image.name, "image_sha256": sha(raw), "size": len(raw), "header": header,
            "components": {n: {"sha256": sha(data), "size": len(data)} for n, data in components.items()},
            "kernel_version": kernel_version(components["kernel"]), "kernel_config_present": config is not None,
            "kernel_config": config_lines, "ramdisk_compression": compression, "ramdisk_entries": len(files),
            "selected_files": selected, "config_lines": configs}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("images", type=Path, nargs="+")
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    reports = []
    for image in args.images:
        result = audit(image)
        reports.append(result)
        print(f"{image.name}: {result['kernel_version']}; {result['ramdisk_compression']}; {len(result['selected_files'])} selected entries", flush=True)
    args.output.write_text(json.dumps(reports, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
