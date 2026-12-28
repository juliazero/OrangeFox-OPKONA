# Validation and limitations

## Hardware coverage

| Device | Evidence |
| --- | --- |
| OnePlus 8 | Source and device-tree audits; no physical test |
| OnePlus 8 Pro | FHD/QHD coordinate tests; no physical test |
| OnePlus 8T (KB2003) | Hardware testing on crDroid 13.1 / Android 17 |
| OnePlus 9R | Source and device-tree audits; no physical test |

The following results summarize tests performed during development. They are not a guarantee that every later build, ROM or firmware combination has been retested.

| Function | Validation |
| --- | --- |
| Source-built kernel, DTB and DTBO | Booted on KB2003 |
| FBEv2 with PIN | Hardware verified |
| Data backup and restore | Same-ROM, active PIN; earlier development image |
| ADB and MTP | Hardware verified; MTP fixes also covered by host regression tests |
| Theme switching | Duplicate overlay regression test; OPKONA hardware retest pending |
| Fastbootd | Hardware verified |
| Touch, gestures and sleep/wake | Hardware verified on KB2003 |
| ZIP installation via ADB sideload | Hardware verified; matching recovery images skipped |
| Complete recovery reinstall | Both recovery slots verified by SHA-256 |
| APatch Android installer | Backend installation verified; matching images skipped; OTA-independent installer covered by host fixtures, live post-OTA retest pending |
| Magisk / KernelSU installer | Implemented; hardware testing pending |
| Super backup and restore | Confirmed on original upstream recovery; not repeated on this port |
| ROM OTA / sideload persistence | Simulated overwrite tests; actual ROM update not performed |
| Android boot after recovery installation | Hardware verified; root retained |
| Legacy FBE / ICE | Source and historical donor audits only |
| FHD / QHD touch and coordinates | Compiled host tests |

## Limitations

- Other models, older firmware, stock OxygenOS decryption, pattern/password decryption and cross-ROM or format-data restore remain unverified.
- Optional inherited CryptoEng packaging issues are documented in the [HAL audit](HAL_AND_DISPLAY_AUDIT.md); this service was not needed on the tested device.
- A bit-identical clean build has not been independently reproduced.

## Further evidence

[Compatibility audit](COMPATIBILITY.md) | [Installer and legacy audit](INSTALLER_AND_LEGACY_AUDIT.md) | [HAL and display audit](HAL_AND_DISPLAY_AUDIT.md) | [Release checklist](RELEASE_CHECKLIST.md) | [Historical test record](INITIAL_VALIDATION.md)
