#!/usr/bin/env python3
"""Repair the pinned source's libzstd visibility for update_engine_sideload."""
from pathlib import Path
import sys

p = Path(sys.argv[1]) / "external/zstd/Android.bp"
s = p.read_text()
a = s.index('    name: "libzstd",')
z = s.index("\n}\n", a)
block = s[a:z]
old = '        "//system/logging/logd:__subpackages__",\n'
new = old + '        "//system/update_engine:__subpackages__",\n'
if new in block:
    print("libzstd update_engine visibility already staged")
elif block.count(old) == 1 and '"//system/update_engine' not in block:
    p.write_text(s[:a] + block.replace(old, new, 1) + s[z:])
    print("libzstd update_engine visibility staged")
else:
    raise SystemExit("Unexpected libzstd visibility configuration")
