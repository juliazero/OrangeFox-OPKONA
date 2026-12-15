# Validation and limitations

## Device matrix

| Device | Current-build hardware test |
| --- | --- |
| OnePlus 8 (instantnoodle) | Not tested; device-tree, FBE/ICE and coordinate audits only |
| OnePlus 8 Pro (instantnoodlep) | Not tested; FHD/QHD coordinate tests |
| OnePlus 8T (kebab, KB2003) | Tested on crDroid 13.1 / Android 17 |
| OnePlus 9R (lemonades) | Not tested; device-tree and coordinate audits only |

## Test results

| Function | Evidence |
| --- | --- |
| Own kernel / DTB / DTBO | Booted on KB2003 |
| FBEv2 with PIN | Hardware verified |
| Data backup / restore | Same-ROM, active PIN; earlier development image |
| ADB and MTP | Hardware verified |
| Fastbootd | Hardware verified |
| Touch / gestures / sleep-wake | Hardware verified |
| ZIP installation via ADB sideload | Hardware verified, matching images skipped |
| Complete recovery reinstall | Both recovery slots verified by SHA-256 |
| APatch Android installer | Actual backend install, matching images skipped |
| Magisk / KernelSU installer | Implemented, not physically tested |
| Super backup / restore | User confirmed on original upstream version; not repeated on this build |
| ROM OTA / sideload persistence | Simulated overwrite tests; actual ROM update not performed |
| Boot Android after recovery installation | Hardware verified; root retained |
| Legacy FBE / ICE | Source audit and historical donor comparison, no physical decryption test |
| FHD / QHD touch and coordinates | Eight local tests |

The release IMG is byte-identical to the tested GNU image. The release ZIP changes packaging/version metadata from the tested APatch ZIP, not the recovery payload.

## Known limitations

- Historical OxygenOS and other custom ROMs, pattern/password decryption and physical tests on the other three models remain unverified.
- Optional CryptoEng packaging issues inherited from the historical tree are documented; the service is not needed for the tested KB2003 configuration.
- Do not infer universal stock OxygenOS decryption support.
- The kernel contains the inherited nonfatal panel GPIO warning. The standard F2FS option message alone is not evidence of corruption.
- Independent reproduction of a bit-identical clean build has not been established.

Detailed evidence: [checklist](RELEASE_CHECKLIST.md), [compatibility](COMPATIBILITY.md), [installer and legacy audit](INSTALLER_AND_LEGACY_AUDIT.md), [HAL and display audit](HAL_AND_DISPLAY_AUDIT.md).
