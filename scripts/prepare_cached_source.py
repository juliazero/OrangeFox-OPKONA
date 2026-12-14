#!/usr/bin/env python3
"""Materialize a clean OPKONA source tree from an existing OrangeFox repo cache.

Shares Git objects, never working files. The cache must remain available.
No network sync and no changes to the existing worktrees.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

VENDOR_REV = "1998cfcaca9bb247ea20d587e565676faa281de9"

def run(*args, capture=False):
    return subprocess.run(args, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}).stdout

def relpath(value):
    p = PurePosixPath(value)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError(f"unsafe manifest path: {value}")
    return Path(*p.parts)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("--manifest", type=Path,
                   default=Path(__file__).resolve().parents[1] / "docs/build-source-manifest.xml")
    p.add_argument("--jobs", type=int, default=4)
    p.add_argument("--check-only", action="store_true")
    args = p.parse_args()
    cache, root = args.cache.resolve(), args.root.resolve()
    if root == cache or root.is_relative_to(cache) or cache.is_relative_to(root):
        raise SystemExit("Source cache and new root must be separate")
    manifest = ET.parse(args.manifest).getroot()
    projects, links = {}, []
    for project in manifest.findall("project"):
        path = relpath(project.get("path", project.attrib["name"]))
        rev = project.attrib["revision"]
        if path in projects or not re.fullmatch(r"[0-9a-f]{40}", rev):
            raise ValueError(f"duplicate or unpinned project: {path}")
        projects[path] = rev
        for kind in ("copyfile", "linkfile"):
            for item in project.findall(kind):
                links.append((kind, path / relpath(item.attrib["src"]), relpath(item.attrib["dest"])))
    projects[Path("vendor/recovery")] = VENDOR_REV
    if any(parent in projects for path in projects for parent in path.parents):
        raise ValueError("Nested source projects are not supported")
    for path, rev in projects.items():
        run("git", "-C", str(cache / path), "cat-file", "-e", rev+"^{commit}")
    print(f"PASS: {len(projects)} pinned source repositories available locally", flush=True)
    if args.check_only:
        return
    if root.exists():
        raise SystemExit("Target must not exist; keep any existing build checkout untouched")
    free = shutil.disk_usage(root.parent).free
    if free < 60 * 1024**3:
        raise SystemExit("Need at least 60 GiB free in target filesystem")
    root.mkdir()
    (root / ".opkona-source-incomplete").write_text("OPKONA\n")
    def clone(path, rev):
        dest = root / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        run("git", "clone", "--quiet", "--shared", "--no-checkout", str(cache / path), str(dest))
        run("git", "-C", str(dest), "checkout", "--quiet", "--detach", rev)
        if run("git", "-C", str(dest), "rev-parse", "HEAD", capture=True).strip() != rev:
            raise RuntimeError(f"wrong revision: {path}")
        return path
    with ThreadPoolExecutor(max_workers=max(1, min(args.jobs, 8))) as pool:
        futures = [pool.submit(clone, path, rev) for path, rev in projects.items()]
        for i, f in enumerate(as_completed(futures), 1):
            path = f.result()
            if i % 25 == 0 or i == len(futures):
                print(f"{i}/{len(futures)} source projects; last: {path}", flush=True)
    for kind, src, dest in links:
        source, target = root / src, root / dest
        if not source.exists() or target.exists() or target.is_symlink():
            raise ValueError(f"invalid manifest link/copy: {src} -> {dest}")
        target.parent.mkdir(parents=True, exist_ok=True)
        if kind == "copyfile":
            shutil.copy2(source, target)
        else:
            target.symlink_to(os.path.relpath(source, target.parent))
    (root / ".opkona-build-root").write_text("OPKONA\n")
    (root / ".opkona-source-incomplete").unlink()
    print(f"Clean source checkout ready: {root}", flush=True)

if __name__ == "__main__":
    main()
