# Installation

These files are for OnePlus 8, 8 Pro, 8T and 9R only. The bootloader must already be unlocked. Unlocking a locked bootloader erases data. Back up important files to a separate device before proceeding.

Download updates from [GitHub Releases](https://github.com/juliazero/OrangeFox-OPKONA/releases/latest). Verify SHA-256 checksums. The IMG is the complete 100 MiB recovery image, not a boot image. Use the same version of IMG and ZIP.

## From fastboot (IMG)

1. Reboot into the bootloader, not userspace fastbootd. Use a recent Android Platform Tools release.
2. Check the connected device and its slot layout:

   ```sh
   fastboot devices
   fastboot getvar current-slot
   fastboot getvar has-slot:recovery
   ```

3. Flash the matching release IMG to both dedicated recovery partitions:

   ```sh
   fastboot flash recovery_a OrangeFox-R12.0-1.0.0-Unofficial-OPKONA.img
   fastboot flash recovery_b OrangeFox-R12.0-1.0.0-Unofficial-OPKONA.img
   ```

   Use the actual filename of the downloaded release. Both writes must succeed. Do not change the active slot.

4. Reboot to recovery:

   ```sh
   fastboot reboot recovery
   ```

   If the bootloader does not support this reboot target, select Recovery mode in its menu.

5. Optionally install the matching ZIP from OrangeFox to install the additional FoxFiles. The IMG itself already contains the full recovery.

If recovery cannot start or decrypt your data, stop and restore your known-good recovery. Do not format data to work around a decryption failure.

## From an existing recovery

Select the ZIP in the Install menu, or enable ADB Sideload and run:

```sh
adb sideload <installer>.zip
```

The installer validates the dedicated recovery layout, installs the complete image on both recovery slots, skips identical images and verifies each write. It does not flash boot, vendor_boot or logical system partitions. Reboot to recovery manually. Existing OrangeFox settings are retained.

## From Android

Install the same ZIP in the root manager (APatch, Magisk or KernelSU). It is a one-shot recovery installer rather than a runtime module. Reboot to recovery manually after a successful install.

Android installation requires a compatible root environment, a verified unlocked bootloader, a two-slot BootControl HAL and idle OTA/snapshot state. If these cannot be verified, install from recovery instead. Do not install during an OTA or snapshot merge.

APatch is physically verified; the Magisk and KernelSU entry points are implemented but not physically tested. The installer does not install or remove root.

## ROM updates and backups

When automatic recovery reinstall is enabled, supported ROM installs preserve the complete installed recovery image and restore it after a successful ROM installation. The installed image must match the running recovery. Do not reboot after a reinstall error; reinstall the full ZIP or restore a known-good recovery using the bootloader.

A real ROM sideload/OTA was not performed on the test device. Stock ROMs may still restore their original recovery. Keep a working recovery image available.

A same-ROM Data restore with active PIN was tested on an earlier build. Back up internal storage separately; Data backup does not include all internal-storage files. Cross-ROM restore, format-data restore and older firmware decryption have not been verified.

See [validation](VALIDATION.md).
