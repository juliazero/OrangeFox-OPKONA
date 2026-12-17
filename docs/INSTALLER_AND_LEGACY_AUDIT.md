# Installer and legacy compatibility audit — 2026-12-15

> Historical development evidence. For the current installation guide and recorded test coverage, see [Installation](INSTALLATION.md) and [Validation](VALIDATION.md).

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
8d572df7de46da6ed481de133f8d3327b17b68bea3631301d1c1668f71c988f7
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
  Confirmed by llvm-addr2line using the exact built vmlinux: dsi_panel_drv_init+0x528 (also +0x524) resolves through gpio_direction_input to dsi_panel.c:451 and dsi_panel_drv_init:4827. The live WARN reports invalid GPIO -2. The panel and touch work. Keep the verified kernel rather than rebuild only to silence this warning.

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
it changes how legacy ciphertext is interpreted. Comparison completed: scripts/audit_stock_ice.py passed nine pinned
OnePlusOSS branches from Android 10 through 14, six embedded historical
OrangeFox kernel configurations, and the current GNU kernel config/source.
See stock-ice-audit.json for immutable revisions and SHA256 of input files.

Q10 selects the original master key in the inline encryption path and
passes the two halves to the older PFK ICE driver. R11/S12 likewise
select the raw master key for PRIVATE mode and perform the byte-order
conversion. T13/T13.1/U14 retain that default, with an optional
CONFIG_ENABLE_LEGACY_PFK that defaults to n and is not enabled in the
public Kona performance defconfigs. All six available historical
recovery images have this option disabled or absent. Our GNU kernel
uses the same key-selection branch.

Decision: keep CONFIG_ENABLE_LEGACY_PFK=n; do not rebuild or switch
cryptographic behavior solely because an old ROM uses ICE. This establishes
source-level compatibility of key selection, not equivalence of every
DUN, firmware or HAL path, or physical decryption on older ROMs.
No physical 8/8 Pro/9R test, no ROM swap, no format.

## Full recovery ZIP sideload test

The first full sideload exposed an upstream ui_print nounset interaction
after shifting the last argument. Fixed the argument guard and changed
the host fixtures to use the real upstream ui_print implementation.
The signed ZIP was rebuilt; second actual ADB sideload completed.
Both slots already matched the full 100 MiB image SHA256, so no recovery
partition was rewritten. Magisk.zip, uninstall.zip and fox.bashrc installed
to internal storage. Slot B and decryption state were preserved.

Dedicated recovery ZIP installation now skips stock-ROM patching and
settings reset. Ownership changes are scoped to installed extras, not
existing backups. Behavior on stock ROMs which may restore their own
recovery remains unverified. No real ROM OTA or root-manager app install.

## APatch Android installation

Android boot completed, CE available, APatch root operational. The ROM has
no bootctl and reports locked/green while the bootloader command line
reports orange. Installer now checks kernel boot parameters and queries
stable AIDL IBootControl v1 getter transactions when bootctl is absent.
No property modification or boot-control setter is performed.
Actual apd module install passed, both matching recovery images skipped,
no temporary module remained, active slot B and locked/green Android
properties preserved. Magisk and KernelSU app tests remain unverified.
ZIP SHA256 b9fb9190c9c49d2053736394852e6d689b414c5b40b1c12b2e47319e62d4b611.
