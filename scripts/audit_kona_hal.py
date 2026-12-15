#!/usr/bin/env python3
"""Compare packed HAL blobs against actual historical recovery images.

No loading of firmware, no service startup, no user data access.
"""
from pathlib import Path
import argparse,hashlib,json
from audit_reference_images import unpack_image,decompress_ramdisk,cpio_files
NAMES=(
 "android.hardware.keymaster@4.0-service-qti",
 "android.hardware.keymaster@4.1-service-qti",
 "android.hardware.gatekeeper@1.0-service-qti",
 "android.hardware.gatekeeper@1.0-impl-qti.so",
 "qseecomd","libqtikeymaster4.so","libQSEEComAPI.so",
 "libkeymasterdeviceutils.so","vendor.oplus.hardware.cryptoeng@1.0-service",
 "cryptoeng.mdt")
def sha(b):return hashlib.sha256(b).hexdigest()
def audit(p):
 _,_,parts=unpack_image(p)
 _,raw=decompress_ramdisk(parts["ramdisk"])
 files=cpio_files(raw)
 result={}
 for n in NAMES:
  result[n]=[{"path":k,"size":len(v),"sha256":sha(v),"magic":v[:4].hex()}
             for k,(m,v) in sorted(files.items())
             if k.rsplit("/",1)[-1]==n and m&0o170000==0o100000]
 return result,files
def main():
 p=argparse.ArgumentParser()
 p.add_argument("image",type=Path)
 p.add_argument("donors",type=Path)
 p.add_argument("--output",type=Path,required=True)
 a=p.parse_args()
 current,files=audit(a.image)
 refs={f.name:audit(f)[0] for f in sorted(a.donors.glob("*.img"))}
 assert len(refs)>=6
 core=NAMES[:8]
 for n in core:
  assert len(current[n])==1 and current[n][0]["magic"]=="7f454c46",n
 for f,items in refs.items():
  if "R11.1" in f:
   assert all(items[n][0]["sha256"]!=current[n][0]["sha256"] for n in core)
  else:
   assert all(items[n][0]["sha256"]==current[n][0]["sha256"] for n in core)
 for n in ("qseecomd",*NAMES[:3]):
  assert "system/bin/"+n in files
 rc=files["init.recovery.qcom_decrypt.rc"][1].decode()
 for v in ("4.0","4.1","4.x"):
  assert "property:keymaster_ver="+v in rc
 assert "start keymaster-4-0-qti" in rc and "start keymaster-4-1-qti" in rc
 stubs=[]
 for k,(m,v) in files.items():
  if k.startswith("vendor/firmware/cryptoeng.") and v.startswith(b"!<symlink>\xff\xfe"):
   target=v[len(b"!<symlink>\xff\xfe"):].decode("utf-16le").rstrip("\x00")
   stubs.append({"path":k,"target":target,"target_in_cpio":target.lstrip("/") in files})
 rc2=files["init.recovery.qcom.rc"][1].decode()
 assert len(stubs)==9
 assert all(not x["target_in_cpio"] for x in stubs)
 assert "service hal_cryptoeng_oplus /system/bin/hw/vendor.oplus.hardware.cryptoeng@1.0-service" in rc2
 assert "system/bin/hw/vendor.oplus.hardware.cryptoeng@1.0-service" not in files
 stock={}
 for l in (a.donors/"donors/op8-trops-oos13/proprietary-files-recovery.sha256").read_text().splitlines():
  if not l or l.startswith("#"):continue
  h,path=l.split(maxsplit=1)
  n=path.rsplit("/",1)[-1]
  if n in current:stock[path]={"sha256":h,"exact_match":any(x["sha256"]==h for x in current[n])}
 a.output.write_text(json.dumps({"image":a.image.name,"current":current,"references":refs,
  "donor_reported_stock_hashes":stock,"invalid_cryptoeng_firmware_placeholders":stubs,
  "limitations":["Core matches five historical recovery images, differs from R11.1.",
  "CryptoEng service path absent; nine Cygwin placeholders have no target in packed image.",
  "Keep working core HALs; do not activate optional CryptoEng or substitute unknown firmware.",
  "Source and hash evidence do not certify decryption on older devices."]},indent=2)+"\n")
 print("OPKONA_HAL_AUDIT_PASS: core HALs match five historical images; R11.1 differs; 4.0/4.1/4.x dispatch present")
 print("OPEN: optional CryptoEng has invalid firmware placeholders and missing init executable path")
if __name__=="__main__":main()
