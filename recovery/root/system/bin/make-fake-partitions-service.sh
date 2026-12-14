#!/system/bin/sh
# Stock OTA compatibility: expose reserve/india images as slot aliases.
# Do not mutate existing userdata files while the backup is running.
# Only use real mounted userdata, never the ramdisk directory underneath it.

make_fake_partition() (
    name="$1"
    data_root="$2"
    mounts="$3"
    by_name="$4"
    boot_by_name="$5"

    case "$name" in reserve|india) ;; *) return 1 ;; esac
    grep -Fq " $data_root " "$mounts" || return 0

    dir="$data_root/$name"
    image="$dir/$name.img"
    [ ! -L "$dir" ] && [ ! -L "$image" ] || return 1
    mkdir -p "$dir" || return 1
    if [ ! -e "$image" ]; then
        # Noclobber: even a concurrent creator must not lose its content.
        (set -C; : > "$image") 2>/dev/null || [ -f "$image" ] || return 1
        echo "make-fake-partitions: $name created" >> /tmp/recovery.log
    fi
    [ -f "$image" ] && [ ! -L "$image" ] || return 1

    for base in "$by_name" "$boot_by_name"; do
        [ -d "$base" ] || continue
        for slot in a b; do
            alias="$base/${name}_$slot"
            # Do not replace real partitions, other symlinks or existing aliases.
            [ ! -e "$alias" ] && [ ! -L "$alias" ] || continue
            ln -s "$image" "$alias" || return 1
        done
    done
)

# Service initialization (the test extracts the function above).
echo "Starting make-fake-partitions service for partitions $*..." >> /tmp/recovery.log
while sleep 1; do
    for name in "$@"; do
        make_fake_partition "$name" /data /proc/mounts /dev/block/by-name /dev/block/bootdevice/by-name
    done
done
