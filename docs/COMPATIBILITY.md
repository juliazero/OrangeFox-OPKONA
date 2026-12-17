# Compatibility strategy without switching the test phone's ROM

> Historical development evidence. For the current installation guide and recorded test coverage, see [Installation](INSTALLATION.md) and [Validation](VALIDATION.md).
> The first-API selection and kernel-boot concerns described below predate subsequent fixes and successful GNU-kernel testing.

For subsequent GNU-kernel and Fastbootd tests, see [initial validation](INITIAL_VALIDATION.md). The notes below record the earlier baseline and source audit.

## Verified physical baseline (2026-12-15)

- KB2003 (kebab), crDroid 13.1 / Android 17, active slot B, F2FS and
  FBEv2 with inlinecrypt_optimized + wrappedkey_v0.
- Recovery source commit f3b8af9: upstream full-ramdisk reflash enabled,
  without custom twrpRepacker.cpp patches.
- Temporary boot test image SHA-256:
  cd1717982889b3b60330fae2480257697426a700da45446b6a268fc97b977c4a.
- After user-triggered reflash, both full 100 MiB recovery partitions had
  SHA-256 1ebafa283737860cb824d6b641438f5a49efd8e29d7ae48ae39e4bf4217a23f8.
- Data backup with active PIN: 13 archive parts, all 13 SHA-256 independently
  checked, 16838 MB reported, 214 seconds. No failed policy lookups.
- Data restore: 13 digest matches, 9396 policy restore attempts, zero policy
  errors, operation status 0, 428 seconds. No format-data test.
- First Android boot: boot_completed=1, CE available, user RUNNING_UNLOCKED.
  SetupWizard temporarily held HOME/RECENTS disable flags. A second boot
  cleared them without manual settings changes. User confirmed Revolut works.
- Some Google Play Services/Play Store attestation key-generation failures
  appeared on first boot. Not established as restore-caused; Revolut working
  is not proof every application key survived.
- This is a PASS for same-ROM in-place Data restore with the active PIN, not
  a cross-ROM, format-data, password/pattern or all-app verification.

## Backward-compatibility evidence

| Target | Historical evidence | Status in this build |
| --- | --- | --- |
| 8T OOS 11 | Wishmasterflo and TeamWin kebab A11: explicit FBEv2 wrappedkey_v0 | source compatible, not boot-tested |
| 8T OOS 12/13/14 | Historical OOS12/13 images; 9R A12/A13 donor FBEv2 | 12/13 reference evidence; 14 unverified |
| 8T custom A11-A16 | Same hardware, ROM fstab and Keymaster manifest loaded by upstream | not boot-tested |
| 8/8 Pro OOS 10-13.1 | instantnoodle A10/A11 ICE and OOS13 donor legacy ICE; 8 Pro analogous lead | legacy profile requires review; no physical test |
| 9R OOS 11-14 / custom | lemonades A12/A13 donor FBEv2 | no physical test |

A10 is a native stock launch target for 8/8 Pro, not for 8T/9R.
Do not infer support for an unavailable stock release. Do not equate old donor
images with verification of our current image or kernel.

## Source and host test findings

- Upstream Process_Fstab mounts vendor/odm and imports the installed fstab
  before Setup_Fstab_Partitions and metadata/DE decryption. Keep this mechanism
  rather than port the OP6xT custom fstab generator wholesale.
- The upstream libfscrypt parser supports legacy ICE (mode 127), explicit
  v1/v2, and wrappedkey_v0. FsCrypt.cpp also handles standalone wrappedkey
  for legacy fs_mgr flags. MetadataCrypt.cpp has separate v1 legacy and v2
  dm-default-key paths. This proves code paths exist, not HAL/kernel success.
- New host test scripts/test_upstream_fbe_parser.py compiles the actual staged
  ParseOptionsForApiLevel and mode table with small host Split/log adapters.
  It passed 22 positive and 2 negative cases, including 15 rows from extracted
  historical donor files. The test also works with baseline fixtures if local
  ignored donor files are unavailable. No key material or device accessed.
- Fixed shipping API 30 in system.prop is correct for 8T/9R but is a real
  compatibility risk on 8/8 Pro: legacy ICE with unspecified version selects
  v1 at first API 29 but v2 at 30; explicit v1 at 30 also changes filename
  padding (16 instead of 4 bytes). The existing device runatboot.sh executes
  after initial fstab/crypto processing, so changing it alone is too late.
  Investigate an early per-device property mechanism before claiming support
  for ICE. No speculative property or crypto changes applied in this audit.
- Preserve official Keymaster discovery (4.x) and the existing valid 8T
  configuration. Older firmware HAL ABI, legacy dm options and the precise
  runtime fstab are not established by matching fstab text.
- The 6/6T experience with legacy synthetic-password/key migration, unsafe
  fallback, and runtime fs detection is useful as a diagnostic guide, not
  proof the SDM845-specific patches apply to SM8250.
- Existing self-built Lineage kernel candidates have not booted. The physical
  baseline uses the known-working system kernel/DTB/DTBO tuple; standalone
  universal kernel compatibility is still a blocker.
- The upstream restore path can log and ignore individual fscrypt policy
  errors; keep the zero-error log requirement and don't claim success from
  the green GUI alone. Our actual restore had zero errors.

## Test policy

Keep the current ROM and data on the KB2003. No clean flash, format, firmware
downgrade or switching ROMs for compatibility testing. Prefer offline donor
fstab/manifest/property fixtures, source/ABI inspection, compiled host tests
and packed-image verification. Mark untested historical combinations as
unverified; do not make a blanket Android 10-17 compatibility claim.
