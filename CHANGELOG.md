# Changelog

## 1.0.0 — initial unofficial OPKONA release

- Source-built Linux 4.19.325 kernel, DTB and DTBO.
- Improved recovery UI, CPU rendering, scrolling, text layout and status bar.
- Fixed touch endpoints, side gestures and display sleep/wake on OnePlus 8T.
- Fixed fastbootd initialization and Windows USB enumeration.
- Improved ROM identification, first-API selection and FBE compatibility.
- Validated same-ROM Data backup and restore on OnePlus 8T.
- Improved ADB sideload buffers.
- Preserve the complete recovery image across supported ROM installations, with per-slot readback verification and error reporting.
- Unified signed ZIP installer for both dedicated recovery partitions, including Android root-manager installation.
- Preserve existing recovery settings and avoid patching Android partitions during ZIP installation.
- APatch installer and embedded APatch add-ons; Magisk and KernelSU installer entry points.
- Added host-side regression tests and historical firmware compatibility audits.

Tested on KB2003 with crDroid 13.1 / Android 17. See [validation](docs/VALIDATION.md) for limitations; not all devices, ROMs or root managers have been tested physically.

See [upstream changelog](docs/UPSTREAM_CHANGELOG.md) for earlier releases of the original port.
