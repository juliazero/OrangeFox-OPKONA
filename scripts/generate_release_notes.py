#!/usr/bin/env python3
"""Generate release notes with commit links, ignoring inherited upstream tags."""
import argparse
from release_version import Release
import subprocess

BASE = "https://github.com/juliazero/OrangeFox-OPKONA"

def git(*args):
    return subprocess.check_output(["git", *args], text=True, encoding="utf-8").strip()

def version(tag):
    if not tag.startswith("v"):
        return None
    try:
        return Release(tag[1:]).version_code
    except ValueError:
        return None

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("--ref", default="HEAD")
    args = parser.parse_args()
    target = version(args.tag)
    if target is None:
        parser.error("Use a vX.Y.Z tag")
    tags = git("tag", "--merged", args.ref).splitlines()
    older = [t for t in tags if version(t) is not None and version(t) < target]
    base = max(older, key=version) if older else "db9d828"
    changes = git("log", "--no-merges", "--format=%H%x09%s", "--reverse", f"{base}..{args.ref}")
    print("## Changelog\n")
    for line in changes.splitlines():
        sha, subject = line.split("\t", 1)
        print(f"- {subject} ([{sha[:7]}]({BASE}/commit/{sha}))")
    if not changes:
        print("- No source changes since the previous release.")
    print(f"\n[Installation instructions]({BASE}/blob/{args.tag}/docs/INSTALLATION.md) | [Validation and limitations]({BASE}/blob/{args.tag}/docs/VALIDATION.md)")
if __name__ == "__main__":
    main()
