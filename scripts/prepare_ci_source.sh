#!/usr/bin/env bash
# Materialize the exact source manifest on a new CI workspace.
set -euo pipefail
tree="$(cd "$(dirname "$0")/.." && pwd)"
root="$(realpath -m "$1")"
[[ ! -e "$root" ]] || { echo "Source checkout already exists" >&2; exit 1; }
mkdir -p "$root"
manifest="$(mktemp -d)"
trap 'rm -rf "$manifest"' EXIT
python3 - "$tree/docs/build-source-manifest.xml" "$manifest/default.xml" <<'PY'
import sys, xml.etree.ElementTree as ET
t=ET.parse(sys.argv[1])
m=t.getroot()
for p in m.findall("superproject"):
    m.remove(p)
ET.SubElement(m,"remote",name="OrangeFox",fetch="https://gitlab.com/OrangeFox")
ET.SubElement(m,"project",name="vendor/recovery",path="vendor/recovery",remote="OrangeFox",
              revision="1998cfcaca9bb247ea20d587e565676faa281de9", **{"clone-depth":"1"})
for p in m.findall("project"):
    p.set("clone-depth","1")
t.write(sys.argv[2],encoding="utf-8",xml_declaration=True)
PY
git -C "$manifest" init -q -b main
git -C "$manifest" add default.xml
git -C "$manifest" -c user.name=opkona-ci -c user.email=opkona-ci@users.noreply.github.com commit -qm 'Pinned OPKONA manifest'
cd "$root"
repo init -u "file://$manifest" -b main --depth=1 --no-clone-bundle --no-tags
repo sync -c -j8 --no-clone-bundle --no-tags --fail-fast
python3 - "$manifest/default.xml" "$root" <<'PY'
import subprocess,sys,xml.etree.ElementTree as ET
from pathlib import Path
root=Path(sys.argv[2])
projects=ET.parse(sys.argv[1]).getroot().findall("project")
for p in projects:
    work=root/p.get("path",p.attrib["name"])
    rev=subprocess.check_output(["git","-C",str(work),"rev-parse","HEAD"],text=True).strip()
    assert rev==p.attrib["revision"],(work,rev,p.attrib["revision"])
print(f"Verified {len(projects)} pinned source revisions")
PY
printf 'OPKONA\n' > "$root/.opkona-build-root"
