"""Run the actual recovery function in a synthetic mounted/unmounted layout."""
from pathlib import Path
import os
import subprocess
import tempfile

root = Path(__file__).resolve().parents[1]
src = (root / "recovery/root/system/bin/make-fake-partitions-service.sh").read_text()
function = src.split("# Service initialization", 1)[0].replace("/tmp/recovery.log", "/dev/null")
with tempfile.TemporaryDirectory(prefix="opkona-fakepart-") as tmp:
    p = Path(tmp)
    data, aliases, boot, mounts = (p / n for n in ("data", "aliases", "boot", "mounts"))
    for d in (data, aliases, boot):
        d.mkdir()
    def run(name="reserve", expected=0):
        result = subprocess.run(["sh", "-c", function + '\nmake_fake_partition "$@"\n', "test",
                                 name, str(data), str(mounts), str(aliases), str(boot)])
        assert result.returncode == expected, result.returncode
    mounts.write_text("")
    run()
    assert not (data / "reserve").exists()
    mounts.write_text(f"/dev/mock {data} f2fs rw 0 0\n")
    (aliases / "reserve_a").write_text("real partition placeholder")
    run()
    image = data / "reserve/reserve.img"
    assert image.is_file()
    assert (aliases / "reserve_a").read_text() == "real partition placeholder"
    assert (aliases / "reserve_b").resolve() == image
    assert (boot / "reserve_a").resolve() == image
    assert (boot / "reserve_b").resolve() == image
    image.write_bytes(b"existing image payload")
    os.utime(image, ns=(1234567890000000000, 1234567890000000000))
    before = image.stat().st_mtime_ns
    run()
    assert image.stat().st_mtime_ns == before
    assert image.read_bytes() == b"existing image payload"
    run("../other", expected=1)
    (data / "india").symlink_to(data / "reserve", target_is_directory=True)
    run("india", expected=1)
    print("PASS: mount guard, alias creation, real partition preservation, no mtime/content mutation, invalid names and symlink guard")
