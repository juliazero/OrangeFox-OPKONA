#!/usr/bin/env bash
# Private experimental build, with the verified V34 kernel as a control.
set -Eeuo pipefail
trap 'rc=$?; echo "OPKONA build failed at line $LINENO (rc=$rc)" >&2; exit "$rc"' ERR
if [[ $# -lt 2 || $# -gt 3 || ( $# -eq 3 && $3 != --prepare-only ) ]]; then
    echo "Usage: $0 <dedicated OrangeFox 12.1 checkout> <V34 reference image> [--prepare-only]" >&2
    exit 2
fi
tree="$(cd "$(dirname "$0")" && pwd)"
root="$(realpath -e "$1")"
reference="$(realpath -e "$2")"
mode="${3:-build}"
export OPKONA_RAMDISK_COMPRESSION="${OPKONA_RAMDISK_COMPRESSION:-gzip}"
case "$OPKONA_RAMDISK_COMPRESSION" in gzip|lzma) ;; *) echo "Unsupported ramdisk compression" >&2; exit 2 ;; esac
export OPKONA_KERNEL_PROFILE="${OPKONA_KERNEL_PROFILE:-lineage24-gnu}"
case "$OPKONA_KERNEL_PROFILE" in reference|lineage24|lineage24-exact|lineage24-gnu) ;; *) echo "Unknown kernel profile" >&2; exit 2 ;; esac
if [[ $(uname -s) != Linux || $(id -u) == 0 ]]; then
    echo "Use a non-root Linux build host." >&2; exit 1
fi
if [[ ! -f "$root/.opkona-build-root" || $(cat "$root/.opkona-build-root") != OPKONA ]]; then
    echo "Refusing to modify a source tree without a dedicated OPKONA marker." >&2; exit 1
fi
if [[ -e "$root/bootable/recovery/.op6xt-legacy-pie-stage.json" ||
      -e "$root/device/oneplus/fajita" || -e "$root/device/oneplus/enchilada" ||
      -e "$root/device/oneplus/op6xt" ]]; then
    echo "Refusing to modify the OP6xT source tree." >&2; exit 1
fi
test -f "$root/build/envsetup.sh"
test -d "$root/vendor/recovery"
test -d "$root/device/qcom/common"
test -d "$root/device/qcom/twrp-common"
test -d "$root/vendor/qcom/opensource/commonsys-intf/display"
if ! git -c core.filemode=false -C "$tree" diff --quiet --ignore-cr-at-eol HEAD -- || ! git -C "$tree" diff --cached --quiet; then
    echo "Commit the device-tree sources before staging a reproducible build." >&2; exit 1
fi
exec 9>"$root/.opkona-build.lock"
flock -n 9 || { echo "An OPKONA build is already using this checkout." >&2; exit 1; }
python3 "$tree/scripts/test_renderer.py" "$root"
python3 "$tree/scripts/test_audit_fstab.py"
python3 "$tree/scripts/test_upstream_fbe_parser.py" "$root"
python3 "$tree/scripts/test_first_api.py"
python3 "$tree/scripts/test_fake_partitions.py"
mkdir -p "$root/device/oneplus"
dest="$root/device/oneplus/opkona"
commit="$(git -C "$tree" rev-parse HEAD)"
if [[ -e "$dest" ]]; then
    test -f "$dest/.opkona-device-stage"
    old_commit="$(cat "$dest/.opkona-device-stage")"
    if [[ "$old_commit" != "$commit" ]]; then
        # Script/doc-only revisions can reuse the staged device tree.
        if ! git -C "$tree" diff --quiet "$old_commit" "$commit" -- Android.bp Android.mk AndroidProducts.mk device.mk ofox_opkona.mk system.prop recovery.wipe ofox.dependencies bootctrl gpt-utils prebuilt recovery ':(exclude)prebuilt/lineage24-gnu/**'; then
            echo "Staged device files changed between revisions. Move the old staged directory before rebuilding." >&2; exit 1
        fi
        # Only these two configuration files may be updated in place, and
        # only if the previous staged bytes match their recorded Git blobs.
        python3 "$tree/scripts/update_staged_config.py" "$tree" "$dest" "$old_commit" "$commit"
        printf '%s\n' "$commit" > "$dest/.opkona-device-stage"
    fi
else
    stage="$(mktemp -d "$root/device/oneplus/.opkona-stage.XXXXXX")"
    trap 'rm -rf -- "$stage"' EXIT
    git -C "$tree" archive "$commit" -- Android.bp Android.mk AndroidProducts.mk \
        BoardConfig.mk device.mk ofox_opkona.mk vendorsetup.sh system.prop \
        recovery.wipe ofox.dependencies bootctrl gpt-utils prebuilt recovery | tar -xf - -C "$stage"
    if [[ "$OPKONA_KERNEL_PROFILE" == reference ]]; then
        python3 "$tree/scripts/materialize_reference_kernel.py" "$reference" "$stage"
    fi
    printf '%s\n' "$commit" > "$stage/.opkona-device-stage"
    mv -T -- "$stage" "$dest"
    trap - EXIT
fi
if [[ "$OPKONA_KERNEL_PROFILE" == reference ]]; then
    python3 "$tree/scripts/materialize_reference_kernel.py" "$reference" "$dest"
fi
verify_args=()
output_name=OrangeFox-OPKONA-experimental.img
audit_name=opkona-image-audit.json
sums_name=SHA256SUMS
if [[ "$OPKONA_KERNEL_PROFILE" == lineage24 || "$OPKONA_KERNEL_PROFILE" == lineage24-exact || "$OPKONA_KERNEL_PROFILE" == lineage24-gnu ]]; then
    if [[ "$OPKONA_KERNEL_PROFILE" == lineage24-gnu ]]; then
        bundle="$tree/prebuilt/lineage24-gnu"
        python3 "$tree/scripts/test_kona_overlays.py" "$root" "$bundle"
    elif [[ "$OPKONA_KERNEL_PROFILE" == lineage24-exact ]]; then
        bundle="$root/out-kernel-lineage24-exact/opkona-bundle"
    else
        bundle="$root/out-kernel-lineage24-clang20/opkona-bundle"
    fi
    python3 "$tree/scripts/stage_lineage_bundle.py" "$bundle" "$dest/prebuilt/$OPKONA_KERNEL_PROFILE"
    verify_args=("$dest/prebuilt/$OPKONA_KERNEL_PROFILE")
    output_name=OrangeFox-OPKONA-$OPKONA_KERNEL_PROFILE-experimental.img
    audit_name=opkona-$OPKONA_KERNEL_PROFILE-image-audit.json
    sums_name=SHA256SUMS-$OPKONA_KERNEL_PROFILE
fi
python3 "$tree/scripts/prepare_build_dependencies.py" "$root"
if git -C "$root/system/core" apply --reverse --check "$tree/scripts/liblp-grow-live-size.patch" 2>/dev/null; then
  echo "liblp live-size API already staged"
else
  git -C "$root/system/core" apply --check "$tree/scripts/liblp-grow-live-size.patch"
  git -C "$root/system/core" apply "$tree/scripts/liblp-grow-live-size.patch"
fi
python3 "$tree/scripts/prepare_cpu_rendering.py" "$root"
python3 "$tree/scripts/prepare_kona_ui.py" "$root"
python3 "$tree/scripts/prepare_kona_wake.py" "$root"
python3 "$tree/scripts/prepare_kona_status.py" "$root"
python3 "$tree/scripts/prepare_kona_credentials.py" "$root"
python3 "$tree/scripts/prepare_kona_text_layout.py" "$root"
python3 "$tree/scripts/prepare_kona_rom_identity.py" "$root"
python3 "$tree/scripts/prepare_kona_apatch.py" "$root"
python3 "$tree/scripts/prepare_backup_diagnostics.py" "$root"
python3 "$tree/scripts/prepare_sideload_buffers.py" "$root"
python3 "$tree/scripts/prepare_kona_gestures.py" "$root"
python3 "$tree/scripts/prepare_kona_touch_endpoints.py" "$root"
python3 "$tree/scripts/prepare_kona_edge_diagnostics.py" "$root"
python3 "$tree/scripts/prepare_kona_theme_reload.py" "$root"
python3 "$tree/scripts/test_kona_theme_reload.py" "$root"
python3 "$tree/scripts/prepare_kona_mtp.py" "$root"
python3 "$tree/scripts/test_kona_mtp.py" "$root"
if [[ "$OPKONA_KERNEL_PROFILE" == lineage24-gnu ]]; then
    python3 "$tree/scripts/test_kona_panel_layout.py" "$root"
fi
python3 "$tree/scripts/prepare_minui_relink.py" "$root"
python3 "$tree/scripts/prepare_kona_fastbootd.py" "$root"
python3 "$tree/scripts/prepare_kona_reflash.py" "$root"
python3 "$tree/scripts/prepare_fox_vendor_hook.py" "$root"
echo "Prepared OPKONA $commit; recovery source $(git -C "$root/bootable/recovery" rev-parse HEAD)"
if [[ "$mode" == --prepare-only ]]; then exit 0; fi

cd "$root"
export OUT_DIR="$root/out-opkona-reference"
export OPKONA_USE_REFERENCE_KERNEL=1
# Android envsetup contains nonzero tests as ordinary control flow.
trap - ERR
set +e +u +E +o pipefail
source build/envsetup.sh
declare -F lunch >/dev/null && declare -F mka >/dev/null || exit 1
source device/oneplus/opkona/vendorsetup.sh || exit 1
export OF_FORCE_PREBUILT_KERNEL=1
export OF_MAINTAINER=juliazero
lunch ofox_opkona-eng || exit 1
[[ "$TARGET_PRODUCT" == ofox_opkona ]] || exit 1
# OrangeFox's vendor hook imports its build variables from this file.
# Store only the build-specific variables, not the entire process environment.
export FOX_MANIFEST_ROOT="$root"
export OUT="$OUT_DIR/target/product/opkona"
mkdir -p /tmp/opkona || exit 1
(umask 077; export -p | grep -E '^declare -x (FOX_|OF_|TW_|TARGET_PRODUCT=|OUT=|OUT_DIR=|ANDROID_BUILD_TOP=|AB_OTA_UPDATER=)' > /tmp/opkona/fox_env.sh) || exit 1
mka -j"${OPKONA_JOBS:-4}" recoveryimage || exit 1
image="$OUT_DIR/target/product/opkona/recovery.img"
[[ -s "$image" ]] || { echo "Missing recovery.img" >&2; exit 1; }
python3 "$tree/scripts/audit_reference_images.py" "$image" --output "$OUT_DIR/opkona-image-audit.json" || exit 1
python3 "$tree/scripts/verify_build_image.py" "$image" "$OPKONA_RAMDISK_COMPRESSION" "${verify_args[@]}" || exit 1
python3 "$tree/scripts/verify_relinked_minui.py" "$image" "$OUT/system/lib64/libminuitwrp.so" || exit 1
python3 "$tree/scripts/verify_kona_extras.py" "$image" || exit 1
"$OUT_DIR/host/linux-x86/bin/avbtool" verify_image --image "$image" || exit 1
mkdir -p "$tree/build-output"
cp -- "$image" "$tree/build-output/$output_name" || exit 1
cp -- "$OUT_DIR/opkona-image-audit.json" "$tree/build-output/$audit_name" || exit 1
(cd "$tree/build-output" && sha256sum "$output_name" > "$sums_name")
echo "Build complete; experimental image only. No flash or release."
