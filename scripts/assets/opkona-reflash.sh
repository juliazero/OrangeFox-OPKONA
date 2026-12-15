#!/system/bin/sh
# OPKONA has two dedicated 100 MiB recovery partitions. Preserve the exact
# running image before a ROM updater can overwrite it; never borrow the
# kernel/DT from an overwritten partition or modify boot/system/slot metadata.
set -eu
umask 077
blocks=/dev/block/by-name
state=/tmp/opkona-reflash
magiskboot=/sbin/magiskboot
size=104857600
fail() { echo "OPKONA reflash: $*" >&2; exit 1; }
digest() {
    line=$(sha256sum "$1") || return 1
    value="${line%% *}"
    case "$value" in ''|*[!0-9a-f]*) return 1;; esac
    [ "${#value}" -eq 64 ] || return 1
    printf '%s\n' "$value"
}
layout() {
    running=$(getprop ro.boot.slot_suffix)
    case "$running" in _a) other=_b;; _b) other=_a;; *) fail "invalid booted slot";; esac
    for slot in _a _b; do
        part="$blocks/recovery$slot"
        [ -b "$part" ] || fail "missing recovery$slot"
        [ "$(blockdev --getsize64 "$part")" = "$size" ] || fail "unexpected recovery$slot size"
    done
    [ "$(readlink -f "$blocks/recovery_a")" != "$(readlink -f "$blocks/recovery_b")" ] || fail "recovery aliases coincide"
    build=$(getprop ro.build.fox_id)
    [ -n "$build" ] || fail "missing running recovery build ID"
    banner=$(cat /proc/version)
    [ -n "$banner" ] || fail "missing running kernel version"
}
valid_cache() {
    [ -f "$state/recovery.img" ] && [ -f "$state/build" ] &&
    [ -f "$state/kernel-version" ] && [ -f "$state/sha256" ] &&
    [ "$(cat "$state/build")" = "$build" ] &&
    [ "$(cat "$state/kernel-version")" = "$banner" ] &&
    [ "$(stat -c %s "$state/recovery.img")" = "$size" ] &&
    [ "$(digest "$state/recovery.img")" = "$(cat "$state/sha256")" ]
}
capture() {
    layout
    if valid_cache; then
        echo "OPKONA reflash: verified preserved image already available"
        return 0
    fi
    [ -x "$magiskboot" ] || fail "missing magiskboot"
    tmp=$(mktemp -d /tmp/opkona-reflash.XXXXXX)
    trap 'rm -rf "$tmp"' EXIT
    trap 'exit 1' HUP INT TERM
    for slot in "$running" "$other"; do
        part="$blocks/recovery$slot"
        dd if="$part" of="$tmp/recovery.img" bs=1048576 || fail "cannot read recovery$slot"
        [ "$(stat -c %s "$tmp/recovery.img")" = "$size" ] || fail "short recovery read"
        sum=$(digest "$tmp/recovery.img") || fail "cannot hash snapshot"
        [ "$sum" = "$(digest "$part")" ] || fail "recovery$slot changed during capture"
        rm -rf "$tmp/inspect"
        mkdir "$tmp/inspect"
        if (cd "$tmp/inspect" && "$magiskboot" unpack ../recovery.img &&
            "$magiskboot" cpio ramdisk.cpio "extract prop.default extracted.prop" &&
            [ -s dtb ] && [ -s recovery_dtbo ] &&
            grep -Fxq "ro.build.fox_id=$build" extracted.prop &&
            strings kernel | grep -Fxq "$banner"); then
            rm -rf "$tmp/inspect"
            printf '%s\n' "$build" > "$tmp/build"
            printf '%s\n' "$banner" > "$tmp/kernel-version"
            printf '%s\n' "$sum" > "$tmp/sha256"
            rm -rf "$state"
            mv "$tmp" "$state"
            echo "OPKONA reflash: preserved complete running image from recovery$slot"
            return 0
        fi
        echo "OPKONA reflash: recovery$slot does not match the running build/kernel"
    done
    fail "no complete installed image matches this recovery; install the full OrangeFox ZIP or IMG first"
}
restore() {
    layout
    valid_cache || fail "no valid preserved recovery image"
    sum=$(cat "$state/sha256")
    # Keep the booted recovery untouched until the other slot is verified.
    for slot in "$other" "$running"; do
        part="$blocks/recovery$slot"
        current=$(digest "$part") || fail "cannot hash recovery$slot"
        if [ "$current" = "$sum" ]; then
            echo "OPKONA reflash: recovery$slot already matches"
            continue
        fi
        if [ "${1:-write}" = plan ]; then
            echo "OPKONA reflash: would restore recovery$slot"
            continue
        fi
        blockdev --setrw "$part" || fail "cannot unlock recovery$slot"
        dd if="$state/recovery.img" of="$part" bs=1048576 || fail "write failed on recovery$slot"
        sync
        [ "$(digest "$part")" = "$sum" ] || fail "readback mismatch on recovery$slot"
        echo "OPKONA reflash: recovery$slot verified"
    done
    echo "OPKONA reflash: complete"
}
case "${1:-}" in
    capture) capture;;
    restore) restore;;
    plan) restore plan;;
    manual) capture; restore;;
    *) fail "invalid operation";;
esac
