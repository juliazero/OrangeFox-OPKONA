"""Embed a verified APatch installer and menu entries, sharing one ZIP payload."""
from pathlib import Path
import hashlib,sys,shutil,tempfile,urllib.request,zipfile,xml.etree.ElementTree as ET
SHA="2e5804eaa4c7d90172fc0daedc313175935c13e7047eab09d7ce007cfde470b7"
NAME="APatch-11289.apk"
URL="https://github.com/bmax121/APatch/releases/download/11289/APatch_11289_e5b8618_HEAD-release-signed.apk"
def stage(root):
    root=Path(root)
    cache=root/".opkona-assets";cache.mkdir(exist_ok=True)
    asset=cache/NAME
    if not asset.exists():
        donor=Path("/home/builder/fox_12.1-release-v59/.op6xt-assets")/NAME
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as f:
            tmp=Path(f.name)
        try:
            if donor.is_file():shutil.copyfile(donor,tmp)
            else:
                req=urllib.request.Request(URL,headers={"User-Agent":"OrangeFox-OPKONA"})
                with urllib.request.urlopen(req,timeout=60) as stream,tmp.open("wb") as out:shutil.copyfileobj(stream,out)
            assert hashlib.sha256(tmp.read_bytes()).hexdigest()==SHA
            tmp.replace(asset)
        finally:tmp.unlink(missing_ok=True)
    assert asset.stat().st_size==6458460 and hashlib.sha256(asset.read_bytes()).hexdigest()==SHA
    with zipfile.ZipFile(asset) as z:
        assert z.testzip() is None
        assert {"assets/InstallAP.sh","assets/UninstallAP.sh","assets/kpimg","lib/arm64-v8a/libkptools.so"}.issubset(z.namelist())
        dispatch=z.read("META-INF/com/google/android/update-binary")
        assert all(x in dispatch for x in (b"uninstall",b"InstallAP.sh",b"UninstallAP.sh"))
    p=root/"bootable/recovery/gui/theme/portrait_hdpi/pages/advanced.xml"
    s=p.read_text()
    if 'name="mod_apatch"' not in s:
        pages=[];items=[]
        for action,name,page in (("install","APatch.zip","mod_apatch"),("uninstall","APatch-uninstall.zip","mod_unapatch")):
            label="{@module_"+action+"} APatch"+(" 11289" if action=="install" else "")
            path="/FFiles/OF_APatch/"+name
            pages.append(f'''
        <page name="{page}">
            <action>
                <action function="queueclear"/>
                <action function="set">fox_m_author=bmax121</action>
                <action function="set">fox_m_name={label}</action>
                <action function="set">tw_file={name}</action>
                <action function="set">tw_filename={path}</action>
                <action function="set">tw_filecheck=%tw_filename%</action>
                <action function="set">tw_zip_location=/FFiles/OF_APatch</action>
                <action function="set">fox_install_built_in_zip=1</action>
                <action function="queuezip"/>
                <action function="set">tw_notexistpage=fox_modules_confirm</action>
                <action function="set">tw_existpage=fox_modules_confirm</action>
                <action function="page">filecheck</action>
            </action>
        </page>
''')
            items.append(f'''
                <listitem name="{label}">
                    <icon res="archive"/>
                    <action function="page">{page}</action>
                </listitem>''')
        anchor='\t\t<page name="mod_magisk">'
        assert s.count(anchor)==1
        s=s.replace(anchor,"".join(pages)+anchor,1)
        a=s.index('<page name="fox_modules">');b=s.index('</page>',a)
        part=s[a:b]
        anchor='<action function="page">mod_unmagisk</action>\n\t\t\t\t</listitem>'
        assert part.count(anchor)==1
        part=part.replace(anchor,anchor+"".join(items),1)
        part=part.replace("<text>Magisk</text>","<text>Magisk / APatch</text>",1)
        part=part.replace('y="%row1_2_y%" w="%screen_w%" h="%bl_h2%"','y="%row1_2_y%" w="%screen_w%" h="%bl_h4%"',1)
        part=part.replace('y="%row3_1a_y%"','y="%row5_1a_y%"',1)
        part=part.replace('y="%row3_2a_y%"','y="%row5_2a_y%"',1)
        # Keep the optional VAB KernelSU group separated from the taller root list.
        # Fit its three items into the remaining region before navigation.
        part=part.replace('y="%row7_1a_y%"','y="%row9_1_y%"',1)
        part=part.replace('y="%row7_2a_y%" w="%screen_w%" h="%bl_h4%"','y="%opkona_ksu_y%" w="%screen_w%" h="%bl_h3%"',1)
        s=s[:a]+part+s[b:]
    xml=ET.fromstring(s)
    root_group=xml.find(".//page[@name='fox_modules']/listbox")
    assert len(root_group.findall("listitem"))==4
    assert {a.text for a in root_group.findall("listitem/action")}=={"mod_magisk","mod_unmagisk","mod_apatch","mod_unapatch"}
    v=p.parent.parent/"resources/vars.xml"
    vs=v.read_text()
    anchor='<variable name="row9_1_y" value="1740+%cutout_w%"/>'
    new=anchor+'\n\t\t<variable name="opkona_ksu_y" value="1790+%cutout_w%"/>'
    if new not in vs:
        assert vs.count(anchor)==1
        vs=vs.replace(anchor,new,1)
    ET.fromstring(vs)
    target=root/"vendor/recovery/FoxExtras/FFiles/OF_APatch"
    target.mkdir(exist_ok=True)
    dst=target/"APatch.zip"
    if not dst.exists() or hashlib.sha256(dst.read_bytes()).hexdigest()!=SHA:
        shutil.copyfile(asset,dst)
    dst.chmod(0o644)
    link=target/"APatch-uninstall.zip"
    if link.is_symlink():assert link.readlink()==Path("APatch.zip")
    else:
        assert not link.exists()
        link.symlink_to("APatch.zip")
    p.write_text(s);v.write_text(vs)
    print("OPKONA_APATCH_PASS",SHA)
if __name__=="__main__":stage(sys.argv[1])
