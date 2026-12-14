"""Port OP6xT field geometry corrections and bound text to explicit widths."""
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

def stage(root):
    recovery = Path(root)/"bootable/recovery"
    theme = recovery/"gui/theme/portrait_hdpi"
    vars = theme/"resources/vars.xml"
    text = recovery/"gui/text.cpp"
    pages = sorted((theme/"pages").rglob("*.xml"))
    originals = {p:p.read_bytes() for p in [vars,text]+pages}
    try:
        v=vars.read_text()
        anchor='<variable name="input_backup_w" value="905"/>'
        new=anchor+'\n\t\t<variable name="input_caption_w" value="816"/>\n\t\t<variable name="input_decrypt_w" value="716"/>'
        if new not in v:
            assert v.count(anchor)==1
            v=v.replace(anchor,new,1)
        ET.fromstring(v)
        vars.write_text(v)
        # Match the donor's 48px right margin. Leave non-indented fields alone.
        for p in pages:
            s=p.read_text()
            s=re.sub(r'(<placement x="%col1_x_caption%"[^\n]*? w=")%input_w%(")',r'\1%input_caption_w%\2',s)
            if p.name=="templates.xml":
                a=s.index('<template name="decrypt_page">')
                b=s.index('</template>',a)
                s=s[:a]+s[a:b].replace('w="%input_backup_w%"','w="%input_decrypt_w%"')+s[b:]
            # Explicit max width for left-aligned text on credential/backup
            # screens, keeping a 48px right margin. Do not resize inputs or
            # buttons by interpreting their text as independent labels.
            if p.name in ("templates.xml","pass.xml","mount.xml","backup.xml","restore.xml","settings.xml"):
                def bound(m):
                    label=m.group(0)
                    return re.sub(r'(<placement x="%(?:col1_x_caption|col1_x_indent)%" y="[^"]+")(/>)',
                                  r'\1 w="%input_caption_w%"\2',label)
                s=re.sub(r'<text(?:\s[^<>]*)?>\s*(?:(?!</text>).)*?</text>',bound,s,flags=re.S)
            ET.fromstring(s)
            if s.encode()!=originals[p]:
                p.write_text(s)
        s=text.read_text()
        old="\t// Simple way to check for static state"
        new=("\t// A text placement with explicit width is a layout boundary.\n"
             "\t// GUIInput resets this limit and clips/scrolls its own content.\n"
             "\tif (scaleWidth && mRenderW > 0 && maxWidth > 0 &&\n"
             "\t    static_cast<unsigned>(mRenderW) < maxWidth)\n"
             "\t\tmaxWidth = mRenderW;\n\n"+old)
        if new not in s:
            assert s.count(old)==1
            s=s.replace(old,new,1)
        text.write_text(s)
        # Validate all previously overflowing caption inputs and their lines.
        count=0
        for p in pages:
            for node in ET.fromstring(p.read_bytes()).iter("placement"):
                if node.get("x")=="%col1_x_caption%":
                    assert node.get("w")!="%input_w%",p
                    if node.get("w") in ("%input_caption_w%","%input_decrypt_w%"):
                        count+=1
        assert count>=25
        assert 216+816==1032 and 216+716==932
        print(f"OPKONA_CREDENTIAL_LAYOUT_PASS: {count} bounded placements")
    except BaseException:
        for p,data in originals.items():
            p.write_bytes(data)
        raise

if __name__=="__main__":
    stage(sys.argv[1])
