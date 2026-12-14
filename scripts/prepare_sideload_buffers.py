#!/usr/bin/env python3
"""Port the OP6xT update_engine buffer tuning without device-specific patches."""
from pathlib import Path
import sys

CHANGES = {
    "common/file_fetcher.cc": ("size_t kReadBufferSize = 16 * 1024;", "constexpr size_t kReadBufferSize = 256 * 1024;"),
    "payload_consumer/xz_extent_writer.cc": ("kOutputBufferLength = 16 * 1024;", "kOutputBufferLength = 256 * 1024;"),
    "payload_consumer/bzip_extent_writer.cc": ("kOutputBufferLength = 16 * 1024;", "kOutputBufferLength = 256 * 1024;"),
}

def stage(root):
    root = Path(root) / "system/update_engine"
    pending = {}
    for rel, (old, new) in CHANGES.items():
        p = root / rel
        s = p.read_text()
        if s.count(new) == 1 and old not in s:
            continue
        if s.count(old) != 1 or new in s:
            raise ValueError(f"Unexpected update_engine source: {rel}")
        pending[p] = s.replace(old, new, 1)
    for p, s in pending.items():
        p.write_text(s)
    print("OPKONA sideload buffer stage:", len(pending), "files updated")

if __name__ == "__main__":
    stage(sys.argv[1])
