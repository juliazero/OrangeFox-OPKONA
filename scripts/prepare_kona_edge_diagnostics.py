"""Anchor side gestures and remove temporary coordinate diagnostics."""
from pathlib import Path
import sys
def stage(root):
    recovery=Path(root)/"bootable/recovery"
    files={p: p.read_bytes() for p in (recovery/"gui/gesture.cpp",recovery/"gui/pages.cpp",recovery/"minuitwrp/events.cpp")}
    def patch(p,old,new):
        s=p.read_text()
        if new not in s:
            assert s.count(old)==1,(str(p),old,s.count(old))
            p.write_text(s.replace(old,new,1))
    def remove(p,old,new):
        s=p.read_text()
        if new in s:
            assert s.count(new)==1
            p.write_text(s.replace(new,old,1))
        else:
            assert old in s,(p,old)
    try:
        g=recovery/"gui/gesture.cpp"
        patch(g,"\tSetRenderPos(x, y, w, h);","\t// Anchor side hit areas to physical screen edges, independent of theme rounding.\n\tif (w > 0 && w <= gr_fb_width()) {\n\t\tif (mMode == 1) x = gr_fb_width() - w;\n\t\tif (mMode == 2) x = 0;\n\t}\n\tSetRenderPos(x, y, w, h);")
        remove(g,"\t\tmStartX = x;\n\t\tmStartY = y;","\t\tif (mMode == 1 || mMode == 2)\n\t\t\tLOGINFO(\"OPKONA_EDGE: start mode=%d x=%d region=%d..%d\\n\", mMode, x, mRenderX, mRenderX + mRenderW - 1);\n\t\tmStartX = x;\n\t\tmStartY = y;")
        remove(g,"\t\tvibrateLock = true;\n\t\treturn (mAction ?", "\t\tvibrateLock = true;\n\t\tif (mMode == 1 || mMode == 2)\n\t\t\tLOGINFO(\"OPKONA_EDGE: triggered mode=%d dx=%d\\n\", mMode, dx);\n\t\treturn (mAction ?")
        p=recovery/"gui/pages.cpp"
        remove(p,"\t\t\t\tret = mTouchStart->NotifyTouch(state, x, y);\n\t\t\t\tif (ret >= 0)","\t\t\t\tret = mTouchStart->NotifyTouch(state, x, y);\n\t\t\t\tif (x >= gr_fb_width() - 100 && ret >= 0) {\n\t\t\t\t\tint ax, ay, aw, ah;\n\t\t\t\t\tmTouchStart->GetActionPos(ax, ay, aw, ah);\n\t\t\t\t\tLOGINFO(\"OPKONA_EDGE: dispatch x=%d fb=%d type=%s region=%d..%d result=%d\\n\", x, gr_fb_width(), mTouchStart->GetObjectType().c_str(), ax, ax+aw-1, ret);\n\t\t\t\t}\n\t\t\t\tif (ret >= 0)")
        e=recovery/"minuitwrp/events.cpp"
        remove(e,"    *y = (raw_y - p->yi.minimum) * (fb_height - 1) / (p->yi.maximum - p->yi.minimum);","    *y = (raw_y - p->yi.minimum) * (fb_height - 1) / (p->yi.maximum - p->yi.minimum);\n    if (p->x > p->xi.maximum && raw_x == p->xi.maximum)\n        LOGINFO(\"OPKONA_EDGE: normalized raw x=%d max=%d mapped=%d fb=%d\\n\", p->x, p->xi.maximum, *x, fb_width);")
        assert all("OPKONA_EDGE:" not in p.read_text() for p in files)
        print("OPKONA_EDGE_CLEAN_PASS")
    except BaseException:
        for p,data in files.items():p.write_bytes(data)
        raise
if __name__=="__main__":stage(sys.argv[1])
