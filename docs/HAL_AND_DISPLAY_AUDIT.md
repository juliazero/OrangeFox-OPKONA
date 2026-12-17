# HAL and display compatibility audit

> Historical development evidence. For the current installation guide and recorded test coverage, see [Installation](INSTALLATION.md) and [Validation](VALIDATION.md).

## Core decryption services

The packed 12:42:06 GNU image (82d399deaa4d854a13366b51e762ddbb294e18b8cddb4854d505938feaefd24a)
contains real ELF binaries for Keymaster 4.0/4.1, Gatekeeper 1.0, qseecomd
and their principal libraries. All eight checked core blobs match the
five historical OPKONA R12 images byte for byte, including OOS12 and
OOS13 V15. The R11.1 OOS11 image has different versions of all eight.
The stock OOS13.1 donor-reported hashes likewise differ, so matching
service names do not prove ABI/firmware equivalence.

The upstream init scripts support both explicit Keymaster 4.0/4.1 and
4.x. The installed ROM's vendor manifest is inspected before crypto
setup; the KB2003 log selects 4.x and user 0 decrypts. The configured
fallback is 4.1 if the vendor manifest is unavailable; this is an
unverified case on older firmware. Keep the known-working core blobs.

Optional CryptoEng has two inherited packaging issues: its init path
includes /hw/ whereas the binary is directly under /system/bin, and
nine firmware files are 96-byte Cygwin symbolic-link records, not real
firmware. All their encoded targets are absent in the packed CPIO.
The service is not running on the verified KB2003; decryption succeeds.
Do not start this service by fixing its path alone or copy arbitrary
firmware. Need actual matching stock blobs if a device demonstrably
requires it. No change to the working crypto path in this audit.

Reproduce with scripts/audit_kona_hal.py IMAGE REFERENCE_DIR --output REPORT.
See hal-audit.json for the exact hashes and encoded targets.

## Display and touch

Pinned Kona kernel panel sources:
- instantnoodle: 1080 x 2400
- instantnoodlep: 1080 x 2376 and 1440 x 3168
- kebab and lemonades: 1080 x 2400

OrangeFox uses screen_original_h=2400 as logical theme height, not
a fixed hardware mode; actual framebuffer dimensions determine scaling.
The packed theme has 1080 design width. The side gesture zones are
anchored to actual edges after scaling, and the touch mapper uses the
reported axis range. The host test compiles the actual scaling,
touch mapping and side-gesture conditions extracted from staged source.
Eight cases passed, including adjacent endpoint discrepancies and
FHD/QHD touch/framebuffer combinations. QHD uses 128px edge zones and
160px horizontal travel, versus 96/120px at 1080 width.

This checks the numerical coordinate path, not real panel initialization,
cutout fit, touch firmware, or all GUI layout. The fixed 550 brightness
cap is retained, not a claim that every panel has hardware max=550.
The actual KB2003 hardware max is 2047. The existing 50% default refers
to the configured cap. No change to its saved brightness.

Physical 8/8 Pro/9R tests and historic ROM decryption remain outstanding.
