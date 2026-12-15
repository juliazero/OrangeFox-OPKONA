"""Harden the upstream ZIP installer for OPKONA's dedicated recovery layout.

No boot/vendor_boot fallback. Android boot-mode installs update only recovery;
they do not mount or patch the running ROM, remove root, or reboot.
"""
from pathlib import Path
import sys
def stage(root, version="experimental"):
    from release_version import Release
    version_code = 1 if version == "experimental" else Release(version).version_code
    p=Path(root)/"vendor/recovery/installer/META-INF/com/google/android/update-binary"
    s=p.read_text()
    def replace(a,b):
        nonlocal s
        if b in s:return
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b,1)
    replace('ps | grep zygote | grep -v grep >/dev/null && BOOTMODE=true\n$BOOTMODE || ps -A 2>/dev/null | grep zygote | grep -v grep >/dev/null && BOOTMODE=true',
            'ps | grep zygote | grep -v grep >/dev/null && BOOTMODE=true\n$BOOTMODE || ps -A 2>/dev/null | grep zygote | grep -v grep >/dev/null && BOOTMODE=true\n[ "$($GETPROP sys.boot_completed)" = 1 ] && BOOTMODE=true')
    replace('   unzip -o "$ZIPFILE"\n}', '   unzip -o "$ZIPFILE" || abort "Cannot extract OrangeFox ZIP"\n}')
    # Preserve the upstream generic functions, but route this device exclusively
    # to its dedicated partitions. No accidental boot partition flashing.
    replace('# install the recovery\nInstall_Recovery() {',
'''# OPKONA: only dedicated recovery partitions are supported.
OPKONA_Install_Dedicated() (
    set -eu
    die() { ui_print "! $*"; exit 1; }
    slot=$($GETPROP ro.boot.slot_suffix)
    case "$slot" in _a) other=_b;; _b) other=_a;; *) die "Invalid boot slot";; esac
    image="$EX_DIR/recovery.img"
    [ -f "$image" ] && [ "$(stat -c %s "$image")" = 104857600 ] || die "Invalid recovery image size"
    for suffix in _a _b; do
        part="$RECOVERY_PARTITION$suffix"
        [ -b "$part" ] || die "Missing recovery$suffix"
        [ "$(blockdev --getsize64 "$part")" = 104857600 ] || die "Unexpected recovery$suffix size"
    done
    [ "$(readlink -f "${RECOVERY_PARTITION}_a")" != "$(readlink -f "${RECOVERY_PARTITION}_b")" ] || die "Recovery aliases coincide"
    [ "$(id -u)" = 0 ] || die "Root required"
    if [ "$BOOTMODE" = true ]; then
        [ "$($GETPROP sys.boot_completed)" = 1 ] || die "Android not fully booted"
        OPKONA_Bootloader_Unlocked || die "Unlocked bootloader required"
        # Require a verifiable idle OTA and no snapshot merge. Older HALs
        # without status reporting must use recovery installation instead.
        OPKONA_Android_Idle || die "OTA state unavailable or busy; install from recovery"
    fi
    sum=$(sha256sum "$image") || die "Cannot hash recovery"
    sum=${sum%% *}
    case "$sum" in ''|*[!0-9a-f]*) die "Invalid image digest";; esac
    [ "${#sum}" = 64 ] || die "Invalid image digest length"
    # Check both partitions before touching either, write inactive first,
    # verify each whole partition, and skip identical images.
    for suffix in "$other" "$slot"; do
        part="$RECOVERY_PARTITION$suffix"
        actual=$(sha256sum "$part") || die "Cannot read recovery$suffix"
        [ "${actual%% *}" != "$sum" ] || { ui_print "- Recovery$suffix already matches"; continue; }
        if [ "$BOOTMODE" = true ]; then
            OPKONA_Android_Idle || die "OTA state changed"
            [ "$($GETPROP ro.boot.slot_suffix)" = "$slot" ] || die "Boot slot changed"
        fi
        blockdev --setrw "$part" || die "Cannot unlock recovery$suffix"
        dd if="$image" of="$part" bs=1048576 || die "Write failed: recovery$suffix"
        sync
        actual=$(sha256sum "$part") || die "Cannot verify recovery$suffix"
        [ "${actual%% *}" = "$sum" ] || die "Readback mismatch: recovery$suffix"
        ui_print "- Recovery$suffix verified"
    done
)
OPKONA_Bootloader_Unlocked() (
    # Prefer the kernel boot parameters over potentially overridden Android properties.
    states=$({ tr ' ' '\\n' </proc/cmdline; cat /proc/bootconfig 2>/dev/null || true; } |
        sed -n 's/^androidboot.verifiedbootstate[[:space:]]*=[[:space:]]*//p' | tr -d '"' | sort -u)
    case "$states" in orange) exit 0;; "") ;; *) exit 1;; esac
    [ "$($GETPROP ro.boot.flash.locked)" = 0 ] &&
    [ "$($GETPROP ro.boot.verifiedbootstate)" = orange ]
)
OPKONA_Aidl_Boot_Query() (
    # Stable IBootControl v1 read-only transactions, never setters.
    svc=android.hardware.boot.IBootControl/default
    version=$(service call "$svc" 16777215 2>/dev/null) || exit 1
    case "$version" in *"00000000 00000001 "*) ;; *) exit 1;; esac
    case "$1" in 1|2|3|4) ;; *) exit 1;; esac
    out=$(service call "$svc" "$1" 2>/dev/null) || exit 1
    printf '%s\\n' "$out" | sed -n 's/^Result: Parcel([[:space:]]*00000000 \([0-9a-f]\{8\}\)[[:space:]].*/\\1/p'
)
OPKONA_Android_Idle() (
    # No control operations; query the current state only.
    if command -v bootctl >/dev/null 2>&1; then
        [ "$(bootctl get-number-slots 2>/dev/null)" = 2 ] || exit 1
        case "$($GETPROP ro.boot.slot_suffix):$(bootctl get-current-slot 2>/dev/null)" in _a:0|_b:1) ;; *) exit 1;; esac
        [ "$(bootctl get-snapshot-merge-status 2>/dev/null | tr A-Z a-z)" = none ] || exit 1
    else
        [ "$(OPKONA_Aidl_Boot_Query 3)" = 00000002 ] || exit 1
        current=$(OPKONA_Aidl_Boot_Query 2)
        case "$($GETPROP ro.boot.slot_suffix):$current" in _a:00000000|_b:00000001) ;; *) exit 1;; esac
        [ "$(OPKONA_Aidl_Boot_Query 1)" = "$current" ] || exit 1
        [ "$(OPKONA_Aidl_Boot_Query 4)" = 00000000 ] || exit 1
    fi
    status=$(timeout 3 update_engine_client --follow 2>&1 || true)
    states=$(printf '%s\\n' "$status" | sed -n 's/.*onStatusUpdate([^()]* (\\([0-9][0-9]*\\)),.*/\\1/p' | sort -u)
    [ "$states" = 0 ]
)
# install the recovery
Install_Recovery() {'''.replace('\\$','$'))
    replace('\t\tInstall_Recovery\n\n\t\t[ "$ERROR_CODE" = "1" ] && {',
            '\t\tOPKONA_Install_Dedicated || abort "Recovery installation failed; do not reboot until recovery is repaired."\n\t\tFOX_AB_DEVICE_WITH_RECOVERY_PARTITION=1\n\n\t\t[ "$ERROR_CODE" = "1" ] && {')
    replace('\tPERSIST_PATH=$(find_persist)', '\tif [ "$BOOTMODE" = true ]; then PERSIST_PATH=unused; else PERSIST_PATH=$(find_persist); fi')
    replace('\tinternal_SD=$(Install_OrangeFox_Extras_To_sdcard)',
            '''\tif [ "$BOOTMODE" = true ]; then
\t    ui_print "- Recovery installed and verified on both slots."
\t    ui_print "- Reboot to recovery manually. Root and Android were not modified."
\t    rm -rf "$EX_DIR"
\t    exit 0
\tfi
\tinternal_SD=$(Install_OrangeFox_Extras_To_sdcard)''')
    # An exact allow-list avoids the upstream grep -w regex/partial-match case.
    replace("CheckRequirements() {", """CheckRequirements() {
   case "$PRODUCT_DEVICE" in
      opkona|OnePlus8|OnePlus8T|OnePlus8Pro|OnePlus9R|"OnePlus 8"|"OnePlus 8T"|kebab|Kebab|instantnoodle|instantnoodlep|lemonades|lemonkebab) ;;
      *) abort "Unsupported OPKONA device: $PRODUCT_DEVICE";;
   esac
""")
    # Upstream ui_print consumes all arguments with shift. Its final test
    # must also work inside the dedicated installer's nounset subshell.
    replace('until [ ! "$1" ]; do', 'until [ ! "${1:-}" ]; do')
    # Keep upstream extras, but do not modify installed Android or reset settings.
    # Preserve pre-existing backups and storage mounts.
    replace('# Prevent the stock recovery from replacing this recovery\n\tMountThemAll\n\t\n\tif [ "$FOX_VANILLA_BUILD" = "1" ]; then\n\t   ui_print "- Not disabling stock recovery overwrites!"\t\n\telse\n\t   ui_print "- Disabling stock recovery overwrites..."\n\t   Disable_stock_recovery_overwrites\n\tfi\n\t\n\tLogFreshInstall\n\t\n\t[ "$FOX_RESET_SETTINGS" != "disabled" ] && Reset_Settings "$internal_SD"\n\n', '# OPKONA: dedicated A/B recovery only, no ROM or persist patching.\n\tui_print "- Preserving Android partitions and OrangeFox settings."\n\n')
    replace('# umount\n\tUnMountThemAll\n', '# OPKONA: preserve existing mount state.\n')
    replace('\t\t[ "$internal_SD" = "/sdcard" ] && umount_part "$internal_SD" > /dev/null 2>&1\n', '\t\t# Keep existing internal storage mount.\n')
    replace('\t   package_extract_dir "sdcard" "$internal_SD"\n\t   chcon -R "u:object_r:media_rw_data_file:s0" "$internal_SD/Fox"\n\t   chown -R "media_rw:media_rw" "$internal_SD/Fox"', '\t   package_extract_dir "sdcard" "$internal_SD" || abort "Cannot install FoxFiles"\n\t   chcon -R "u:object_r:media_rw_data_file:s0" "$internal_SD/Fox/FoxFiles" "$internal_SD/Fox/fox.bashrc"\n\t   chown -R "media_rw:media_rw" "$internal_SD/Fox/FoxFiles" "$internal_SD/Fox/fox.bashrc"')
    p.write_text(s)
    installer=p.parents[4]
    # The upstream vendor ZIP builder copies these before signing.
    (installer/"customize.sh").write_bytes((Path(__file__).with_name("assets")/"opkona-root-customize.sh").read_bytes())
    (installer/"module.prop").write_text("\n".join((
        "id=orangefox_opkona_installer", "name=OrangeFox OPKONA Installer",
        f"version=R12.0-{version}", f"versionCode={version_code}", "author=juliazero",
        "description=One-shot recovery installer; no runtime modifications.", "")))
    print("OPKONA_INSTALLER_STAGE_PASS")
if __name__=="__main__":stage(sys.argv[1], sys.argv[2] if len(sys.argv)>2 else "experimental")
