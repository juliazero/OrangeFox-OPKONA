"""Copy a verified source-built bundle without overwriting a different revision."""
from pathlib import Path
import shutil
import sys
import tempfile
from package_lineage_kernel import verify_bundle

source, dest = map(Path, sys.argv[1:3])
manifest = verify_bundle(source)
if dest.exists():
    assert verify_bundle(dest) == manifest, "Staged bundle differs; preserve it before replacing"
else:
    with tempfile.TemporaryDirectory(prefix=".lineage-stage-",dir=dest.parent) as tmp:
        stage = Path(tmp)/"bundle"
        shutil.copytree(source,stage)
        assert verify_bundle(stage) == manifest
        stage.rename(dest)
print("OPKONA_LINEAGE_STAGE_PASS")
