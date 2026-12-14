"""Read-only inventory of userdata FBE configuration from extracted ROM fstabs.

Usage: python3 scripts/audit_fstab.py <fstab> [<fstab> ...]
Does not select a runtime crypto profile or infer actual on-disk fscrypt keys.
"""
import argparse
import json
from pathlib import Path

KEYS = ("fileencryption", "metadata_encryption", "keydirectory")
def parse(path):
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        fields = line.split("#", 1)[0].split()
        if len(fields) < 3:
            continue
        if fields[0] == "/data":
            fs, device = fields[1:3]
        elif fields[1] == "/data":
            device, fs = fields[0], fields[2]
        else:
            continue
        options = {}
        for field in fields[3:]:
            for token in field.removeprefix("flags=").replace(";", ",").split(","):
                key, sep, value = token.partition("=")
                if sep and key in KEYS:
                    if key in options and options[key] != value:
                        raise ValueError(f"{path}:{line_no}: conflicting {key}")
                    options[key] = value
        encryption = options.get("fileencryption", "")
        parts = encryption.split(":")
        # No explicit version is not evidence of v1: defaults depend on shipping API.
        version = next((flag for flag in parts[-1].split("+") if flag in ("v1", "v2")), "unspecified")
        rows.append({"line": line_no, "device": device, "fs": fs,
                     "fbe_version": version, "options": options,
                     "wrappedkey": any(flag in encryption.split(":")[-1].split("+")
                                       for flag in ("wrappedkey", "wrappedkey_v0"))})
    if not rows:
        raise ValueError(f"{path}: no userdata entry")
    return rows

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fstab", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps({str(p): parse(p) for p in args.fstab}, indent=2))
