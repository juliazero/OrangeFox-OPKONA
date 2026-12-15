# Installer and legacy compatibility audit — 2026-12-15

## Installer

The original upstream ZIP generator and signing flow are retained.
The dedicated partition installer now validates both recovery devices
and their 100 MiB sizes before writing, rejects missing/aliased targets,
writes the inactive partition first, verifies each SHA-256 readback,
and skips matching images. No boot/vendor_boot fallback.

Android BOOTMODE path checks root, bootloader unlock, two-slot BootControl
and current slot, update_engine idle status and snapshot merge NONE.
It does not mount persist/system/vendor, modify boot/root, or reboot.
Unknown OTA status (including older HALs with no merge status), pending
OTA, or merge requires installation from recovery instead. This is a
deliberate limitation, not universal root-manager support.

The ZIP has #MAGISK updater-script, update-binary, module.prop and
one-shot customize.sh for APatch/KernelSU-style module installers.
No persistent runtime payload is necessary. KernelSU cleanup retains
only disabled removal-marked metadata if its backend needs it.
Root-manager apps have NOT been exercised on a live Android installation.

Host tests exercised the actual shell installer with real image files
and mocked blockdev/getprop/bootctl/update_engine. PASS: two-slot write,
inactive-first order, repeated install skip, unlock failure, locked
bootloader, busy or pending OTA, snapshot merge, invalid slot, Android
idle path, missing and undersized second partition. On KB2003, the actual
function extracted from the newly signed ZIP was run with real recovery
devices and its own recovery.img. A preflight required matching hashes
so no writes or settings changes were possible. Both slots reported
already matches. This is a hardware smoke test of the core, not a
complete GUI ZIP flash or manager-app test.

IMG SHA256:
82d399deaa4d854a13366b51e762ddbb294e18b8cddb4854d505938feaefd24a
ZIP SHA256:
7058436d6389bdd1c5d5ff4a72fd50ae2ead6336a0dc5827fac0f771c6a921f2
Both partitions match the IMG; active B. ZIP has 15 entries, valid CRC,
image hash match, expected device aliases and Android entry points.
Repackage via scripts/package_kona_zip.sh <dedicated checkout>.

## Kernel and F2FS warnings

- fsck.f2fs main.c emits "Fix the reported corruption" in option parsing
  for -a, before filesystem examination. This message does not establish
  any corruption. Do not run repair experiments on the user's data.
- The observed kernel WARN is invalid GPIO -2 from gpio_to_desc. The
  pinned dsi_panel_gpio_request guards the optional panel_te_esd_gpio
  request but calls gpio_direction_input unconditionally afterwards.
  This is a concrete suspect for the nonfatal warning, not proven exact
  by symbol-offset resolution. The panel and touch work. Do not replace
  the verified kernel just to silence a WARN without a controlled test.

## Legacy crypto

Pinned kernel fs/crypto/policy.c accepts PRIVATE + AES-256-CTS;
keysetup_v1.c has an explicit legacy PRIVATE inline crypto branch;
inline_crypt.c selects DUN size according to storage type and preserves
the ext4 compatibility path. dm-default-key.c handles legacy syntax,
set_dun and wrappedkey_v0. Resolved config has FS_ENCRYPTION,
FS_ENCRYPTION_INLINE_CRYPT, BLK_INLINE_ENCRYPTION, SCSI_UFS_CRYPTO_QTI
and DM_DEFAULT_KEY enabled.

CONFIG_ENABLE_LEGACY_PFK is disabled (official Kona defconfig default).
This switches PRIVATE-mode content key derivation from nonce-derived
per-file keys to the master-key path. Do not enable it indiscriminately:
it changes how legacy ciphertext is interpreted. Need comparison with
OnePlusOSS historical stock defconfigs/actual donor kernels before
claiming legacy ICE coverage. FBEv1 parser tests and first-API fix alone
cannot settle this. No physical 8/8 Pro/9R test, no ROM swap, no format.
