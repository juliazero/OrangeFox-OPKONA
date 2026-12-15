"""Host fixtures for the device-only early init shipping-API hook."""
from pathlib import Path
import os,subprocess,tempfile
repo=Path(__file__).resolve().parents[1]
script=repo/"recovery/root/system/bin/opkona-first-api.sh"
rc=(repo/"recovery/root/init.recovery.qcom.rc").read_text()
assert "on early-boot\n    exec u:r:recovery:s0 root root -- /system/bin/sh /system/bin/opkona-first-api.sh" in rc
cases=[
    ("19821","","",30,29),("19855","","",30,29),
    ("19867","","",30,29),("19811","","",30,29),
    ("","19811","",30,29),("","","19821",30,29),
    ("19821","19855","19821",30,29),("19821","","",29,29),
    ("19805","","",30,30),("20809","","",30,30),
    ("20828","","",30,30),("20838","","",30,30),
    ("19821","19805","",30,30),("19805","","19811",30,30),
    ("","","",30,30),("99999","","",30,30),
]
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    gp=p/"getprop";rp=p/"resetprop"
    gp.write_text("""#!/bin/sh
case "$1" in
ro.boot.prj_version) echo "$PRJ";;
ro.boot.project_name) echo "$PRJ11";;
ro.boot.prjname) echo "$PRJNAME";;
ro.product.first_api_level) cat "$STATE";;
*) exit 1;;
esac
""")
    rp.write_text("""#!/bin/sh
[ "$#" = 2 ] && [ "$1" = ro.product.first_api_level ] && [ "$2" = 29 ] || exit 1
printf '%s\\n' "$2" > "$STATE"
printf '%s\\n' "$2" >> "$WRITES"
""")
    gp.chmod(0o755);rp.chmod(0o755)
    state=p/"state";writes=p/"writes"
    for prj,p11,pname,start,expect in cases:
        state.write_text(str(start)+"\n");writes.write_text("")
        env=dict(os.environ,PATH=str(p)+":"+os.environ["PATH"],PRJ=prj,PRJ11=p11,PRJNAME=pname,STATE=str(state),WRITES=str(writes))
        subprocess.run(["sh",str(script)],env=env,check=True)
        assert int(state.read_text())==expect,(prj,p11,pname)
        assert writes.read_text()==("29\n" if start!=expect else ""), (prj,p11,pname)
print(f"OPKONA_FIRST_API_PASS: {len(cases)} cases, no changes to 8T/9R")
