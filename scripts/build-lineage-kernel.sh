#!/bin/bash
set -euo pipefail
root=/home/builder/fox-opkona
src="$root/kernel/oneplus/sm8250"
out="$root/out-kernel-lineage24-clang20"
rev=9a15643e7397578ccbc356a20e9cc25c02e114f6
test "$(cat "$root/.opkona-build-root")" = OPKONA
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
git -C "$src" diff --quiet HEAD --
mkdir -p "$out"
exec 9>"$root/.opkona-kernel.lock"
flock -n 9
export PATH="/home/builder/aera-16/prebuilts/clang/host/linux-x86/clang-r547379/bin:$root/prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9/bin:$root/prebuilts/gcc/linux-x86/arm/arm-linux-androideabi-4.9/bin:$PATH"
export KBUILD_BUILD_USER=orangefox KBUILD_BUILD_HOST=opkona
export ARCH=arm64
args=( -C "$src" O="$out" ARCH=arm64 LLVM=1 LLVM_IAS=1 CROSS_COMPILE=aarch64-linux-android- CROSS_COMPILE_ARM32=arm-linux-androideabi- DTC_EXT="$root/prebuilts/misc/linux-x86/dtc/dtc" )
if [[ "${1:-config}" == config ]]; then
    make "${args[@]}" vendor/kona-perf_defconfig vendor/oplus.config
    "$src/scripts/config" --file "$out/.config" --enable RD_GZIP --enable RD_LZMA --enable IKCONFIG --enable IKCONFIG_PROC --set-str LOCALVERSION "-OrangeFox-Kona" --disable LOCALVERSION_AUTO
    make "${args[@]}" olddefconfig
    grep -E '^CONFIG_(RD_GZIP|RD_LZMA|IKCONFIG|IKCONFIG_PROC|DRM_MSM|DRM_OPLUS_NOTIFY|TOUCHPANEL_OPLUS|EXT4_FS|F2FS_FS|EROFS_FS|FS_ENCRYPTION|FS_ENCRYPTION_INLINE_CRYPT|BLK_INLINE_ENCRYPTION|DM_DEFAULT_KEY|SCSI_UFS_CRYPTO|USB_CONFIGFS_F_FS|BUILD_ARM64_DT_OVERLAY)=' "$out/.config"
    echo "Modules:"
    grep '=m$' "$out/.config" || true
elif [[ "$1" == build ]]; then
    test -s "$out/.config"
    make "${args[@]}" -j6 Image dtbs
    test -s "$out/arch/arm64/boot/Image"
    find "$out/arch/arm64/boot/dts/vendor/oplus" -type f \( -name '*.dtb' -o -name '*.dtbo' \) -printf '%f %s\n' | sort
else
    exit 2
fi
