"""Prevent reentrant theme application on the OPKONA recovery GUI."""
from pathlib import Path
import sys

ANCHOR = "int PageSet::SetOverlay(Page* page)\n{"
PATCH = ANCHOR + """
    // Do not restart the theme worker on a duplicate overlay request.
    if (page && page == mCurrentOverlay && page->GetName() == "apply_changes") {
        return 0;
    }"""


def stage(root):
    path = Path(root) / "bootable/recovery/gui/pages.cpp"
    source = path.read_text()
    if PATCH not in source:
        if source.count(ANCHOR) != 1:
            raise ValueError(f"Unexpected theme overlay source: {path}")
        path.write_text(source.replace(ANCHOR, PATCH, 1))
    print("OPKONA_THEME_RELOAD_PASS")


if __name__ == "__main__":
    stage(sys.argv[1])
