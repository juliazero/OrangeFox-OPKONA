# OPKONA bring-up (experimental)

> Historical development evidence. For the current installation guide and recorded test coverage, see [Installation](INSTALLATION.md) and [Validation](VALIDATION.md).

Upstream: Wishmasterflo/device_oneplus_opkona, android-13-14, db9d828 (V34).
Local branch: juliazero/opkona-bringup. No publication or hardware validation.

| Device | Codename | Official OxygenOS major versions (non-carrier) |
| --- | --- | --- |
| OnePlus 8 | instantnoodle | 10, 11, 12, 13 |
| OnePlus 8 Pro | instantnoodlep | 10, 11, 12, 13 |
| OnePlus 8T | kebab | 11, 12, 13, 14 |
| OnePlus 9R | lemonades | 11, 12, 13, 14 |

Sources: https://community.oneplus.com/thread/1536929304774967301
https://community.oneplus.com/thread/2240266082034122756
https://github.com/Wishmasterflo/device_oneplus_opkona/releases

## Renderer

Ported source transformations from the local OP6xT project (NEON scanlines,
frame pacing, scoped CPU affinity, kinetic scrolling and synchronized DRM).
Affinity now requires policy4 CPUs 4-6 and policy7 CPU 7. Removed the OP6xT
stock Pie kernel special case. Not integrated into the image build yet.

Run against an independent OrangeFox 12.1 checkout:
    python3 scripts/test_renderer.py /path/to/fox_12.1
    python3 scripts/prepare_cpu_rendering.py /path/to/fox_12.1

The replay uses pristine Git objects, not the live modified source. Tested
on recovery HEAD 8cd9df2b4cbbbf99acc3182faaa8d0f10cee9779. Two applications
produce identical bytes for eleven files; a deliberately broken anchor rolls back. Color channel tests passed for six compile-time formats, and glyph clipping passed its host test.
Compilation, panel mode, stride, blank/resume and real FPS remain untested.

## Crypto and data backup

V34 fixes /data to f2fs and FBEv2 + inlinecrypt_optimized + wrappedkey_v0
in both recovery.fstab and twrp.flags. system.prop enables wrapped metadata.
Stock OOS13/14 decryption is explicitly unsupported by V34. Earlier OOS11
and OOS12 trees and actual extracted stock fstab, vendor HALs and kernel
configs must be compared; do not guess policy from Android SDK or attempt
formatting on an unrecognized profile. FBE v1/v2 and wrapped/unwrapped
profiles are distinct. scripts/audit_fstab.py inventories explicit values
in extracted fstabs; unspecified FBE version is intentionally not guessed.

The legacy V13 changelog excluded /data/fonts; the local pristine recovery
source already has that exclusion in partition.cpp. Do not blanket-exclude
other user folders or silently skip failed files. Test DE and CE per user,
archive contents, fscrypt policy and metadata, restore on clean data, and
boot with the restored apps. Preserve /data/media separately as usual.

The upstream make-fake-partitions service touched /data/reserve/reserve.img every second. The local fix guards the userdata mount, creates the image only once without clobbering and preserves existing block aliases. Synthetic tests verify mount gating, mtime/content preservation and symlink safety. OTA and full data backup still need physical testing; this is not a confirmed root cause.

## Packaging and further work

Kona uses a separate slotted recovery partition and boot image header v2,
unlike OP6xT recovery-as-boot (v1). Do not reuse the OP6xT boot installer,
retrofit super layout, crypto blobs or SDM845 kernels. Keep device tree
and verified kernel/DTB/DTBO profiles separate from portable UI code.
Upstream uses a fixed 2400-pixel screen height and 104-pixel offset, so
verify OP8 Pro geometry and color formats separately.

Use a separate source build directory or explicitly coordinated shared
source; do not modify the existing OP6xT source checkout. Existing WSL
checkout was used read-only for replay. Local E:\ROMs had a kebab A17
custom ROM, but no confirmed full stock OPKONA OTA set in that directory.
No device flash, push or release performed.

## Updated crypto baseline and historical references

User reports working decryption on Android 16 and 17 custom ROMs; preserve
V34 custom-ROM behavior as the regression baseline. Earlier custom ROMs
remain unverified. Stock OOS11 is the pre-ColorOS family; OOS12 introduced
the integrated ColorOS codebase. OOS13/14 should be independently compared,
not assumed identical. Firmware base and installed ROM identity are separate.

Historical reference points:
- OOS11: https://github.com/Wishmasterflo/android_device_oneplus_kebab/releases
  (R11.1 V15, 8T/9R; coverage of 8/8 Pro needs separate confirmation).
- OOS12: OPKONA tag R12.1_V15.
- Stock OOS13: tag R12.1_V20, c6bf37f08fa88b85ae582ae3c622a91f4dce879c.
  Later release notes also recommend V20 for stock OOS14, without proving
  every device/firmware combination. V20 explicitly supports FBEv2 only.
- Modern custom ROMs: V34 db9d828.

Local git comparison R12.1_V20..db9d828 changes only six files. No changes
in recovery.fstab, twrp.flags, system.prop, prebuilt DTB/DTBO or vendor/system
crypto binaries. Device.mk adds emulated_storage.mk; vendorsetup.sh adds
OF_DEFAULT_KEYMASTER_VERSION=4.1 and removes several old AVB/encryption
patching flags. Compare actual built images and matching OrangeFox/vold/
keystore sources and kernel revisions; equal device-tree paths do not prove
identical compiled code. V26 release notes indicate a custom-kernel
requirement for stock OOS13, another reason to isolate kernel effects.
V15..V20 changes kernel selection from prebuilt Image to source SM8250,
DTB/DTBO and cmdline but not the recorded userdata FBE configuration.

Do not change the default modern custom path until reference comparisons
and synthetic tests support a separate stock profile. Preserve credential
validation, avoid key upgrades or mutations during probing, and never
format userdata to guess compatibility. No physical tests in this session.

## Target custom ROM compatibility

Target Android 10 through 17 inclusive, subject to device-specific ROM availability. Android 16/17 decryption is user-reported working; Android 10–15 requires validation. Stock OxygenOS coverage follows the device matrix above. Preserve the modern custom-ROM baseline.

## Reference-image audit and experimental build

Six public recovery images were downloaded into the ignored reference-images/
folder. scripts/audit_reference_images.py parses boot v2 headers, compressed
newc ramdisks, kernel configs and crypto-component hashes without extracting
untrusted archive paths. V34 image hash matches the GitHub release digest;
older images have local SHA-256 receipts only. All six use LZMA ramdisks.
V20 and V34 have identical DTB and DTBO hashes, but different kernels
(49,717,264 and 42,854,416 bytes) despite both reporting 4.19.157-Meteoric.
Selected crypto vendor binaries are byte-identical across those two releases;
recovery, fscryptpolicyget, libfscrypt/libfscrypttwrp and libkeystoreinfo differ.
Do not treat identical version strings as identical firmware or infer a
specific decryption regression without test evidence.

Official TeamWin instantnoodle android-11 tree cecefd3689468b045cd21133319aaf9ffb0a48cf
uses legacy fileencryption=ice,wrappedkey. The android-13 tree
87a340e4ae0c57c9c502369ecaaa66f28435ebcd contains that legacy entry in
recovery.fstab and a distinct v2 policy in twrp.flags. The old kebab
android-11 tree 8bab49d030b233931dfbf13f95e4e375c349305b already uses v2.
These are recovery references, not verified stock vendor fstabs. ICE is
now detected by the audit tool; explicit FBE version and metadata flags
are tracked separately, without guessing or changing any on-disk policy.

For the private experimental build, preserve the verified V34 kernel and
matching DTB/DTBO as a control. Its ramdisk contains no kernel modules.
No kernel blobs are committed. Review corresponding kernel source and
redistribution requirements before release. The upstream source-build
path remains available in BoardConfig.mk.

Use a separate checkout created from the existing local source cache:

```sh
python3 scripts/prepare_cached_source.py ~/fox_12.1 ~/fox-opkona
bash build-local.sh ~/fox-opkona reference-images/OrangeFox-R12.0-OPKONA-V34.img --prepare-only
bash build-local.sh ~/fox-opkona reference-images/OrangeFox-R12.0-OPKONA-V34.img
```

The cached checkout script verifies all 250 pinned source revisions and
shares Git objects, never working files; keep the original cache available.
It does not download another full repository history. The build script
refuses OP6xT trees and unmarked source directories, runs offline regression
tests, stages the renderer and builds recoveryimage, not bootimage. A final
image check verifies the hardware tuple and ramdisk contents. No release
or flash is automatic. No runtime crypto profile selection has been added
in this phase, and the stock OOS10-14 matrix remains unverified on hardware.

## Additional recovery donors (2026-12-14)

Eight pinned device trees were downloaded as configuration-only reference
material under reference-images/donors/ (ignored by Git). See the machine
readable docs/donor-audit.json and scripts/audit_donor_trees.py.

- mauronofrio/TeamWin instantnoodle A10/A11: legacy ICE. TeamWin A11
  explicitly sets TW_USE_FSCRYPT_POLICY=1. TeamWin A13 contains both an
  ICE recovery.fstab and a v2 twrp.flags; it is not evidence that both
  can decrypt on the same build.
- TeamWin kebab A11 and Wishmasterflo kebab A11: FBEv2 with wrapped keys.
- ApexLegend007 lemonades A12/A13: same v2 policy; useful references for
  8T/9R on OOS12 and 13.
- TropsPk/ofox_oneplus_sm8250 at 2feb6d2: stock IN2015 13.1.0.593,
  legacy ICE, explicit v1 build flag, shipping API 29, Keymaster 4.0,
  stock SPL 2024-06-05. Author expressly says decryption is untested.
  The reported stock list contains 58 SHA-256 entries; basename/hash
  comparison against the V34 ramdisk found 10 matches, 41 differing
  entries and 7 absent. This is donor-reported evidence, not an
  independently extracted stock image or ABI compatibility proof.
  Do not import its entire blob set or use its static policy on all devices.
- Historical Saurabh Parab FBEv1 builds for instantnoodlep were indexed,
  but no verified source/release image was acquired in this phase.
- AERA instantnoodlep exists and is explicitly out of scope.

Source references:
https://github.com/TeamWin/android_device_oneplus_instantnoodle
https://github.com/TeamWin/android_device_oneplus_kebab
https://github.com/ApexLegend007/twrp_device_oneplus_lemonades
https://github.com/TropsPk/ofox_oneplus_sm8250
https://findmyrom.com/devices/oneplus-oneplus8pro?tab=recoveries

The initial reference build deliberately retains V34 kernel/DTB/DTBO.
The Soong libzstd visibility issue is resolved and the actual Ninja build
has started. Additional portable patches are staged separately pending
completion of the control build; do not modify sources during that build.

- scripts/prepare_sideload_buffers.py: reuse the OP6xT 16-to-256 KiB
  file-fetcher and XZ/BZip extent-writer buffer tuning. Atomic anchor
  validation, no device-specific USB or CPU changes.
- scripts/prepare_backup_diagnostics.py: upstream tarList used strcpy and
  unchecked lstat. Reject invalid/overlong paths and fail explicitly on
  lstat errors; report archive failures with errno. Do not ignore or
  silently exclude missing user data. This is not a proven fix for the
  reported backup issue.
- scripts/test_portable_changes.py: pristine-source replay, idempotency,
  atomic buffer validation and compiled host C++ tests all pass.

No change to the default crypto runtime in this phase. No hardware
measurements, complete backup/restore or stock decryption validated yet.

## Other recovery families and cross-device references

Checked official PitchBlack device catalog and SourceForge, SHRP/SHRP
Reborn, ASRP, RedWolf, Pterodon, Russian and Chinese recovery references.
No verified device-specific PBRP/SHRP/RedWolf/Pterodon build for these four
Kona phones was located; absence from the public index is not proof that
unofficial builds never existed. AERA remains explicitly out of scope.

Downloaded 31 selected source files (read-only reference, ignored by Git)
from four pinned recovery cores under reference-images/recovery-cores:
- https://github.com/PitchBlackRecoveryProject/android_bootable_recovery/tree/c3ee88af57d32a842b2a8ff861a72a7bf24da846
- https://github.com/SHRP/bootable_recovery/tree/5012e0ad2a0055315d90581e4409aca59e60770f
- https://github.com/SHRP-Reborn/android_bootable_recovery/tree/f462b5e2c5d0be91107557181e1f4d4394e497e5
- https://github.com/ASRP-Team/android_bootable_recovery/tree/27848acc86831d1523061e3483d9ba5ce47bb466

All four retain the unchecked tarList lstat and strcpy path handling.
The fscrypt archive append block (from TH_ISDIR + TAR_STORE_FSCRYPT_POL
through the subsequent POSIX capabilities section marker) is textually
identical in PBRP, SHRP Reborn and the local OrangeFox recovery HEAD after
newline normalization. Old SHRP and ASRP use a compile-time v1/v2 layout
instead. The PBRP and OrangeFox restore path logs fscrypt policy-set
failure and continues; this deserves a focused restore correctness audit.
ASRP contains a temporary exclusion of /data/data for error 255, which
must NOT be copied: it would make app-data backups incomplete. No new
fix for OPKONA backup has been demonstrated by these forks.
PBRP/SHRP Reborn/ASRP use atomic DRM commits, older SHRP uses page flips;
no superior device-specific renderer was demonstrated. Keep the existing
OP6xT-derived renderer work.

Additional references worth investigating:
- https://hikami.moe/notebook/3413.html (LR.Team/wzsx150 Chinese TWRP
  for OnePlus 8 generation, 2020; image/source not obtained).
- https://www.daxiaamu.com/7093/ reports working decryption and MTP on
  OnePlus 8T ColorOS 12.1 C.29 in 2022 using TWRP 3.6.2-12, and links
  to ApexLegend007 already included in our donor audit. This is an
  independent user report, not a local test.
- https://github.com/jacid233/OPPO_Ace2_Guide documents Find X2 TWRP
  builds by pomelohan for ColorOS 12.1/13, and reports a related ICE data
  encryption scheme across Find X2, Ace2, OnePlus 8 and Realme X50 Pro.
  Treat this as a lead to compare vendor ABI, fscrypt and kernel driver
  code. Never use foreign device images or substitute incompatible blobs.
- https://github.com/ElDavoo/twrp_device_xiaomi_apollo (YARP, SM8250,
  TWRP-Test 16 base; author reports PIN decryption on LineageOS 24/A17).
  Relevant to future generic fscrypt and kernel compatibility work.
- https://github.com/adontoo/twrp_device_oplus_sm86xx (modern OPLUS
  recovery tree using TWRP-Test 16; a generic OPLUS reference, not Kona).
- https://github.com/RedWolfRecovery/rw_recovery and
  https://github.com/PterodonRecovery/pterodon are historical core repos.

No new runtime changes imported from these forks in this phase.


### Status bar and screen wake
LineageOS device overlays (lineage-23.2, OPlusFrameworksResTarget config/dimens and OPlusSystemUIResTarget dimens) give kebab, instantnoodle and lemonades a 164x123 px left exclusion and camera center y=68.5 at 1080px. instantnoodlep has 236x147 px at 1440px, center y=79.5. At the shared 1080px theme width its exclusion is 177px, center y=59.625. Shared left inset 180 and status height 136 center the status elements around y=68, without a global display offset. Existing saved clock position is respected.
On the tested 8T the kernel logged DRM powerdown and tp_suspend but no unblank notification or tp_resume after dsi_panel_enable; touch reported only gestures after wake. Use the existing OrangeFox FOX_NO_BLANK_DT2W with TW_NO_SCREEN_BLANK (brightness-only sleep) while keeping idle timeout enabled. Full hardware panel suspend remains a kernel follow-up.
Missing /sbin/foxstart.sh (exit 127) exposed the absent OrangeFox vendor before-image hook in the cached AOSP tree. Restore just that hook from the matching 12.1 donor and validate its startup script in the generated image.


### Source-built kernel candidate
Prefer LineageOS/android_kernel_oneplus_sm8250 lineage-24.0 at 9a15643e7397578ccbc356a20e9cc25c02e114f6 (4.19.325). The matching common device tree specifies vendor/kona-perf_defconfig vendor/oplus.config and separated DTBO. The base defconfig declares inline block encryption, Qualcomm UFS crypto, dm-default-key, ext4, F2FS and FS_ENCRYPTION_INLINE_CRYPT. Resolve the merged Kconfig before compiling; do not assume all recovery functions are enabled. Keep the matching DTB/DTBO and check all four devices, old OOS firmware and both FBE variants. Preserve Meteoric control images only as rollback and comparison. OnePlusOSS has separate Android 10, 11 (including 9R), 12.1, 13/13.1 (OP8/9R), 14 (8T/9R) branches for historical comparison.
The first restored vendor-hook build completed but failed our executable-mode assertion. AOSP mkbootfs overwrites source modes via fs_config, falling back to 0644 for /sbin. Preserve executable bits only for already-executable regular /sbin files; verify the packed image again.


### Full DRM wake follow-up
On the actual KB2003, with the old full-blank image, DRM connector enabled and brightness restored to 420, writing 1 to /sys/kernel/oplus_display/notify_panel_blank produced MSM_DRM_EARLY_EVENT_BLANK (blank=0), tp_resume start, and MSM_DRM_EVENT_BLANK (blank=0). The Lineage kernel implements the same notifier in techpack/display/oplus/oplus_display_private_api.c and guards duplicate tp_resume. Restore hardware blanking and send the existing notification after successful connector enable in blanktimer::resetTimerAndUnblank. Physical touch after multiple suspend/resume cycles still requires user/device testing.


### Lineage24 source build
scripts/build-lineage-kernel.sh merges the two official defconfigs, explicitly enables both ramdisk codecs and embedded config, and uses the existing Android clang-r547379 (20.0.0). Clang 12 failed on -Wno-unaligned-access; do not suppress that warning. The resolved config contains only USB_GSPCA=m (not needed by recovery), while the required storage, crypto, USB, touch and display support are built in. scripts/package_lineage_kernel.py validates the embedded config, three base DTBs, and four overlays against the six expected project IDs, then stages an inseparable manifest-hashed bundle. The DTB/DTBO parser was tested on the actual compiled device trees (DTBO table 907078 bytes). OPKONA_KERNEL_PROFILE=lineage24 selects this tuple and separate final image, without replacing the Meteoric control or flashing standalone dtbo. The first boot of any new tuple must be temporary fastboot boot, not a persistent flash.
