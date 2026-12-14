#!/usr/bin/env python3
"""Compare pinned public recovery donor configurations and a stock hash list.

This is an offline inventory, not a runtime decryption policy selector.
No vendor files are copied into a build.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from collections import defaultdict
from audit_fstab import parse
from audit_reference_images import unpack_image, decompress_ramdisk, cpio_files, sha

CONFIG_KEYS = (
    "TW_USE_FSCRYPT_POLICY", "OF_DEFAULT_KEYMASTER_VERSION",
    "TW_FORCE_KEYMASTER_VER", "OF_NO_KEYMASTER_VER_4X",
    "ro.product.first_api_level", "PRODUCT_SHIPPING_API_LEVEL",
    "PLATFORM_VERSION", "PLATFORM_SECURITY_PATCH", "VENDOR_SECURITY_PATCH",
    "TW_MAX_BRIGHTNESS", "TW_DEFAULT_BRIGHTNESS", "TW_Y_OFFSET", "TW_H_OFFSET",
)
CONFIG_RE = re.compile(r"^(?:export\s+)?(" + "|".join(re.escape(k) for k in CONFIG_KEYS)
                       + r")\s*(?::=|\?=|=)\s*(.*?)\s*$")

def read_settings(path):
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = CONFIG_RE.match(line.split("#", 1)[0].strip())
        if m:
            out[m.group(1)] = m.group(2).strip('"')
    return out

def metadata_flags(path):
    rows = []
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        f = line.split("#", 1)[0].split()
        if len(f) < 3 or "/metadata" not in f[:2]:
            continue
        tokens = [t for part in f[3:] for t in part.removeprefix("flags=").replace(";", ",").split(",")]
        rows.append({"wrappedkey": "wrappedkey" in tokens,
                     "metadata_encryption": [t for t in tokens if t.startswith("metadata_encryption=")]})
    return rows

def donor_report(path):
    provenance = json.loads((path / "provenance.json").read_text(encoding="utf-8-sig"))
    assert re.fullmatch(r"[0-9a-f]{40}", provenance["rev"])
    files = {}
    for file in sorted(path.rglob("*")):
        if not file.is_file() or file.name not in ("BoardConfig.mk", "system.prop", "vendorsetup.sh",
                                                   "recovery.fstab", "twrp.flags"):
            continue
        entry = {"sha256": sha(file.read_bytes())}
        if file.name in ("recovery.fstab", "twrp.flags"):
            try:
                entry["userdata"] = parse(file)
            except ValueError as e:
                if not str(e).endswith("no userdata entry"):
                    raise
                entry["userdata"] = []
            entry["metadata"] = metadata_flags(file)
        else:
            entry["settings"] = read_settings(file)
        files[file.relative_to(path).as_posix()] = entry
    assert "BoardConfig.mk" in files
    assert any(v.get("userdata") for v in files.values())
    fams = sorted({row["format_family"] for v in files.values() for row in v.get("userdata", [])
                   if row["format_family"] != "not-declared"})
    return {"id": provenance["id"], "repository": provenance["repo"], "revision": provenance["rev"],
            "families": fams, "mixed_fstab_families": len(fams) > 1, "files": files}

def compare_hashes(list_file, image):
    raw, _, components = unpack_image(image)
    _, ramdisk = decompress_ramdisk(components["ramdisk"])
    entries = cpio_files(ramdisk)
    by_name = defaultdict(list)
    for name, (mode, content) in entries.items():
        if mode & 0o170000 == 0o100000:
            by_name[PurePosixPath(name).name].append((name, sha(content)))
    results = []
    for line in list_file.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, path = line.split(None, 1)
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or not path.startswith("/"):
            raise ValueError(f"Malformed donor hash entry: {line}")
        candidates = sorted(by_name[PurePosixPath(path).name])
        matches = [name for name, value in candidates if value == digest]
        results.append({"stock_path": path, "stock_sha256": digest,
                        "status": "match" if matches else "different" if candidates else "absent",
                        "matches": matches, "ramdisk_candidates": [{"path": n, "sha256": v} for n, v in candidates]})
    summary = {k: sum(r["status"] == k for r in results) for k in ("match", "different", "absent")}
    return {"reference_image": image.name, "reference_sha256": sha(raw),
            "stock_hash_provenance": "Donor-reported hashes from IN2015 OxygenOS 13.1.0.593; not independently extracted from stock OTA",
            "match_method": "basename plus exact SHA-256; same basename alone does not establish ABI equivalence",
            "summary": summary, "files": results}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("donors", type=Path)
    p.add_argument("image", type=Path)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    reports = [donor_report(d) for d in sorted(args.donors.iterdir())
               if d.is_dir() and (d / "provenance.json").exists()]
    if len(reports) != 8:
        raise SystemExit(f"Expected eight pinned donor trees, got {len(reports)}")
    hashes = compare_hashes(args.donors / "op8-trops-oos13/proprietary-files-recovery.sha256", args.image)
    result = {"donors": reports, "stock_hash_comparison": hashes}
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    for d in reports:
        print(d["id"], ", ".join(d["families"]), "MIXED" if d["mixed_fstab_families"] else "")
    print("Stock hash comparison:", hashes["summary"])
