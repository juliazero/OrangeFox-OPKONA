"""Replay the source transforms against pristine files from a local Git checkout."""
from pathlib import Path
import hashlib
import subprocess
import sys
import tempfile
from prepare_cpu_rendering import FILES, stage

source = Path(sys.argv[1]).resolve() / "bootable/recovery"
with tempfile.TemporaryDirectory(prefix="opkona-render-") as tmp:
    root = Path(tmp)
    recovery = root / "bootable/recovery"
    for rel in FILES:
        path = recovery / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(subprocess.check_output(["git", "-C", str(source), "show", "HEAD:" + rel]))
    def snapshot():
        return {rel: (recovery / rel).read_bytes() for rel in FILES}
    baseline = snapshot()
    stage(root)
    first = snapshot()
    assert b'int gr_cpu_target_fps() {' in first['minuitwrp/graphics.cpp']
    assert b'int drm_cpu_target_fps() {' in first['minuitwrp/graphics_drm.cpp']
    assert b'gr_cpu_target_fps()' in first['gui/gui.cpp']
    assert all(first[rel] != baseline[rel] for rel in FILES), "missing transformation"
    stage(root)
    assert snapshot() == first, "source replay is not idempotent"
    for name in ("test_theme_color_order.py", "test_glyph_clipping.py"):
        subprocess.run([sys.executable, str(Path(__file__).with_name(name)), str(root)], check=True)
    for rel, data in baseline.items():
        (recovery / rel).write_bytes(data)
    broken = recovery / "libpixelflinger/scanline.cpp"
    broken.write_bytes(b"// incompatible source anchor\n")
    before = snapshot()
    try:
        stage(root)
    except subprocess.CalledProcessError:
        assert snapshot() == before, "rollback failed"
    else:
        raise AssertionError("incompatible source did not stop the stage")
    print("PASS: pristine replay, idempotency, rollback; source files:", len(FILES))
    for rel, data in first.items():
        print(hashlib.sha256(data).hexdigest(), rel)
