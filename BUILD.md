# Building OPKONA

## GitHub Actions

Open [GitHub Actions](https://github.com/juliazero/OrangeFox-OPKONA/actions) and run one of the manually triggered workflows on the desired branch:

- **Build OrangeFox OPKONA:** syncs pinned sources, verifies the kernel bundle, builds recovery and uploads IMG, signed ZIP and SHA256SUMS.
- **Prepare OrangeFox OPKONA release:** selects a release version, builds artifacts and optionally creates a draft or publishes it.

Neither workflow runs automatically on push. Existing release tags are not overwritten.

## Local build

Use a dedicated non-root Linux build environment (WSL2 also works). The build uses OrangeFox's Android 12.1 source base, the pinned [source manifest](docs/build-source-manifest.xml) and a separate device-tree checkout. Do not stage into an OP6xT source tree.

The tested kernel profile is `lineage24-gnu`: Linux 4.19.325, LineageOS sm8250 revision `078365e5318de0a30a41f9707070b610bcd20f13`, Clang r596125 (22.0.2), GNU aarch64 target. See `scripts/build-lineage-kernel-gnu.sh` for kernel inputs and expected bundle layout.

Prepare the dedicated checkout, pinned source dependencies and a trusted original V34 reference image for legacy/reference builds and tests. The default profile uses the verified prebuilt Image, DTB and DTBO from prebuilt/lineage24-gnu; it does not fetch or build the kernel or its Clang toolchain. Mark only that checkout with a file named `.opkona-build-root` containing `OPKONA`.

Commit changes before building. Run:

```sh
bash build-local.sh /path/to/fox-opkona /path/to/V34.img
OPKONA_RELEASE_VERSION="$(cat VERSION)" bash scripts/package_kona_zip.sh /path/to/fox-opkona
```

The build produces a verified IMG in `build-output/`. The second command packages the existing verified IMG with the upstream ZIP generator and signs it. Release artifacts and SHA-256 checksums are written to `build-output/release-<version>/`.

A separate fully clean reproducibility test has not yet been completed. The reference image, proprietary firmware and kernel source/toolchain must be obtained separately. See [validation](docs/VALIDATION.md) and the [release checklist](docs/RELEASE_CHECKLIST.md).

## Refreshing the prebuilt kernel

Only necessary for kernel/DT changes. The bundle is built from the pinned
[LineageOS kernel source](https://github.com/LineageOS/android_kernel_oneplus_sm8250/tree/078365e5318de0a30a41f9707070b610bcd20f13)
using the GNU-target profile and includes its source revision, embedded
config hash and component SHA-256 values. The kernel is GPL-licensed;
its corresponding source and build scripts are linked here.

```sh
export OPKONA_BUILD_ROOT=/path/to/fox-opkona
bash scripts/fetch_kona_kernel.sh "$OPKONA_BUILD_ROOT"
bash scripts/build-lineage-kernel-gnu.sh config
bash scripts/build-lineage-kernel-gnu.sh build
python3 scripts/package_lineage_kernel.py "$OPKONA_BUILD_ROOT" /path/to/new-bundle --gnu
```

Test the new bundle on hardware before replacing the checked-in files.
Preserve the previous bundle and use a new or explicitly refreshed staged
device tree. Normal release builds do not compile the kernel.
