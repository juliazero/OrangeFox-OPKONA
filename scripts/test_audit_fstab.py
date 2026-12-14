"""Exercise modern, legacy and ambiguous fstab entries without device access."""
from pathlib import Path
import tempfile
from audit_fstab import parse
with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp) / "fstab"
    def row(line):
        f.write_text(line + "\n")
        return parse(f)[0]
    r = row("/dev/block/by-name/userdata /data f2fs inlinecrypt wait,fileencryption=ice,wrappedkey,keydirectory=/metadata/vold/metadata_encryption")
    assert r["format_family"] == "legacy-ice"
    assert r["fbe_version"] == "unspecified"
    assert r["wrappedkey"] and r["standalone_wrappedkey"]
    r = row("/data f2fs /dev/block/by-name/userdata flags=fileencryption=ice:aes-256-cts;wrappedkey;keydirectory=/metadata/vold/metadata_encryption")
    assert r["format_family"] == "legacy-ice" and r["wrappedkey"]
    r = row("/data f2fs /dev/block/by-name/userdata flags=fileencryption=aes-256-xts:aes-256-cts:v2+inlinecrypt_optimized+wrappedkey_v0,metadata_encryption=aes-256-xts:wrappedkey_v0")
    assert r["format_family"] == "explicit-v2" and r["wrappedkey_flags"] == ["wrappedkey_v0"]
    assert r["metadata_wrappedkey_flags"] == ["wrappedkey_v0"]
    r = row("/dev/data /data ext4 defaults wait,fileencryption=aes-256-xts:aes-256-cts:v1")
    assert r["format_family"] == "explicit-v1" and not r["wrappedkey"]
    r = row("/dev/data /data ext4 defaults wait,fileencryption=aes-256-xts:aes-256-cts")
    assert r["format_family"] == "unspecified" and r["fbe_version"] == "unspecified"
    r = row("/dev/data /data f2fs defaults wait,metadata_encryption=aes-256-xts:wrappedkey")
    assert not r["wrappedkey"] and r["metadata_wrappedkey_flags"] == ["wrappedkey"]
    f.write_text("/dev/data /data ext4 defaults wait,fileencryption=ice,fileencryption=other\n")
    try:
        parse(f)
    except ValueError:
        pass
    else:
        raise AssertionError("conflicting flags must fail")
    print("PASS: ICE standalone flags, v1/v2, unspecified policy, metadata separation, conflicting options")
