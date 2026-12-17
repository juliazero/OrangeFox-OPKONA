#!/bin/bash
set -euo pipefail
root="$(realpath -e "$1")"
repo="$(cd "$(dirname "$0")/.." && pwd)"
out="$root/out-opkona-reference/target/product/opkona"
source_image="$repo/build-output/OrangeFox-OPKONA-lineage24-gnu-experimental.img"
version="${OPKONA_RELEASE_VERSION:-experimental}"
if [[ "$version" != experimental ]]; then python3 "$repo/scripts/release_version.py" "$version" >/dev/null; fi
test "$(cat "$root/.opkona-build-root")" = OPKONA
exec 8>"$root/.opkona-build.lock"
flock -n 8 || { echo "Recovery build is still active" >&2; exit 1; }
(cd "$repo/build-output" && sha256sum -c SHA256SUMS-lineage24-gnu)
cmp "$source_image" "$out/recovery.img"
# Restore device build flags even after a WSL restart, using the staged tree.
set +u
source "$root/device/oneplus/opkona/vendorsetup.sh"
set -u
export FOX_MANIFEST_ROOT="$root" OUT_DIR="$root/out-opkona-reference"
export OF_FORCE_PREBUILT_KERNEL=1
python3 "$repo/scripts/prepare_kona_installer.py" "$root" "$version"
export TARGET_PRODUCT=ofox_opkona OUT="$out" TARGET_ARCH=arm64
export FOX_MAINTAINER_PATCH_VERSION="$version"
export FOX_BUILD_TYPE=Unofficial FOX_VARIANT=default
mkdir -p /tmp/opkona
(umask 077; export -p | grep -E '^declare -x (FOX_|OF_|TW_|TARGET_PRODUCT=|OUT=|OUT_DIR=)' > /tmp/opkona/fox_env.sh)
export FOX_PORTS_TMP="$(mktemp -d /tmp/opkona-zip.XXXXXX)"
trap 'rm -rf "$FOX_PORTS_TMP"' EXIT
cd "$root"
zip="$out/OrangeFox-R12.0_${version}-Unofficial-opkona.zip"
test ! -L "$zip"
bash vendor/recovery/OrangeFox_A12.sh \
    FOX_VENDOR_CMD=Fox_After_Recovery_Image \
    FOX_MANIFEST_VER=12.1 \
    TARGET_ARCH=arm64 \
    TARGET_RECOVERY_ROOT_OUT="$out/recovery/root" \
    INSTALLED_RECOVERYIMAGE_TARGET="$out/recovery.img" \
    BOARD_BOOT_HEADER_VERSION=2 \
    BOARD_RECOVERYIMAGE_PARTITION_SIZE=104857600 \
    BOARD_USES_RECOVERY_AS_BOOT=false \
    BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT=false \
    BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT=false \
    FOX_MAINTAINER_PATCH_VERSION="$version" \
    FOX_BUILD_TYPE=Unofficial FOX_VARIANT=default FOX_DISABLE_UPDATEZIP=0
test -s "$zip"
python3 - "$zip" "$source_image" "$version" <<'PY'
import hashlib,sys,zipfile
from pathlib import Path
p,image=map(Path,sys.argv[1:3])
version=sys.argv[3]
with zipfile.ZipFile(p) as z:
    assert z.testzip() is None
    assert z.getinfo("recovery.img").file_size==104857600
    assert hashlib.sha256(z.read("recovery.img")).hexdigest()==hashlib.sha256(image.read_bytes()).hexdigest()
    updater=z.read("META-INF/com/google/android/update-binary").decode()
    for token in ('TARGET_DEVICE="opkona"','instantnoodle','instantnoodlep','kebab','lemonades','FOX_AB_DEVICE="1"','FOX_INSTALLER_DISABLE_AUTOREBOOT="1"'):
        assert token in updater,token
    assert 'magiskboot' in z.namelist()
    # The upstream signer normalizes ZIP mode bits; recovery extracts updater with 0755.
    assert updater.startswith('#!/system/bin/sh')
    assert 'OPKONA_Install_Dedicated || abort' in updater
    assert z.read("customize.sh").startswith(b"SKIPUNZIP=1\n")
    assert b"id=orangefox_opkona_installer\n" in z.read("module.prop")
    assert ("version=R12.0-"+version+"\n").encode() in z.read("module.prop")
    assert ("R12.0_"+version).encode() in z.read("META-INF/com/google/android/update-binary")
    assert z.read("META-INF/com/google/android/updater-script").strip()==b"#MAGISK"
    import subprocess
    for name in ("META-INF/com/google/android/update-binary","customize.sh"):
        subprocess.run(["sh","-n"],input=z.read(name),check=True)
    assert {'META-INF/MANIFEST.MF','META-INF/CERT.SF','META-INF/CERT.RSA'}.issubset(z.namelist())
    print("OPKONA_OFFICIAL_ZIP_PASS", len(z.namelist()), "entries")
    print("Signature entries:", [n for n in z.namelist() if n.startswith("META-INF/") and n.endswith((".RSA",".SF",".MF"))])
PY
if [[ "$version" == experimental ]]; then
    cp "$zip" "$repo/build-output/OrangeFox-OPKONA-lineage24-gnu-experimental.zip"
    (cd "$repo/build-output" && sha256sum OrangeFox-OPKONA-lineage24-gnu-experimental.zip > SHA256SUMS-lineage24-gnu-zip)
else
    release="$repo/build-output/release-$version"
    mkdir -p "$release"
    name="$(python3 "$repo/scripts/release_version.py" "$version")"
    cp "$source_image" "$release/$name.img"
    cp "$zip" "$release/$name.zip"
    (cd "$release" && sha256sum "$name.img" "$name.zip" > SHA256SUMS)
fi
echo "Official installer ZIP generated and verified, not flashed."
