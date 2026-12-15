"""Compact Kona status bar and decouple its console swipe from navigation mode."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

def stage(root):
    recovery=Path(root)/"bootable/recovery"
    theme=recovery/"gui/theme/portrait_hdpi"
    paths=[recovery/"data.cpp",theme/"pages/customization.xml",theme/"pages/templates/navbar.xml"]
    originals={p:p.read_bytes() for p in paths}
    def replace(s,a,b):
        if b in s:
            return s
        assert s.count(a)==1,a
        return s.replace(a,b,1)
    try:
        # Keep icon baseline at 40px (camera center ~68px) with a 108px header.
        p=paths[0]
        s=p.read_text()
        final="int of_status_placement = (atoi(OF_STATUS_H) / 2) - 14;"
        if final not in s:
            old=[x for x in ("int of_status_placement = (atoi(OF_STATUS_H) / 2) - 28;",
                             "int of_status_placement = (atoi(OF_STATUS_H) / 2) - 22;") if x in s]
            assert len(old)==1 and s.count(old[0])==1
            s=s.replace(old[0],final,1)
        p.write_text(s)
        # Disabling bottom/edge navigation gestures must not disable the top swipe.
        p=paths[1]
        s=p.read_text()
        old='\t\t\t\t<action function="set">gst_console=0</action>\n'
        if old in s:
            assert s.count(old)==1
            s=s.replace(old,"",1)
        ET.fromstring(s)
        p.write_text(s)
        # When using button navigation, the existing navbar setting exposes
        # the console, so also allow a swipe without enabling other gestures.
        p=paths[2]
        s=p.read_text()
        old='\t\t\t\t<condition var1="gst_console" var2="1"/>\n'
        new='\t\t\t\t<condition var1="show_slideout" var2="1"/>\n'
        # Preserve the independent gesture setting in gesture mode; add an
        # exclusive second path for button navigation to respect both settings.
        start=s.index('\t\t<template name="gestures_basic">')
        end=s.index('\t\t</template>',start)
        section=s[start:end]
        if '<!-- Kona button-navigation console swipe -->' not in section:
            a=section.index('\t\t\t<gesture>')
            b=section.index('\t\t\t</gesture>',a)+len('\t\t\t</gesture>')
            gesture=section[a:b]
            assert old in gesture
            first=gesture.replace(old,old+'\t\t\t\t<condition var1="real_gestures_enable" var2="1"/>\n')
            second=gesture.replace(old,new+'\t\t\t\t<condition var1="real_gestures_enable" op="!=" var2="1"/>\n')
            # Normal gesture uses a 300px threshold past the edge; use 180px
            # for the top console swipe, keeping horizontal and home unchanged.
            first=first.replace('side="3" sense="300"','side="3" sense="180"')
            second=second.replace('side="3" sense="300"','side="3" sense="180"')
            section=section[:a]+first+'\n\t\t\t<!-- Kona button-navigation console swipe -->\n'+second+section[b:]
            s=s[:start]+section+s[end:]
        ET.fromstring(s)
        p.write_text(s)
    except BaseException:
        for p,data in originals.items():
            p.write_bytes(data)
        raise
    print("OPKONA_STATUS_PASS: 108px header, unchanged icon baseline, independent console swipe")

if __name__=="__main__":
    stage(sys.argv[1])
