#!/usr/bin/env python3
"""Build a verified, inseparable Image/DTB/DTBO bundle from pinned Lineage source."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

from audit_reference_images import kernel_config, kernel_version, sha

REVISION = "9a15643e7397578ccbc356a20e9cc25c02e114f6"
EXACT_REVISION = "078365e5318de0a30a41f9707070b610bcd20f13"
PROFILES = {
    REVISION: ("sm8250", "out-kernel-lineage24-clang20", "Linux version 4.19.325-cip137-st21-OrangeFox-Kona", "clang version 20.0.0"),
    EXACT_REVISION: ("sm8250-known-good", "out-kernel-lineage24-exact", "Linux version 4.19.325-cip136-st20-perf-g078365e5318d", "clang version 22.0.2"),
}
BASE_NAMES = ("kona-v2.1.dtb", "kona-v2.dtb", "kona.dtb")
PROJECTS = {
    "kona-instantnoodle-overlay.dtbo": (19821, 19855),
    "kona-instantnoodlep-overlay.dtbo": (19811,),
    "kona-kebab-overlay.dtbo": (19805, 20809),
    "kona-lemonades-overlay.dtbo": (20828,),
}
ALL_PROJECTS = tuple(sorted(x for ids in PROJECTS.values() for x in ids))
FILES = {"kernel": "Image", "dtb": "dtb.img", "dtbo": "dtbo.img"}
REQUIRED = (
    "RD_GZIP", "RD_LZMA", "IKCONFIG", "DRM", "DRM_OPLUS_NOTIFY",
    "TOUCHPANEL_OPLUS", "EXT4_FS", "F2FS_FS", "EROFS_FS",
    "FS_ENCRYPTION", "FS_ENCRYPTION_INLINE_CRYPT", "BLK_INLINE_ENCRYPTION",
    "SCSI_UFS_CRYPTO", "SCSI_UFS_CRYPTO_QTI", "DM_DEFAULT_KEY", "QSEECOM",
    "USB_CONFIGFS_F_FS", "USB_CONFIGFS_F_MTP", "BUILD_ARM64_DT_OVERLAY",
)

def root_props(raw):
    hdr = struct.unpack_from(">10I", raw)
    magic, total, soff, stroff, _, version, _, _, strsize, ssize = hdr
    assert magic == 0xd00dfeed and total == len(raw) and version >= 17
    assert soff + ssize <= total and stroff + strsize <= total
    strings = raw[stroff:stroff+strsize]
    off, depth, props = soff, 0, {}
    limit = soff + ssize
    while off < limit:
        token, = struct.unpack_from(">I", raw, off)
        off += 4
        if token == 1: # BEGIN_NODE
            end = raw.index(b"\0", off, limit)
            off = (end + 4) & ~3
            depth += 1
        elif token == 2: # END_NODE
            depth -= 1
        elif token == 3: # PROP
            n, nameoff = struct.unpack_from(">2I", raw, off)
            off += 8
            assert off+n <= limit and nameoff < len(strings)
            name = strings[nameoff:strings.index(b"\0", nameoff)].decode("ascii")
            if depth == 1:
                assert name not in props
                props[name] = raw[off:off+n]
            off = (off+n+3) & ~3
        elif token == 4: # NOP
            pass
        elif token == 9: # END
            assert depth == 0
            return props
        else:
            raise ValueError(f"Unknown FDT token {token}")
    raise ValueError("Missing FDT END")

def ids(blob):
    props = root_props(blob)
    raw = props["oplus,dtsi_no"]
    assert len(raw) % 4 == 0
    return tuple(sorted(struct.unpack(f">{len(raw)//4}I", raw)))

def split_dtb(raw):
    pos = 0
    entries = []
    while pos < len(raw):
        magic, size = struct.unpack_from(">2I", raw, pos)
        assert magic == 0xd00dfeed and 40 <= size <= len(raw)-pos
        entries.append(raw[pos:pos+size])
        pos += size
    assert pos == len(raw)
    return entries

def split_dtbo(raw):
    magic, total, hsize, esize, count, off, page, version = struct.unpack_from(">8I", raw)
    assert (magic, total, hsize, esize, page, version) == (0xd7b7ab1e, len(raw), 32, 32, 4096, 0)
    assert off >= hsize and off+count*esize <= len(raw)
    entries = []
    prev_end = off+count*esize
    for i in range(count):
        size, start, *rest = struct.unpack_from(">8I", raw, off+i*esize)
        assert prev_end <= start and size >= 40 and start+size <= total
        assert all(x == 0 for x in rest)
        entries.append(raw[start:start+size])
        prev_end = start+size
    return entries

def verify_tuple(parts, revision=REVISION):
    image = parts["kernel"]
    assert image[56:60] == b"ARM\x64", "Not an uncompressed arm64 Image"
    version = kernel_version(image)
    assert version and version.startswith(PROFILES[revision][2]) and PROFILES[revision][3] in version, version
    config = kernel_config(image)
    assert config, "Missing embedded kernel configuration"
    lines = set(config.splitlines())
    missing = [k for k in REQUIRED if f"CONFIG_{k}=y" not in lines]
    assert not missing, f"Missing built-in recovery requirements: {missing}"
    base = split_dtb(parts["dtb"])
    assert len(base) == len(BASE_NAMES)
    for blob in base:
        assert ids(blob) == ALL_PROJECTS
    overlays = split_dtbo(parts["dtbo"])
    assert len(overlays) == len(PROJECTS)
    assert [ids(x) for x in overlays] == [tuple(sorted(v)) for _, v in sorted(PROJECTS.items())]
    assert len(parts["dtbo"]) <= 25165824
    return version, sha(config.encode("ascii"))

def verify_bundle(bundle):
    bundle = Path(bundle)
    manifest = json.loads((bundle/"manifest.json").read_text())
    revision = manifest["source_revision"]
    assert revision in PROFILES
    parts = {kind: (bundle/name).read_bytes() for kind,name in FILES.items()}
    for k,data in parts.items():
        assert manifest["components"][k] == {"sha256": sha(data), "size": len(data)}, k
    version, cfg_hash = verify_tuple(parts, revision)
    assert manifest["kernel_version"] == version
    assert manifest["embedded_config_sha256"] == cfg_hash
    return manifest

def create(root, dest, revision=REVISION, gnu=False):
    source_name, out_name, _, _ = PROFILES[revision]
    if gnu:
        assert revision == EXACT_REVISION
        out_name = "out-kernel-lineage24-exact-gnu"
        cmd = (root/out_name/"arch/arm64/kernel/.head.o.cmd").read_text().splitlines()[0]
        assert "--target=aarch64-linux-gnu " in cmd
    src = root/"kernel/oneplus"/source_name
    out = root/out_name
    head = subprocess.check_output(["git","-C",str(src),"rev-parse","HEAD"],text=True).strip()
    assert head == revision
    subprocess.run(["git","-C",str(src),"diff","--quiet","HEAD","--"],check=True)
    assert not dest.exists(), f"Bundle already exists: {dest}"
    dt = out/"arch/arm64/boot/dts/vendor/oplus"
    image = out/"arch/arm64/boot/Image"
    assert image.is_file()
    assert (out/"vmlinux").is_file()
    base = [dt/n for n in BASE_NAMES]
    overlay = [dt/n for n in sorted(PROJECTS)]
    for name in base+overlay:
        assert name.is_file(), name
    # Stage into a new directory and publish only after validation.
    dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".lineage-bundle-",dir=dest.parent) as tmp:
        stage = Path(tmp)/"bundle"
        stage.mkdir()
        (stage/"Image").write_bytes(image.read_bytes())
        (stage/"dtb.img").write_bytes(b"".join(x.read_bytes() for x in base))
        subprocess.run([sys.executable,str(root/"system/libufdt/utils/src/mkdtboimg.py"),
                        "create",str(stage/"dtbo.img"),"--page_size=4096",*[str(x) for x in overlay]],check=True)
        parts = {kind:(stage/name).read_bytes() for kind,name in FILES.items()}
        assert split_dtb(parts["dtb"]) == [x.read_bytes() for x in base]
        assert split_dtbo(parts["dtbo"]) == [x.read_bytes() for x in overlay]
        version, cfg_hash = verify_tuple(parts, revision)
        manifest = {"source_revision":revision,"kernel_version":version,
                    "embedded_config_sha256":cfg_hash,
                    "components":{k:{"sha256":sha(v),"size":len(v)} for k,v in parts.items()},
                    "dtb_order":list(BASE_NAMES),"dtbo_order":list(sorted(PROJECTS)),
                    "projects":PROJECTS}
        if gnu:
            manifest["clang_target"] = "aarch64-linux-gnu"
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        verify_bundle(stage)
        stage.rename(dest)
    print(json.dumps(manifest,indent=2))
    print("OPKONA_LINEAGE_BUNDLE_PASS")

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root",type=Path)
    ap.add_argument("bundle",type=Path)
    ap.add_argument("--verify-only",action="store_true")
    ap.add_argument("--exact",action="store_true")
    ap.add_argument("--gnu",action="store_true",help="Package the exact-source GNU target build")
    args = ap.parse_args()
    if args.verify_only:
        print(json.dumps(verify_bundle(args.bundle),indent=2))
    else:
        create(args.root,args.bundle,EXACT_REVISION if args.exact or args.gnu else REVISION,gnu=args.gnu)
