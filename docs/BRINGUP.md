# OPKONA bring-up (experimental)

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
