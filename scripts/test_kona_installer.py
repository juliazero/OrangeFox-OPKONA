"""Run the actual staged dedicated installer against regular-file partitions."""
from pathlib import Path
import tempfile,subprocess,sys,os,shutil,hashlib
root=Path(sys.argv[1])
repo=Path(__file__).resolve().parents[1]
src=(root/"vendor/recovery/installer/META-INF/com/google/android/update-binary").read_text()
a=src.index("OPKONA_Install_Dedicated() (")
b=src.index("# install the recovery\nInstall_Recovery()",a)
functions=src[a:b]
assert functions.count('[ -b "$part" ]')==1
functions=functions.replace('[ -b "$part" ]','[ -f "$part" ]')
functions=functions.replace("</proc/cmdline",'<"$MOCK_CMDLINE"').replace("cat /proc/bootconfig","cat /nonexistent-opkona-bootconfig")

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
image=repo/"build-output/OrangeFox-OPKONA-lineage24-gnu-experimental.img"
old=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else repo/"build-output/opkona-recovery-b-pre-gnu.img"
good,bad=sha(image),sha(old)
assert good!=bad
with tempfile.TemporaryDirectory(prefix="opkona-zip-fixtures-") as d:
    p=Path(d);parts=p/"blocks";parts.mkdir();bin=p/"bin";bin.mkdir();ex=p/"extract";ex.mkdir()
    x,y=parts/"recovery_a",parts/"recovery_b"
    cmdline=p/"cmdline";cmdline.write_text("")
    shutil.copyfile(image,ex/"recovery.img")
    script=p/"test.sh"
    # Exercise the actual upstream UI helper as well as the installer.
    u=src.index("ui_print() {")
    v=src.index("# abort",u)
    ui=src[u:v]
    script.write_text('GETPROP=getprop\nSCREEN=/dev/stdout\n'+ui+'\n'+functions+'\nOPKONA_Install_Dedicated\n')
    mocks={
      "getprop":'case "$1" in ro.boot.slot_suffix) echo "$SLOT";; sys.boot_completed) echo 1;; ro.boot.flash.locked) echo "$LOCKED";; ro.boot.verifiedbootstate) [ "$LOCKED" = 0 ] && echo orange || echo green;; *) echo "";; esac',
      "bootctl":'echo "Unexpected bootctl query" >> "$QUERY_LOG"; case "$1" in get-number-slots) echo 2;; get-current-slot) case "$SLOT" in _a) echo 0;; _b) echo 1;; esac;; get-snapshot-merge-status) echo "$MERGE";; *) exit 1;; esac',
      "update_engine_client":'echo "Unexpected update_engine query" >> "$QUERY_LOG"; echo "onStatusUpdate(STATUS ($OTA), 0)"',
      "service":'echo "Unexpected service query" >> "$QUERY_LOG"; exit 1',
      "blockdev":'case "$1" in --getsize64) stat -c %s "$2";; --setrw) [ "$2" != "$FAIL_PART" ];; *) exit 1;; esac',
      "id":'echo 0',
      "sync":'true',
    }
    for n,s in mocks.items():
        f=bin/n;f.write_text("#!/bin/sh\n"+s+"\n");f.chmod(0o755)
    env=dict(os.environ,PATH=str(bin)+":"+os.environ["PATH"],EX_DIR=str(ex),
             RECOVERY_PARTITION=str(parts/"recovery"),SLOT="_b",BOOTMODE="false",
             FAIL_PART="",LOCKED="0",OTA="0",MERGE="NONE",MOCK_CMDLINE=str(cmdline),QUERY_LOG=str(p/"queries"))
    def run(ok=True):
        r=subprocess.run(["sh",str(script)],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert (r.returncode==0)==ok,(r.returncode,r.stdout)
        return r.stdout
    def fill():
        for f in (x,y):shutil.copyfile(old,f)
    def hashes():return sha(x),sha(y)
    fill();out=run();assert hashes()==(good,good)
    assert out.index("Recovery_a verified")<out.index("Recovery_b verified")
    assert run().count("already matches")==2
    print("PASS: recovery ZIP, both slots, inactive first, idempotent")
    fill();env["FAIL_PART"]=str(x);assert "Cannot unlock recovery_a" in run(False)
    assert hashes()==(bad,bad)
    env["FAIL_PART"]="";env["BOOTMODE"]="true"
    for changes in ({"LOCKED":"1"},{"SLOT":"_c"}):
        before=env.copy();env.update(changes);run(False);assert hashes()==(bad,bad);env=before
    print("PASS: locked bootloader and invalid slot rejected")
    for slot in ("_a","_b"):
        for ota,merge in (("0","NONE"),("6","SNAPSHOTTED"),("3","NONE"),("0","MERGING"),("unknown","unknown")):
            fill();env.update(SLOT=slot,OTA=ota,MERGE=merge)
            out=run();assert hashes()==(good,good)
            other="_b" if slot=="_a" else "_a"
            assert out.index("Recovery"+other+" verified")<out.index("Recovery"+slot+" verified")
            assert run().count("already matches")==2
    assert not (p/"queries").exists(), "Installer must not query OTA/HAL state"
    print("PASS: Android both-slot installation independent of OTA/HAL state, including pending reboot")
    env["SLOT"]="_b"
    fill();y.unlink();assert "Missing recovery_b" in run(False)
    assert sha(x)==bad
    fill();with_size=y.stat().st_size
    with y.open("r+b") as f:f.truncate(with_size-1)
    assert "Unexpected recovery_b size" in run(False)
    assert sha(x)==bad
    print("PASS: missing/undersized partition fails before any write")
print("OPKONA_INSTALLER_FIXTURES_PASS")
