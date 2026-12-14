"""Stage the OPKONA CPU renderer on a matching OrangeFox 12.1 source tree.

No SDM845 hardware or legacy crypto modifications are applied.
All affected source files are rolled back if an upstream anchor fails.
"""
from pathlib import Path
import subprocess
import sys

FILES = (
    "gui/gui.cpp", "gui/objects.hpp", "gui/scrolllist.cpp",
    "minuitwrp/graphics.cpp", "minuitwrp/graphics_drm.cpp",
    "libpixelflinger/scanline.cpp",
    "minuitwrp/resources.cpp", "gui/nanosvg.hpp", "gui/nanosvg.cpp",
    "gui/resources.cpp", "minuitwrp/truetype.cpp",
)
STAGES = (
    "prepare_cpu_renderer.py", "prepare_cpu_scanlines.py",
    "prepare_cpu_scrolling.py", "prepare_cpu_drm.py",
    "prepare_theme_color_order.py", "prepare_glyph_clipping.py",
)

def stage(root):
    root = Path(root).resolve()
    recovery = root / "bootable/recovery"
    original = {recovery / rel: (recovery / rel).read_bytes() for rel in FILES}
    try:
        for name in STAGES:
            subprocess.run([sys.executable, str(Path(__file__).with_name(name)), str(root)], check=True)
    except BaseException:
        for path, data in original.items():
            path.write_bytes(data)
        raise
    print("OPKONA CPU renderer staged")

if __name__ == "__main__":
    stage(sys.argv[1])
