SKIPUNZIP=1
# One-shot installer: root-manager shells source this script. No runtime
# module, boot patch, or automatic reboot is needed for OPKONA.
[ "$BOOTMODE" = true ] || abort "Use the recovery installer in recovery."
[ -n "$ZIPFILE" ] && [ -r "$ZIPFILE" ] || abort "Missing installer ZIP."
opkona_id=orangefox_opkona_installer
opkona_live=/data/adb/modules/$opkona_id
opkona_staged=/data/adb/modules_update/$opkona_id
case "$MODPATH" in "$opkona_live"|"$opkona_staged") ;; *) abort "Unexpected installer directory.";; esac
for opkona_dir in "$opkona_live" "$opkona_staged"; do
    [ ! -L "$opkona_dir" ] || abort "Unexpected installer directory symlink."
done
opkona_dispatch() (
    umask 077
    work=$(mktemp -d /data/adb/orangefox-opkona-install.XXXXXX) || exit 1
    trap 'rm -rf "$work"' EXIT
    unzip -p "$ZIPFILE" META-INF/com/google/android/update-binary > "$work/update-binary" || exit 1
    [ -s "$work/update-binary" ] || exit 1
    /system/bin/sh "$work/update-binary" 3 1 "$ZIPFILE"
)
opkona_dispatch || abort "OrangeFox installation failed."
# As on OP6xT, leave no active module. KernelSU can copy module.prop after
# customize.sh exits, so retain inert metadata with removal markers there.
cd / || exit 1
rm -rf "$opkona_live" "$opkona_staged" || abort "Recovery installed, but installer cleanup failed."
if [ "${KSU:-false}" = true ]; then
    mkdir -p "$opkona_live" "$opkona_staged" || abort "Cannot mark temporary installer for removal."
    unzip -p "$ZIPFILE" module.prop > "$opkona_staged/module.prop" &&
        [ -s "$opkona_staged/module.prop" ] &&
        cp "$opkona_staged/module.prop" "$opkona_live/module.prop" &&
        touch "$opkona_live/remove" "$opkona_staged/remove" \
              "$opkona_live/disable" "$opkona_staged/disable" \
              "$opkona_live/skip_mount" "$opkona_staged/skip_mount" ||
        abort "Recovery installed, but temporary installer cleanup failed."
    ui_print "- KernelSU temporary entry marked for removal at reboot."
fi
ui_print "- Installation complete. Reboot to recovery manually."
exit 0
