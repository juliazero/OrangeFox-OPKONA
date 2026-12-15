"""Verify the bundled APatch installer and visible theme/ROM changes."""
from pathlib import Path
import hashlib,stat,sys
from audit_reference_images import unpack_image,decompress_ramdisk,cpio_files
from prepare_kona_apatch import SHA
_,_,parts=unpack_image(Path(sys.argv[1]))
_,raw=decompress_ramdisk(parts["ramdisk"])
f=cpio_files(raw)
assert hashlib.sha256(f["FFiles/OF_APatch/APatch.zip"][1]).hexdigest()==SHA
mode,link=f["FFiles/OF_APatch/APatch-uninstall.zip"]
assert stat.S_ISLNK(mode) and link==b"APatch.zip"
assert b"orangefox.opkona.rom_name" in f["sbin/foxstart.sh"][1]
assert b"mod_apatch" in f["twres/pages/advanced.xml"][1]
avatar=Path(__file__).with_name("assets")/"maintainer.png"
assert f["twres/images/Default/About/maintainer.png"][1]==avatar.read_bytes()
print("OPKONA_EXTRAS_PACKED_PASS")
