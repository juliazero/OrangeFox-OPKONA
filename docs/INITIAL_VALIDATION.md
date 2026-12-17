# Historical validation record (2026-12-15)

Archived initial release evidence. This document describes the original test campaign, not the status of later releases.

## 1.0.0 release candidate

Local release assets prepared and signed. The release IMG is identical to
the hardware-tested image. The final versioned ZIP passed APatch module
installation on the KB2003; both matching recovery partitions were
verified and skipped, no temporary module remained, Android retained
slot B, root, and locked/green properties. The previous installer build
passed full ADB sideload. Magisk/KernelSU support is implemented but
not physically verified and is not a release blocker. See VALIDATION.md
for the current validation matrix. Historical tasks below remain as
development evidence; unverified firmware/OTA cases are limitations,
not certified successes.

Final SHA256:
IMG 82d399deaa4d854a13366b51e762ddbb294e18b8cddb4854d505938feaefd24a
ZIP 71996083c41fc791d05ace2b59965c68c834a1d34dcd82ae14354557451008fd


Scope: OnePlus 8 / 8 Pro / 8T / 9R; keep the KB2003 on its current
crDroid 13.1 (Android 17). No ROM swaps or format-data testing on this phone.

## Verified on KB2003

- [x] Source-built Linux 4.19.325 GNU target boots via fastboot boot and
  from recovery_b. Source 078365e5318de0a30a41f9707070b610bcd20f13,
  clang-r596125 22.0.2, matching compiled DTB/DTBO bundle.
- [x] Dedicated partition boot with manual PIN; metadata, DE, CE and media accessible.
- [x] Touch, both side gestures, full display blank/wake (user confirmation
  on the GNU kernel test image).
- [x] Same-ROM Data backup and restore, active PIN, 13 validated SHA256
  archives, 9396 fscrypt policy restore attempts with no failures.
  This was on the earlier verified kernel/ramdisk, not a second restore
  on the GNU kernel. Revolut confirmed working after second Android boot.
- [x] Upstream running-ramdisk reflash on the earlier working image.
- [x] Fastbootd with Health 2.1 init startup and 18D1:D00D,
  confirmed getvar is-userspace=yes and current-slot=b.
- [x] Return to regular recovery and ADB enumeration.
- [x] Sideload and MTP: user confirms working (exact image/version unspecified).
- [x] Original OrangeFox: user confirms Super backup/restore and ZIP installation worked. Preserve upstream behavior; do not repeat destructive Super restore on KB2003.
- [x] Packed APatch/Magisk, maintainer avatar, ROM label and minui hash.

Earlier fastbootd test recovery_b SHA256:
b901cfd2ff8c02aa86343719cf79b66b6864f6dc781738e7dff1d8f9eda3f52b
Earlier recovery_a and local opkona-recovery-b-pre-gnu.img retain:
1ebafa283737860cb824d6b641438f5a49efd8e29d7ae48ae39e4bf4217a23f8
Subsequent exact-image reinstall probe: the running build was captured from
recovery_b (matching packed fox_id and kernel banner), recovery_a was
updated, and both slots were independently read back as
b901cfd2ff8c02aa86343719cf79b66b6864f6dc781738e7dff1d8f9eda3f52b.
The booted slot remained B. The old rollback image is retained on the PC.
No system partitions were flashed.

## Verified offline

- [x] Actual upstream fscrypt parser: 24 tests including 15 donor rows.
- [x] Per-project first API selection: 16 fixtures, defaults preserved for 8T/9R.
- [x] Compiled libfdt overlay application: 12 base/overlay combinations.
  This checks relocation/fixup validity, not live bootloader selection or
  the physical hardware of untested models.
- [x] Source-built kernel config and device tree manifest; legacy ICE mode
  and dm-default-key legacy parser remain in the pinned kernel source.
- [x] Stock ICE key-selection audit: nine pinned OnePlusOSS branches and six historical recovery embedded configs, current GNU config/source. Retain CONFIG_ENABLE_LEGACY_PFK=n; physical legacy ICE remains untested.
- [x] Resolve GPIO WARN to dsi_panel.c:451 via exact vmlinux symbols; F2FS message is -a option parsing, not evidence of corruption.
- [x] Core HAL audit: eight blobs match five historical OPKONA R12 images; R11.1 differs. Optional CryptoEng invalid firmware placeholders and missing init path remain an unverified legacy concern; keep inactive.
- [x] Panel layout: compiled host tests passed eight FHD/QHD touch and gesture cases covering four device trees. Physical cutout/layout checks pending.
- [x] Remove temporary gesture coordinate traces while retaining correction.
- [x] Portable sideload 256 KiB buffer patch validated by pristine replay.
  User confirms sideload works; performance of the new buffer tuning is not measured.

## Remaining, in priority order

1. Cleaned GNU image built at 12:24:59, packed checks and AVB passed.
   SHA256: 7d029037521b5caa7e9ffd7c56b779fa46098fa20a968b25620b4749f4b3b099.
   Final smoke test of this specific build. Test current ROM label, avatar,
   text overflow, brightness default and About.
2. Inspect fastbootd logical partitions with read-only getvar commands.
   Compare upstream Super backup/restore and snapshot handling with the working
   original. No live super restore or logical partition write on KB2003.
3. Original upstream after-image packager produced and signed the experimental ZIP.
   ZIP CRC and embedded 100 MiB image SHA256 checked; all four model aliases,
   A/B and no-autoreboot flags present. ZIP SHA256:
   b9fb9190c9c49d2053736394852e6d689b414c5b40b1c12b2e47319e62d4b611 (APatch-tested ZIP; installer-only changes since sideload).
   Dedicated installer passed real-image host fixtures and read-only hardware
   smoke test on KB2003. Full ZIP install via ADB sideload passed on KB2003; both matching recovery partitions were skipped and FoxFiles installed. APatch backend module install passed on the current Android ROM; Magisk/KernelSU manager tests pending.
   See INSTALLER_AND_LEGACY_AUDIT.md.
   Audit target-device checks, actual partition size, installer recovery
   image hash, both-slot behavior and compatibility with root-manager
   installation. Confirm Magisk/APatch/KSU paths separately; do not install
   or remove root from the user's running ROM as an incidental test.
4. Exact-image reinstall: host fixtures with real images cover stale inactive
   recovery, both partitions overwritten, failure to unlock the first slot,
   corrupt cached image, image only on the other slot, mismatched build,
   invalid slot and wrong size. Actual 8T capture/restore probe passed.
   The common TWinstall_zip transaction now preserves the complete image
   before flashing a detected ROM, reinstalls it after success, and returns
   an error if reinstall fails. This covers GUI, sideload and ORS call paths.
   Compiled image 12:42:06 booted from recovery_b. The embedded manual
   helper (same function used by GUI) ran successfully on KB2003; both
   partitions read back as 82d399deaa4d854a13366b51e762ddbb294e18b8cddb4854d505938feaefd24a,
   booted slot B unchanged. The GUI button itself was not clicked.
   A real ROM sideload/OTA has
   NOT been performed on KB2003; no ROM changes in this test scope.
5. Audit GPIO warning during panel initialization and F2FS checker output
   (its generic "Fix the reported corruption" line alone does not establish
   that corruption was detected). Preserve evidence and avoid repair
   experiments on user data. Verify subsequent Android boot.
6. Continue historical OOS/ColorOS/custom ROM fstab/HAL/firmware and
   synthetic-password compatibility from donor images and pinned sources.
   8/8 Pro/9R physical boot, old OS versions, password/pattern, format-data
   restore and hardware-specific legacy ICE are not confirmed.
   The compiled bundle lists 19805, 20809, 19811, 19821,
   19855 and 20828 only; other project IDs in device scripts are not proof
   of DT coverage and require separate evidence.
7. Clean final release metadata, reproducibility checks, install instructions,
   changelog, explicit verified-device matrix. No public push/release yet.

Do not claim universal Android 10-17 hardware compatibility from host tests.
