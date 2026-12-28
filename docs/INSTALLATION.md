# Installation

For OnePlus 8, 8 Pro, 8T and 9R only. An unlocked bootloader is required. Unlocking a locked bootloader erases data. Back up important files to a separate device before proceeding.

Download the desired version from [GitHub Releases](https://github.com/juliazero/OrangeFox-OPKONA/releases) and verify its SHA-256 checksums. The IMG is a complete 100 MiB recovery image. The ZIP is the installer; use matching versions if you download both.

## Fastboot (IMG)

1. Reboot to the bootloader (not fastbootd). Use recent [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools).
2. Check the connection and recovery layout:

   ```sh
   fastboot devices
   fastboot getvar current-slot
   fastboot getvar has-slot:recovery
   ```

3. Confirm that recovery is slotted. Flash the downloaded IMG to both recovery partitions. Replace `RECOVERY.img` with its actual filename, or rename the downloaded file to `RECOVERY.img`.

   ```sh
   fastboot flash recovery_a RECOVERY.img
   fastboot flash recovery_b RECOVERY.img
   ```

   Both writes must succeed. Do not change the active slot or flash the image to boot, vendor_boot or super.

4. Reboot into recovery:

   ```sh
   fastboot reboot recovery
   ```

   If this command is unsupported, select Recovery mode in the bootloader menu.

The IMG contains the full recovery. Installing the matching ZIP afterwards is optional and installs additional FoxFiles.

## Existing custom recovery (ZIP)

Select the downloaded ZIP in the Install menu, or enable ADB Sideload and run:

```sh
adb sideload INSTALLER.zip
```

Replace `INSTALLER.zip` with the actual filename. The installer checks the dedicated recovery layout, installs to both recovery slots, skips identical images and verifies each write. Existing OrangeFox settings are retained. Reboot to recovery manually after successful installation.

## Rooted Android (ZIP)

Install the same ZIP in APatch, Magisk or KernelSU and reboot to recovery manually. This is a one-shot recovery installer, not a persistent runtime module. It does not install or remove root.

Android installation requires an unlocked bootloader, a compatible root environment and two distinct dedicated 100 MiB recovery partitions. After the system OTA finishes and asks you to reboot, you can install the ZIP from your root manager before rebooting; both recovery slots are updated. BootControl HAL, update_engine status and snapshot merge state are not prerequisites. Avoid installing while an OTA is actively writing recovery, since the ROM may overwrite it. No boot slot is changed and no reboot is triggered.

APatch has been tested on hardware; Magisk and KernelSU entry points are implemented but have not been physically verified.

## ROM updates and backups

When automatic recovery reinstall is enabled, supported ROM installs preserve and restore the complete installed recovery image. The installed image must match the running recovery. Stock ROMs may still restore their own recovery.

If recovery installation or automatic reinstall fails, do not reboot into an unverified recovery. Reinstall the full ZIP or restore a known-good recovery using the bootloader. If data cannot be decrypted, do not format it as a workaround.

Back up internal storage separately: a Data backup does not include all internal-storage files. Same-ROM restore with a PIN has been tested; cross-ROM and format-data restore are unverified.

See [validation and limitations](VALIDATION.md).
