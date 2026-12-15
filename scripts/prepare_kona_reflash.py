"""Use current ramdisk on dedicated A/B recovery and restore the logical slot on failure."""
from pathlib import Path
import sys
def stage(root):
    p=Path(root)/"bootable/recovery/twrpRepacker.cpp"
    s=p.read_text()
    def replace(a,b):
        nonlocal s
        if b in s:return
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b,1)
    replace('bool twrpRepacker::Flash_Current_Twrp() {\n#ifndef OF_RECOVERY_AB_FULL_REFLASH_RAMDISK',
'''bool twrpRepacker::Flash_Current_Twrp() {
#if defined(OF_AB_DEVICE_WITH_RECOVERY_PARTITION) && defined(OF_RECOVERY_AB_FULL_REFLASH_RAMDISK)
    // Kona has two dedicated recovery partitions. A temporary fastboot boot
    // must not copy an older on-disk recovery over the other slot.
    auto* recovery = PartitionManager.Find_Partition_By_Path("/recovery");
    const auto slot = PartitionManager.Get_Active_Slot_Display();
    if (!recovery || !recovery->Is_SlotSelect() || (slot != "A" && slot != "B")) {
        LOGERR("Dedicated recovery partition or slot unavailable\\n");
        return false;
    }
    gui_print("Repacking running recovery ramdisk into dedicated recovery partition(s)\\n");
#endif
#ifndef OF_RECOVERY_AB_FULL_REFLASH_RAMDISK''')
    # The slot override is just a partition-manager view, not bootctl.
    # Restore the starting view on a failed second-slot write as well.
    replace('''#if defined(OF_AB_DEVICE_WITH_RECOVERY_PARTITION) || defined(FOX_VENDOR_BOOT_RECOVERY) || defined(BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT)
\t\t// skip repacking second recovery partition, just flash prepared image since we assume recovery contains only ramdisk
\t\tDataManager::SetValue("tw_flash_partition", dest_partition + ";");
\t\tif (!PartitionManager.Flash_Image(path, file)) {
\t\t\tLOGINFO("Error flashing new image\\n");
\t\t\treturn false;
\t\t}''','''#if defined(OF_AB_DEVICE_WITH_RECOVERY_PARTITION) || defined(FOX_VENDOR_BOOT_RECOVERY) || defined(BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT)
\t\t// Dedicated A/B recovery uses the same prepared image on both slots.
\t\tDataManager::SetValue("tw_flash_partition", dest_partition + ";");
\t\tif (!PartitionManager.Flash_Image(path, file)) {
\t\t\tPartitionManager.Override_Active_Slot(Current_Slot);
\t\t\tLOGERR("Second-slot recovery write failed; restored original slot view\\n");
\t\t\treturn false;
\t\t}''')
    # Upstream unconditionally flips the logical slot at exit, even if a
    # non-slot partition was flashed. Only restore after the actual override.
    replace('''\tstring Current_Slot = PartitionManager.Get_Active_Slot_Display();
\tif (Current_Slot == "A")
\t\tPartitionManager.Override_Active_Slot("B");
\telse
\t\tPartitionManager.Override_Active_Slot("A");
\treturn true;
}

bool twrpRepacker::Flash_Current_Twrp()''','''\tif (part->Is_SlotSelect() && (Repack_Options.Type == REPLACE_RAMDISK || Repack_Options.Type == REPLACE_RAMDISK_UNPACKED)) {
\t\tstring Current_Slot = PartitionManager.Get_Active_Slot_Display();
\t\tPartitionManager.Override_Active_Slot(Current_Slot == "A" ? "B" : "A");
\t}
\treturn true;
}

bool twrpRepacker::Flash_Current_Twrp()''')
    p.write_text(s)
    print("OPKONA_REFLASH_STAGE_PASS")
if __name__=="__main__":stage(sys.argv[1])
