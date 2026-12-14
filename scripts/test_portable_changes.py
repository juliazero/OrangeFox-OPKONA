#!/usr/bin/env python3
"""Replay the portable changes on pristine source and exercise the real helper."""
from pathlib import Path
import subprocess
import sys
import tempfile
from prepare_backup_diagnostics import stage as backup_stage, HELPER
from prepare_sideload_buffers import stage as buffer_stage, CHANGES

source = Path(sys.argv[1])
with tempfile.TemporaryDirectory(prefix="opkona-portable-") as tmp:
    root = Path(tmp)
    for repo, files in (("bootable/recovery", ["twrpTar.cpp"]), ("system/update_engine", CHANGES)):
        for f in files:
            dest = root / repo / f
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(subprocess.check_output(["git", "-C", str(source / repo), "show", "HEAD:" + f]))
    paths = [root / "bootable/recovery/twrpTar.cpp"] + [root / "system/update_engine" / f for f in CHANGES]
    before = [p.read_bytes() for p in paths]
    backup_stage(root)
    buffer_stage(root)
    after = [p.read_bytes() for p in paths]
    assert all(x != y for x, y in zip(before, after))
    backup_stage(root)
    buffer_stage(root)
    assert [p.read_bytes() for p in paths] == after
    # Compile the exact helper inserted into twrpTar.cpp, not a Python imitation.
    cpp = root / "test.cpp"
    cpp.write_text(r'''
#include <sys/stat.h>
#include <limits.h>
#include <cerrno>
#include <string>
#include <cassert>
#include <fstream>
#include <unistd.h>
''' + HELPER + r'''
int main() {
    struct stat st{};
    std::ofstream("sample") << "backup";
    assert(opkona_backup_lstat("sample", &st) == 0 && S_ISREG(st.st_mode));
    assert(symlink("missing-target", "dangling") == 0);
    assert(opkona_backup_lstat("dangling", &st) == 0 && S_ISLNK(st.st_mode));
    assert(opkona_backup_lstat("not-present", &st) == -1 && errno == ENOENT);
    assert(opkona_backup_lstat("", &st) == -1 && errno == EINVAL);
    assert(opkona_backup_lstat(std::string("a\0b",3), &st) == -1 && errno == EINVAL);
    assert(opkona_backup_lstat(std::string(PATH_MAX,'x'), &st) == -1 && errno == ENAMETOOLONG);
}
''')
    subprocess.run(["c++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(cpp), "-o", str(root / "test")], check=True)
    subprocess.run([str(root / "test")], cwd=root, check=True)
    # Validation must happen before updating any of the three sources.
    for p, original in zip(paths, before):
        p.write_bytes(original)
    paths[-1].write_text("// missing source anchor\n")
    snapshot = [p.read_bytes() for p in paths[1:]]
    try:
        buffer_stage(root)
    except ValueError:
        assert [p.read_bytes() for p in paths[1:]] == snapshot
    else:
        raise AssertionError("Unexpected source accepted")
print("PASS: backup path checks, pristine replay, idempotency, buffer-stage atomic validation")
