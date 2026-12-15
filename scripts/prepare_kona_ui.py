"""Kona UI defaults and portable battery SVG bounds correction."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def stage(root):
    recovery = Path(root) / "bootable/recovery"
    theme = recovery / "gui/theme/portrait_hdpi"
    style = theme / "themes/style.xml"
    dark = theme / "themes/styles/Dark.xml"
    vars = theme / "resources/vars.xml"
    battery = recovery / "gui/battery.cpp"
    originals = {f: f.read_bytes() for f in (style,vars,battery)}
    def replace(text, old, new):
        if new in text:
            return text
        assert text.count(old)==1, old
        return text.replace(old,new,1)
    try:
        # Keep all selectable theme files intact. Existing user styles still win.
        tree=ET.fromstring(dark.read_bytes())
        assert tree.find(".//variable[@name='theme_style']").get("value")=="Dark"
        style.write_bytes(dark.read_bytes())
        v=vars.read_text()
        v=replace(v,'<variable name="center_clock" value="2" persist="1"/>',
                    '<variable name="center_clock" value="1" persist="1"/>')
        assert '<variable name="enable_battery" value="1" persist="1"/>' in v
        ET.fromstring(v)
        vars.write_text(v)
        s=battery.read_text()
        s=replace(s,"#include <string>","#include <string>\n#include <algorithm>")
        s=replace(s,"mFont = NULL;","mFont = NULL;\n\tmCharge = NULL;")
        old="""\t\tif (!finalImage || !finalImage->GetResource())
\t\t\treturn -1;
\t\tgr_blit(finalImage->GetResource(), 0, 0, mRenderW, mRenderH, mRenderX - iconRealX, mRenderY);


\t\tif (!mCharge || !mCharge->GetResource())
\t\t\treturn 0;
\t\tif (mBatteryCharge == 1)
\t\t\tgr_blit(mCharge->GetResource(), 0, 0, mCW, mCH, mCX - iconRealX, mCY);"""
        new="""\t\t// SVG dimensions may round down after scaling. Never sample outside
\t\t// the decoded resource; preserve the percent text even without an icon.
\t\tif (finalImage && finalImage->GetResource()) {
\t\t\tconst int iconW = std::min(mRenderW, finalImage->GetWidth());
\t\t\tconst int iconH = std::min(mRenderH, finalImage->GetHeight());
\t\t\tif (iconW > 0 && iconH > 0)
\t\t\t\tgr_blit(finalImage->GetResource(), 0, 0, iconW, iconH,
\t\t\t\t\tmRenderX - iconRealX + (mRenderW - iconW) / 2,
\t\t\t\t\tmRenderY + (mRenderH - iconH) / 2);
\t\t}
\t\tif (mBatteryCharge == 1 && mCharge && mCharge->GetResource())
\t\t\tgr_blit(mCharge->GetResource(), 0, 0, mCW, mCH, mCX - iconRealX, mCY);"""
        s=replace(s,old,new)
        battery.write_text(s)
        avatar=Path(__file__).with_name("assets")/"maintainer.png"
        assert avatar.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
        (theme/"images/Default/About/maintainer.png").write_bytes(avatar.read_bytes())

    except BaseException:
        for f,data in originals.items():
            f.write_bytes(data)
        raise
    print("OPKONA_UI_PASS: dark default, centered clock, bounded battery SVG")

if __name__=="__main__":
    stage(sys.argv[1])
