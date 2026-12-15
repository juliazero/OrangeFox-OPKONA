# OrangeFox Recovery for OnePlus 8 / 8 Pro / 8T / 9R

Unofficial unified OrangeFox R12.0 recovery for OPKONA, maintained by juliazero.

| Device | Codename |
| --- | --- |
| OnePlus 8 | `instantnoodle` |
| OnePlus 8 Pro | `instantnoodlep` |
| OnePlus 8T | `kebab` |
| OnePlus 9R | `lemonades` |

One recovery image and one ZIP installer for the four devices, with a source-built Linux 4.19.325 kernel, dedicated A/B recovery support, FBE, backups, ADB sideload, MTP and fastbootd.

[**Download latest release**](https://github.com/juliazero/OrangeFox-OPKONA/releases/latest) | [Report an issue](https://github.com/juliazero/OrangeFox-OPKONA/issues)

## Installation

1. Back up important data and verify the downloads against `SHA256SUMS`. An unlocked bootloader is required.
2. Temporarily boot the IMG with `fastboot boot <image>.img`.
3. Install the ZIP from recovery or using ADB sideload.
4. Reboot to recovery manually.

Do not flash the image to boot, vendor_boot or super. The ZIP can also be installed using Magisk, APatch or KernelSU on a compatible rooted ROM.

See [installation details](docs/INSTALLATION.md) before installing.

## Compatibility

Tested on OnePlus 8T (KB2003) with crDroid 13.1 (Android 17). Other models and older firmware are supported targets with source-level validation, but have not been physically tested with this build. Stock OxygenOS decryption is not guaranteed.

See [validation and limitations](docs/VALIDATION.md) for precise coverage.

## Development

[Build instructions](BUILD.md) · [Changelog](CHANGELOG.md) · [Upstream changelog](docs/UPSTREAM_CHANGELOG.md)

## Credits

- [OrangeFox Recovery Project](https://gitlab.com/OrangeFox) and [TeamWin](https://github.com/TeamWin).
- [Wishmasterflo](https://github.com/Wishmasterflo/device_oneplus_opkona) — original unified OPKONA device tree and historical builds.
- [LineageOS](https://github.com/LineageOS/android_kernel_oneplus_sm8250) — kernel source.
- [Magisk](https://github.com/topjohnwu/Magisk) and [APatch](https://github.com/bmax121/APatch).
- Contributors credited in the [original changelog](docs/UPSTREAM_CHANGELOG.md).

Upstream licenses and third-party distribution terms apply.
