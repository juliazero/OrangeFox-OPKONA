"""Read-only inventory of userdata FBE configuration from extracted ROM fstabs.

Usage: python3 scripts/audit_fstab.py <fstab> [<fstab> ...]
Does not select a runtime crypto profile or infer actual on-disk fscrypt keys.
"""
import argparse
import json
from pathlib import Path

KEYS = ("fileencryption", "metadata_encryption", "keydirectory")
WRAPPED = ("wrappedkey", "wrappedkey_v0")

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
        options, flags = {}, set()
        for field in fields[3:]:
            for token in field.removeprefix("flags=").replace(";", ",").split(","):
                key, sep, value = token.partition("=")
                if sep and key in KEYS:
                    if key in options and options[key] != value:
                        raise ValueError(f"{path}:{line_no}: conflicting {key}")
                    options[key] = value
                elif not sep and key:
                    flags.add(key)
        encryption = options.get("fileencryption", "")
        parts = encryption.split(":")
        # No explicit version is not evidence of v1: defaults depend on shipping API.
        policy_flags = set(parts[-1].split("+"))
        versions = policy_flags.intersection(("v1", "v2"))
        if len(versions) > 1:
            raise ValueError(f"{path}:{line_no}: conflicting FBE versions")
        version = next(iter(versions), "unspecified")
        metadata_flags = set(options.get("metadata_encryption", "").split(":")[-1].split("+"))
        modes = flags.union(policy_flags).intersection(WRAPPED)
        metadata_modes = flags.union(metadata_flags).intersection(WRAPPED)
        family = ("legacy-ice" if parts[0] == "ice" else
                  "explicit-v2" if version == "v2" else
                  "explicit-v1" if version == "v1" else
                  "unspecified" if encryption else "not-declared")
        rows.append({"line": line_no, "device": device, "fs": fs,
                     "fbe_version": version, "format_family": family,
                     "options": options, "wrappedkey": bool(modes),
                     "wrappedkey_flags": sorted(modes),
                     "metadata_wrappedkey_flags": sorted(metadata_modes),
                     "standalone_wrappedkey": "wrappedkey" in flags,
                     "inlinecrypt": "inlinecrypt" in flags})
    if not rows:
        raise ValueError(f"{path}: no userdata entry")
    return rows

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fstab", type=Path, nargs="+")
    args = parser.parse_args()
    print(json.dumps({str(p): parse(p) for p in args.fstab}, indent=2))
