# OrangeFox Recovery for OnePlus 8 / 8 Pro / 8T / 9R

Unified unofficial OrangeFox R12.0 recovery for OPKONA, maintained by juliazero.

[Download releases](https://github.com/juliazero/OrangeFox-OPKONA/releases) | [Installation guide](docs/INSTALLATION.md) | [Report an issue](https://github.com/juliazero/OrangeFox-OPKONA/issues)

## Supported devices

| Device | Codename |
| --- | --- |
| OnePlus 8 | `instantnoodle` |
| OnePlus 8 Pro | `instantnoodlep` |
| OnePlus 8T | `kebab` |
| OnePlus 9R | `lemonades` |

A single IMG and ZIP support all four target models. Features include a source-built Linux 4.19 kernel, FBE decryption, backup and restore, ADB sideload, MTP and fastbootd.

## Installation

- **Fastboot:** flash the IMG to both dedicated recovery partitions.
- **Existing custom recovery:** install the ZIP from the Install menu or via ADB sideload.
- **Rooted Android:** install the ZIP through a compatible root manager (APatch, Magisk or KernelSU).

An unlocked bootloader is required. Back up your data before installing. Never flash the recovery IMG to boot, vendor_boot or super.

## Compatibility

Hardware testing has been performed on the OnePlus 8T (KB2003) with crDroid 13.1 (Android 17). Other supported models and older firmware have not received equivalent hardware testing. Stock OxygenOS decryption is not guaranteed. See [validation and limitations](docs/VALIDATION.md).

## Development

[Build instructions](BUILD.md) | [GitHub Actions](../../actions) | [Changelog](CHANGELOG.md)

## Credits

- [OrangeFox Recovery Project](https://gitlab.com/OrangeFox) and [TeamWin](https://github.com/TeamWin).
- [Wishmasterflo](https://github.com/Wishmasterflo/device_oneplus_opkona) - original unified OPKONA device tree.
- [LineageOS](https://github.com/LineageOS/android_kernel_oneplus_sm8250) - kernel source.
- [Magisk](https://github.com/topjohnwu/Magisk) and [APatch](https://github.com/bmax121/APatch).
- Contributors credited in the [upstream changelog](docs/UPSTREAM_CHANGELOG.md).

Upstream licenses and third-party distribution terms apply.
