# Release checklist

Use this checklist for each new release. Record the tested commit, image checksum, device and ROM with the results. Do not mark hardware tests as passed based on host tests alone.

## Build and packaging

- [ ] Build from committed device-tree sources and the pinned source manifest.
- [ ] Verify the kernel and DT bundle, packed recovery contents and AVB image.
- [ ] Run the source-stage, installer, reflash and regression tests.
- [ ] Verify the signed ZIP, embedded IMG and supported device aliases.
- [ ] Verify SHA256SUMS and matching IMG/ZIP version names.

## Hardware smoke test

- [ ] Boot recovery and verify touch, gestures, display and theme changes.
- [ ] Verify PIN decryption, storage access, ADB, MTP and USB reconnect.
- [ ] Verify fastbootd and recovery reboot.
- [ ] Verify ZIP installation, slot preservation and Android boot.
- [ ] Verify automatic reinstall and backup/restore if applicable and safe.

Use a separate test environment for destructive restore, format or ROM migration tests. Record untested devices, ROMs and features explicitly.

## Publication

- [ ] Review release notes and known limitations.
- [ ] Verify the release tag and artifact names match the selected version.
- [ ] Publish IMG, ZIP and SHA256SUMS together.

See [validation](VALIDATION.md) for documented coverage and [historical test results](INITIAL_VALIDATION.md) for the initial test campaign.
