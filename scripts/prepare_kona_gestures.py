"""Improve edge swipe recognition without changing touchscreen firmware settings."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def stage(root):
    recovery=Path(root)/"bootable/recovery"
    navbar=recovery/"gui/theme/portrait_hdpi/pages/templates/navbar.xml"
    header=recovery/"gui/objects.hpp"
    source=recovery/"gui/gesture.cpp"
    originals={p:p.read_bytes() for p in (navbar,header,source)}
    def replace(s,a,b,n=1):
        # Diagnostic builds insert a log at touch-down inside the already
        # staged gesture block. Verify the original block after removing
        # exactly that optional instrumentation, without changing the file.
        diagnostic = ('\t\tif (mMode == 1 || mMode == 2)\n'
                      '\t\t\tLOGINFO("OPKONA_EDGE: start mode=%d x=%d region=%d..%d\\n", mMode, x, mRenderX, mRenderX + mRenderW - 1);\n')
        if b in s or b in s.replace(diagnostic, ""):
            return s
        assert s.count(a)==n,(a,s.count(a))
        return s.replace(a,b)
    try:
        # Wider starting region tolerates controller edge rejection.
        s=navbar.read_text()
        s=replace(s,'x="1032" y="%ab_h%" w="48"','x="984" y="%ab_h%" w="96"',2)
        s=replace(s,'x="0" y="%ab_h%" w="48"','x="0" y="%ab_h%" w="96"',2)
        s=replace(s,'side="1" sense="200"','side="1" sense="120"',2)
        s=replace(s,'side="2" sense="200"','side="2" sense="120"',2)
        ET.fromstring(s)
        navbar.write_text(s)
        s=header.read_text()
        s=replace(s,"\tbool vibrateLock;\n\tint mMode;","\tbool vibrateLock = true;\n\tint mStartX = 0;\n\tint mStartY = 0;\n\tint mMode;")
        header.write_text(s)
        s=source.read_text()
        s=replace(s,'''	if (state == TOUCH_START)
		vibrateLock = false; //Execute gesture action only one time

	if ((
		(mMode == 0 && y < mRenderY - mSensetivity && y > center) ||
		(mMode == 1 && x < mRenderX - mSensetivity) ||
		(mMode == 2 && x > mRenderX + mSensetivity + mRenderW) ||
		(mMode == 3 && y > mRenderY + mSensetivity + mRenderH && y < center)
		) && !vibrateLock)  {''','''	if (state == TOUCH_START) {
		mStartX = x;
		mStartY = y;
		vibrateLock = false;
		return 0;
	}

	// Measure actual horizontal travel from the touch-down point.
	// Reject vertical scrolling even when it starts inside the edge zone.
	const int dx = x - mStartX;
	const int dy = y - mStartY;
	const bool horizontal = abs(dx) > abs(dy);
	if ((
		(mMode == 0 && y < mRenderY - mSensetivity && y > center) ||
		(mMode == 1 && horizontal && dx <= -mSensetivity) ||
		(mMode == 2 && horizontal && dx >= mSensetivity) ||
		(mMode == 3 && y > mRenderY + mSensetivity + mRenderH && y < center)
		) && !vibrateLock)  {''')
        source.write_text(s)
        # Both keyboard and ordinary navigation templates must agree.
        for mode,x in (("1","984"),("2","0")):
            gestures=[g for g in ET.fromstring(navbar.read_bytes()).iter("gesture")
                      if g.find("settings") is not None and g.find("settings").get("side")==mode]
            assert len(gestures)==2
            assert all(g.find("placement").get("x")==x and g.find("placement").get("w")=="96"
                       and g.find("settings").get("sense")=="120" for g in gestures)
        print("OPKONA_EDGE_GESTURE_PASS: mirrored 96px regions, 120px travel, horizontal direction guard")
    except BaseException:
        for p,data in originals.items():
            p.write_bytes(data)
        raise

if __name__=="__main__":
    stage(sys.argv[1])
