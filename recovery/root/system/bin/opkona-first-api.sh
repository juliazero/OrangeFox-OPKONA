#!/system/bin/sh
# Configure only the launch API of the known Android 10 Kona models.
# Use the Android init early-boot hook before recovery/crypto initialization.
# Never infer the encryption policy from the installed Android version.
set -eu
family=
for prop in ro.boot.prj_version ro.boot.project_name ro.boot.prjname; do
    project=$(getprop "$prop")
    case "$project" in
        19821|19855|19867|19811) candidate=legacy ;;
        19805|20809|20828|20838) candidate=modern ;;
        *) continue ;;
    esac
    if [ -n "$family" ] && [ "$family" != "$candidate" ]; then
        echo "OPKONA: conflicting boot project families; keeping default first API" >&2
        exit 0
    fi
    family=$candidate
done
# 8T/9R and unrecognized hardware keep the existing build configuration.
[ "$family" = legacy ] || exit 0
[ "$(getprop ro.product.first_api_level)" = 29 ] && exit 0
resetprop ro.product.first_api_level 29
[ "$(getprop ro.product.first_api_level)" = 29 ] || exit 1
