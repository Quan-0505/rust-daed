#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "${1:?Usage: build-freebsd-release.sh OUTPUT_DIR FREEBSD15_SYSROOT}")
sysroot=$(realpath -e "${2:?Usage: build-freebsd-release.sh OUTPUT_DIR FREEBSD15_SYSROOT}")
version=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["freebsd"]["version"])' "$repo/source/upstream.json")

mkdir -p "$out/bin" "$out/wrappers"
python3 "$repo/scripts/prepare-freebsd-sources.py" "$out/core"

cat > "$out/wrappers/x86_64-freebsd-clang" <<EOF
#!/bin/sh
exec clang --target=x86_64-unknown-freebsd15.1 --sysroot=$sysroot "\$@"
EOF
cat > "$out/wrappers/x86_64-freebsd-clang++" <<EOF
#!/bin/sh
exec clang++ --target=x86_64-unknown-freebsd15.1 --sysroot=$sysroot "\$@"
EOF
chmod 755 "$out/wrappers/x86_64-freebsd-clang" "$out/wrappers/x86_64-freebsd-clang++"

cd "$out/core"
active_tc=$(rustup show active-toolchain | awk '{print $1}')
rustup target add --toolchain "$active_tc" x86_64-unknown-freebsd

export CC_x86_64_unknown_freebsd="$out/wrappers/x86_64-freebsd-clang"
export CXX_x86_64_unknown_freebsd="$out/wrappers/x86_64-freebsd-clang++"
export AR_x86_64_unknown_freebsd="llvm-ar"
export CARGO_TARGET_X86_64_UNKNOWN_FREEBSD_LINKER="$CC_x86_64_unknown_freebsd"
export CARGO_TARGET_X86_64_UNKNOWN_FREEBSD_RUSTFLAGS="-C target-cpu=x86-64-v2 -C link-arg=--sysroot=$sysroot -C link-arg=-fuse-ld=lld"
export BINDGEN_EXTRA_CLANG_ARGS_x86_64_unknown_freebsd="--target=x86_64-unknown-freebsd15.1 --sysroot=$sysroot -isystem $sysroot/usr/include"
export CARGO_PROFILE_RELEASE_LTO=thin
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=4
export DAE_DAEMON_VERSION="daed rust-native product $version dae-core=95f1174c29d3+freebsd-resilience profile=release target=x86_64-unknown-freebsd features=system-allocator"

cargo build --locked --release --target x86_64-unknown-freebsd -p dae-daemon --bin daed --no-default-features --features product-api,allocator-system
llvm-strip -o "$out/bin/daed-freebsd-amd64" target/x86_64-unknown-freebsd/release/daed
sha256sum "$out/bin/daed-freebsd-amd64"
