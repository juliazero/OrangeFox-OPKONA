"""Restore the OrangeFox before-image vendor hook in the pinned AOSP 12.1 build."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
p=root/"build/make/core/Makefile"
s=p.read_text()
anchor='\t# Modifying ramdisk contents...\n'
hook='# Darth9\nifneq ($(NOT_ORANGEFOX),1)\n\tbash vendor/recovery/OrangeFox_A12.sh FOX_VENDOR_CMD="Fox_Before_Recovery_Image" \\\n  \tFOX_MANIFEST_VER="12.1" \\\n  \tBOARD_BOOT_HEADER_VERSION="$(BOARD_BOOT_HEADER_VERSION)" \\\n  \tTARGET_ARCH="$(TARGET_ARCH)" \\\n\tTARGET_RECOVERY_ROOT_OUT="$(TARGET_RECOVERY_ROOT_OUT)" \\\n\tTARGET_VENDOR_RAMDISK_OUT="$(TARGET_VENDOR_RAMDISK_OUT)" \\\n\tMKBOOTIMG="$(MKBOOTIMG)" \\\n\tMKBOOTFS="$(MKBOOTFS)" \\\n\tINTERNAL_RECOVERYIMAGE_ARGS=\'"$(INTERNAL_RECOVERYIMAGE_ARGS)"\' \\\n\tINTERNAL_MKBOOTIMG_VERSION_ARGS="$(INTERNAL_MKBOOTIMG_VERSION_ARGS)" \\\n\tBOARD_MKBOOTIMG_ARGS=\'"$(BOARD_MKBOOTIMG_ARGS)"\' \\\n\tTARGET_OUT="$(TARGET_OUT)" \\\n  \tCOMPRESSION_COMMAND="$(COMPRESSION_COMMAND)" \\\n  \tINSTALLED_RECOVERYIMAGE_TARGET="$(INSTALLED_RECOVERYIMAGE_TARGET)" \\\n  \tBOARD_BOOTIMAGE_PARTITION_SIZE=$(BOARD_BOOTIMAGE_PARTITION_SIZE) \\\n  \tBOARD_RECOVERYIMAGE_PARTITION_SIZE=$(BOARD_RECOVERYIMAGE_PARTITION_SIZE) \\\n  \tBOARD_USES_RECOVERY_AS_BOOT=$(BOARD_USES_RECOVERY_AS_BOOT) \\\n  \tINTERNAL_KERNEL_CMDLINE="$(INTERNAL_KERNEL_CMDLINE)" \\\n  \tBOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT=$(BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT) \\\n  \tBOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT=$(BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT) \\\n  \trecovery_ramdisk="$(recovery_ramdisk)"\nendif\n# Darth9'
if hook not in s:
    assert s.count(anchor)==1
    s=s.replace(anchor,anchor+"\n"+hook+"\n\n",1)
    p.write_text(s)
# mkbootfs applies Android fs_config, which defaults /sbin files to 0644.
# Preserve only the owner/group/other executable bits of already-executable
# regular files in this recovery directory. Leave canned configs untouched.
p=root/"system/core/mkbootfs/mkbootfs.c"
s=p.read_text()
old="        s->st_mode = (typeof(s->st_mode)) st_mode;"
new="""        if (S_ISREG(s->st_mode) && strncmp(path, "sbin/", 5) == 0)
            st_mode |= s->st_mode & 0111;
        s->st_mode = (typeof(s->st_mode)) st_mode;"""
if new not in s:
    assert s.count(old)==1
    p.write_text(s.replace(old,new,1))
print("OPKONA_FOX_VENDOR_HOOK_PASS: preserve executable /sbin tools")
