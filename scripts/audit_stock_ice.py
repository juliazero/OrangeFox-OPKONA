#!/usr/bin/env python3
"""Compare legacy ICE key selection in pinned OnePlus stock sources.

Read public source only. The optional fetch uses immutable revisions;
the offline check requires the corresponding files in the local cache.
No device access, key extraction or changes to the kernel configuration.
"""
import argparse,hashlib,json,urllib.request
from pathlib import Path
from audit_reference_images import unpack_image,kernel_config,kernel_version

REFS={
    "Q10":"cad09e061ef6cf689a4a1e54d27562e0f042236a",
    "R11":"98719830b0de5584f5588bbe9f4c8304d97a64c6",
    "R11-9R":"d0ac9ad7956322d27b48264a90f60cbae3c4284d",
    "S12":"8644bcf20ed7b1a7a66856fdef87ac72f8c2c4b3",
    "T13-op8":"ab13a4a3c633e2990d8fecd1bbba32daa6503ffd",
    "T13.1-op8":"1d2678a3548f4825447f17b25a5cc1754c4cd1ae",
    "T13.1-op9r":"c08a8d16409fa64f49e0a5c7c6c92057355868b8",
    "U14-8T":"846e71f228ad605c75b53064c4c165a1361a0bfe",
    "U14-9R":"b339700f85cb393563c802733bc39cca2617190c",
}
CFG="arch/arm64/configs/vendor/kona-perf_defconfig"
KCONFIG="fs/crypto/Kconfig"
def sha(b):return hashlib.sha256(b).hexdigest()
def option(s,k):
    for l in s.splitlines():
        if l.startswith(k+"="):return l.split("=",1)[1]
        if l==f"# {k} is not set":return "n"
    return "absent"
def branch(s):
    a=s.index("/*Support legacy ice based content encryption mode*/")
    b=s.index("return err;",s.index("__cpu_to_be32s",a))
    return s[a:b]
def audit(cache,fetch=False):
    evidence={}
    def read(label,path):
        p=cache/label/path
        if not p.is_file() and fetch:
            url=f"https://raw.githubusercontent.com/OnePlusOSS/android_kernel_oneplus_sm8250/{REFS[label]}/{path}"
            with urllib.request.urlopen(url,timeout=30) as f:data=f.read(2000000)
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(data)
        data=p.read_bytes()
        evidence[label]["files"][path]=sha(data)
        return data.decode()
    for label,revision in REFS.items():
        evidence[label]={"revision":revision,"files":{}}
        config=read(label,CFG);kc=read(label,KCONFIG)
        setting=option(config,"CONFIG_ENABLE_LEGACY_PFK")
        assert setting in ("absent","n")
        if label=="Q10":
            assert option(config,"CONFIG_PFK")=="y"
            s=read(label,"fs/crypto/keyinfo.c")
            a=s.index("} else if (mode->inline_encryption) {")
            b=s.index("} else {",a)
            assert "memcpy(derived_key, payload->raw, mode->keysize)" in s[a:b]
            assert "derive_key_aes" not in s[a:b]
            p=read(label,"security/pfe/pfk_ice.c")
            assert "memcpy(tzbuf, key, key_size)" in p and "memcpy(tzbuf+key_size, salt, key_size)" in p
            route="raw master key via older PFK/ICE driver"
        else:
            p=branch(read(label,"fs/crypto/keysetup_v1.c"))
            assert "memcpy(key_new.bytes, raw_master_key, ci->ci_mode->keysize)" in p
            assert "__cpu_to_be32s" in p
            if "config ENABLE_LEGACY_PFK" in kc:
                k=kc.split("config ENABLE_LEGACY_PFK",1)[1]
                assert "default n" in k
                assert "#if IS_ENABLED(CONFIG_ENABLE_LEGACY_PFK)" in p
                assert "derive_key_aes" in p
                route="raw master key by default; alternative optional PFK derivation disabled"
            else:
                assert "derive_key_aes" not in p
                route="raw master key in PRIVATE inline branch"
        evidence[label]["legacy_pfk_option"]=setting
        evidence[label]["private_key_path"]=route
    return evidence
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--kernel-config",type=Path,required=True)
    parser.add_argument("--kernel-source",type=Path,required=True)
    parser.add_argument("--donors",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--fetch",action="store_true")
    args=parser.parse_args()
    evidence=audit(args.cache,args.fetch)
    cfg=args.kernel_config.read_text()
    assert option(cfg,"CONFIG_ENABLE_LEGACY_PFK")=="n"
    for k in ("FS_ENCRYPTION","FS_ENCRYPTION_INLINE_CRYPT","BLK_INLINE_ENCRYPTION","SCSI_UFS_CRYPTO_QTI","DM_DEFAULT_KEY"):
        assert option(cfg,"CONFIG_"+k)=="y",k
    p=branch((args.kernel_source/"fs/crypto/keysetup_v1.c").read_text())
    assert "#if IS_ENABLED(CONFIG_ENABLE_LEGACY_PFK)" in p
    assert "memcpy(key_new.bytes, raw_master_key, ci->ci_mode->keysize)" in p
    assert "__cpu_to_be32s" in p
    donors=[]
    for f in sorted(args.donors.glob("*.img")):
        _,_,parts=unpack_image(f)
        config=kernel_config(parts["kernel"])
        assert config,f
        pfk=option(config,"CONFIG_ENABLE_LEGACY_PFK")
        assert pfk in ("n","absent"),f
        donors.append({"image":f.name,"kernel_sha256":sha(parts["kernel"]),
                       "kernel_version":kernel_version(parts["kernel"]),
                       "legacy_pfk_option":pfk})
    assert len(donors)>=6
    args.output.write_text(json.dumps({"stock":evidence,"historical_recovery":donors,
        "current_config_sha256":sha(args.kernel_config.read_bytes()),
        "conclusion":"Retain CONFIG_ENABLE_LEGACY_PFK=n; source-level evidence only, not hardware decryption certification."},indent=2)+"\n")
    print(f"OPKONA_STOCK_ICE_PASS: {len(evidence)} pinned stock branches, {len(donors)} embedded donor configs, current GNU config/source")
if __name__=="__main__":main()
