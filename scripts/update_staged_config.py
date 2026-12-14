"""Update the two build configuration files without re-extracting vendor blobs."""
from pathlib import Path
import subprocess
import sys

repo, stage = map(Path, sys.argv[1:3])
old, new = sys.argv[3:5]
updates = {}
for rel in ("BoardConfig.mk", "vendorsetup.sh"):
    def blob(commit):
        return subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{rel}"])
    before, after = blob(old), blob(new)
    target = stage / rel
    if target.read_bytes() != before:
        raise SystemExit(f"Refusing to overwrite locally modified {target}")
    if before != after:
        updates[target] = after
for path, data in updates.items():
    temp = path.with_name(path.name + ".opkona-new")
    temp.write_bytes(data)
    temp.chmod(path.stat().st_mode)
    temp.replace(path)
    print("Updated", path.name)
