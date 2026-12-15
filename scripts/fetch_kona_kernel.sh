#!/usr/bin/env bash
set -euo pipefail
root="$(realpath -e "$1")"
test "$(cat "$root/.opkona-build-root")" = OPKONA
rev=078365e5318de0a30a41f9707070b610bcd20f13
src="$root/kernel/oneplus/sm8250-known-good"
tool="$root/toolchains/clang-r596125"
mkdir -p "$(dirname "$src")" "$(dirname "$tool")"
if [[ ! -d "$src" ]]; then
    git init -q "$src"
    git -C "$src" remote add origin https://github.com/LineageOS/android_kernel_oneplus_sm8250.git
    git -C "$src" fetch --depth=1 --no-tags origin "$rev"
    git -C "$src" checkout --detach FETCH_HEAD
fi
test "$(git -C "$src" rev-parse HEAD)" = "$rev"
git -C "$src" diff --quiet HEAD --
if [[ ! -d "$tool" ]]; then
    stage="$(mktemp -d "$root/toolchains/.clang-r596125.XXXXXX")"
    trap 'rm -rf "$stage"' EXIT
    curl -fL --retry 3 --connect-timeout 20 \
        https://android.googlesource.com/platform/prebuilts/clang/host/linux-x86/+archive/da7866b89c1af4474cab8a8be77a9104c565cb2f/clang-r596125.tar.gz \
        -o "$stage/toolchain.tar.gz"
    mkdir "$stage/extracted"
    tar -xzf "$stage/toolchain.tar.gz" -C "$stage/extracted"
    (cd "$stage/extracted" && printf '%s\n' \
        'b50deb7c48633d03c02b15b6508d79768027e80422265d7a4a7f2f13d2f01d97  bin/clang' \
        '96473352cecb545fd039e3291771f7ae78f8a7a48d16703cb19d60b5379999b6  bin/clang-real' | sha256sum -c -)
    mv "$stage/extracted" "$tool"
fi
"$tool/bin/clang" --version | tee /tmp/opkona-clang-version.txt
grep -F 'clang version 22.0.2' /tmp/opkona-clang-version.txt
grep -F 'r596125' /tmp/opkona-clang-version.txt
