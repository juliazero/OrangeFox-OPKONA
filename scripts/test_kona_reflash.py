"""Exercise exact-image recovery reinstall with real images, no block-device I/O."""
from pathlib import Path
import tempfile,subprocess,sys,os,shutil,hashlib
from audit_reference_images import unpack_image,decompress_ramdisk,cpio_files,kernel_version
root=Path(sys.argv[1])
repo=Path(__file__).resolve().parents[1]
image=repo/"build-output/OrangeFox-OPKONA-lineage24-gnu-experimental.img"
old=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else repo/"build-output/opkona-recovery-b-pre-gnu.img"
def digest(p):
    with open(p,"rb") as f:
        h=hashlib.sha256()
        for b in iter(lambda:f.read(1048576),b""):h.update(b)
        return h.hexdigest()
_,_,parts=unpack_image(image)
_,cpio=decompress_ramdisk(parts["ramdisk"])
props=cpio_files(cpio)["prop.default"][1].decode()
build=next(x.split("=",1)[1] for x in props.splitlines() if x.startswith("ro.build.fox_id="))
banner=kernel_version(parts["kernel"])
assert banner
good=digest(image);bad=digest(old)
assert good!=bad
asset=Path(__file__).with_name("assets")/"opkona-reflash.sh"
with tempfile.TemporaryDirectory(prefix="opkona-reflash-test-") as d:
    p=Path(d);b=p/"blocks";b.mkdir();fake=p/"bin";fake.mkdir()
    state=p/"state";a=b/"recovery_a";z=b/"recovery_b"
    (p/"version").write_text(banner+"\n")
    s=asset.read_text()
    for before,after in {
        "blocks=/dev/block/by-name":f"blocks={b}",
        "state=/tmp/opkona-reflash":f"state={state}",
        "magiskboot=/sbin/magiskboot":f"magiskboot={root}/vendor/recovery/tools/magiskboot",
        "cat /proc/version":f"cat {p}/version",
        "mktemp -d /tmp/opkona-reflash.XXXXXX":f"mktemp -d {p}/capture.XXXXXX",
        '[ -b "$part" ]':'[ -f "$part" ]',
    }.items():
        assert s.count(before)==1,before
        s=s.replace(before,after)
    script=p/"test.sh";script.write_text(s)
    (fake/"getprop").write_text('#!/bin/sh\ncase "$1" in ro.boot.slot_suffix) echo "$SLOT";; ro.build.fox_id) echo "$BUILD";; *) exit 1;; esac\n')
    (fake/"blockdev").write_text('#!/bin/sh\ncase "$1" in --getsize64) stat -c %s "$2";; --setrw) [ "$2" != "$FAIL_PART" ];; *) exit 1;; esac\n')
    for f in fake.iterdir():f.chmod(0o755)
    env=dict(os.environ,PATH=str(fake)+":"+os.environ["PATH"],SLOT="_b",BUILD=build,FAIL_PART="")
    def run(op,ok=True):
        r=subprocess.run(["sh",str(script),op],env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        assert (r.returncode==0)==ok,(op,r.returncode,r.stdout)
        return r.stdout
    def fill(part,img):shutil.copyfile(img,part)
    def hashes():return digest(a),digest(z)
    def reset():
        if state.exists():shutil.rmtree(state)
    fill(a,old);fill(z,image)
    assert "recovery_b" in run("capture")
    assert "would restore recovery_a" in run("plan")
    assert hashes()==(bad,good)
    assert "recovery_a verified" in run("restore")
    assert hashes()==(good,good)
    assert "would restore" not in run("plan")
    print("PASS: actual image / stale inactive recovery / no unnecessary writes")
    # Simulate both recovery partitions replaced by an OTA, but retain the
    # captured running image and restore without relying on either partition.
    fill(a,old);fill(z,old)
    assert "recovery_b verified" in run("restore")
    assert hashes()==(good,good)
    print("PASS: both recovery images overwritten after capture")
    # A failure on the first write must not touch the second partition.
    fill(a,old);fill(z,old);env["FAIL_PART"]=str(a)
    assert "cannot unlock recovery_a" in run("restore",False)
    assert hashes()==(bad,bad) and digest(state/"recovery.img")==good
    env["FAIL_PART"]=""
    print("PASS: failed first write preserves snapshot and does not touch second slot")
    # Tampered snapshot must not trigger any partition write.
    with open(state/"recovery.img","r+b") as f:f.write(b"BAD!")
    assert "no valid preserved recovery image" in run("restore",False)
    assert hashes()==(bad,bad)
    reset()
    print("PASS: invalid snapshot rejected")
    # A valid image on the non-booted recovery slot is also recoverable.
    fill(a,image);fill(z,old)
    assert "from recovery_a" in run("capture")
    assert "recovery_b verified" in run("restore")
    assert hashes()==(good,good)
    reset()
    print("PASS: exact build available only on other slot")
    # Wrong live build and malformed layouts must never write.
    env["BUILD"]="nonmatching-build"
    assert "no complete installed image" in run("manual",False)
    assert hashes()==(good,good)
    env["BUILD"]=build
    env["SLOT"]="_c"
    assert "invalid booted slot" in run("manual",False)
    env["SLOT"]="_b"
    with open(a,"r+b") as f:f.truncate(104857599)
    assert "unexpected recovery_a size" in run("manual",False)
    assert a.stat().st_size==104857599 and digest(z)==good
    print("PASS: mismatched build, invalid slot and undersized partition rejected")
print("OPKONA_REFLASH_FIXTURES_PASS")
