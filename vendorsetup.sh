export TARGET_ARCH="arm64-v8a"

# Some about us
# Original OPKONA device tree: Wishmasterflo
export OF_MAINTAINER=juliazero

# Build environment stuffs
export FOX_BUILD_DEVICE="OnePlus8T"
export ALLOW_MISSING_DEPENDENCIES=true
export FOX_USE_TWRP_RECOVERY_IMAGE_BUILDER=1
export TARGET_DEVICE_ALT="kebab, Kebab, instantnoodle, instantnoodlep, lemonades, lemonkebab, OnePlus8, OnePlus 8, OnePlus8T, OnePlus 8T, OnePlus8Pro, OnePlus9R"
export FOX_TARGET_DEVICES="kebab, Kebab, instantnoodle, instantnoodlep, lemonades, lemonkebab, OnePlus8, OnePlus 8, OnePlus8T, OnePlus 8T, OnePlus8Pro, OnePlus9R"
export BUILD_USERNAME="nobody"
export BUILD_HOSTNAME="android-build"

# Use magisk boot for patching
export OF_USE_MAGISKBOOT=1
export OF_USE_MAGISKBOOT_FOR_ALL_PATCHES=1

# We have a/b partitions
export FOX_AB_DEVICE=1
export FOX_VIRTUAL_AB_DEVICE=1
export OF_AB_DEVICE_WITH_RECOVERY_PARTITION=1
export OF_RECOVERY_AB_FULL_REFLASH_RAMDISK=1

# Screen specifications
# Logical 1080px theme coordinates; keep the left corner camera clear.
export OF_STATUS_INDENT_LEFT=180
export OF_STATUS_INDENT_RIGHT=32
export OF_ALLOW_DISABLE_NAVBAR=0
export OF_CLOCK_POS=0
export OF_SCREEN_H=2400
# 1080px reference: camera center y=68.5, cutout rectangle 164x123.
# 8 Pro scales from 1440px: camera center 59.625 and safe left edge 177.
# 108px header; retain the icon center independently of header height.
export OF_STATUS_H=108
unset FOX_NO_BLANK_DT2W

# Device stuff
export OF_NO_TREBLE_COMPATIBILITY_CHECK=1
export OF_FBE_METADATA_MOUNT_IGNORE=1
export OF_USE_LEGACY_BATTERY_SERVICES=1

# Run a process after formatting data to work-around MTP issues
export OF_RUN_POST_FORMAT_PROCESS=1

# OTA for custom ROMs
export OF_SUPPORT_ALL_PAYLOAD_OTA_UPDATES=1
export OF_SUPPORT_ALL_BLOCK_OTA_UPDATES=0
export OF_FIX_OTA_UPDATE_MANUAL_FLASH_ERROR=1
export OF_DISABLE_MIUI_OTA_BY_DEFAULT=1

# Quick Backup list
export OF_QUICK_BACKUP_LIST="/boot;/data;/super;"

# Set default Keymaster Version
export OF_DEFAULT_KEYMASTER_VERSION=4.1

# Dont install AROMAFM
export FOX_DELETE_AROMAFM=1

# Add some extras
export FOX_USE_ZIP_BINARY=1
export FOX_USE_TAR_BINARY=1
export FOX_USE_BUSYBOX_BINARY=1
export FOX_USE_BASH_SHELL=1
export OPKONA_RAMDISK_COMPRESSION="${OPKONA_RAMDISK_COMPRESSION:-gzip}"
case "$OPKONA_RAMDISK_COMPRESSION" in
    gzip) export OF_USE_LZMA_COMPRESSION=0 ;;
    lzma) export OF_USE_LZMA_COMPRESSION=1 ;;
    *) echo "Unsupported OPKONA ramdisk compression: $OPKONA_RAMDISK_COMPRESSION" >&2; return 1 ;;
esac
export FOX_USE_NANO_EDITOR=1
export OF_DONT_KEEP_LOG_HISTORY=1
export OF_NO_SPLASH_CHANGE=1
export FOX_INSTALLER_DISABLE_AUTOREBOOT=1
