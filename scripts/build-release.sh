#!/usr/bin/env bash
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
out=$(realpath -m "$1")
version=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["version"])' "$repo/source/upstream.json")
ui_rev=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["ui"]["revision"][:12])' "$repo/source/upstream.json")
core=$(python3 -c 'import json,sys;print(json.load(open(sys.argv[1]))["core"]["revision"][:12])' "$repo/source/upstream.json")
export PATH="$HOME/.cargo/bin:/usr/local/go/bin:$PATH"
export CARGO_BUILD_JOBS=${CARGO_BUILD_JOBS:-2}
export CARGO_PROFILE_RELEASE_LTO=false
export CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1
targets=${BUILD_TARGETS:-v2,v3,arm64}
mkdir -p "$out/bin" "$out/geo"
python3 "$repo/scripts/prepare-sources.py" "$out/ui"
ui_dir="$out/ui"
pnpm --dir "$ui_dir" install --frozen-lockfile
python3 -c 'import json,pathlib,sys; p=pathlib.Path(sys.argv[1]); d=json.loads(p.read_text(encoding="utf-8")); d["version"]=sys.argv[2]; p.write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8")' "$ui_dir/apps/web/package.json" "$version"
pnpm --dir "$ui_dir" build --filter daed
pnpm --dir "$ui_dir" --filter daed test
cp -a "$ui_dir/apps/web/dist" "$out/web"
python3 "$repo/scripts/inject-openwrt-embed.py" "$out/web"
cd "$ui_dir/DaeNext"
# rust-toolchain.toml selects the compiler independently of the runner default.
release_toolchain=$(rustup show active-toolchain | awk '{print $1}')
rustup component add --toolchain "$release_toolchain" rust-src
rustup target add --toolchain "$release_toolchain" x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu
cargo fetch --locked
export DAE_DAEMON_VERSION="daed rust-native product version=v$version ui=$ui_rev core=$core+sticky+sipa-rawip+bpf-lpm-retry+direct-tcp-accounting+kdae-sniff+kdae-dns-tc+kdae-param-check+kdae-thp features=native-ebpf,jemalloc,boringssl profile=release,lto-off"
cache=${RUST_RELEASE_CACHE:-/build/rust-daed-$version}
for level in v2 v3; do
  if [[ ",$targets," == *",$level,"* ]]; then
    DAE_DAEMON_VERSION="$DAE_DAEMON_VERSION" \
    CARGO_TARGET_DIR="$cache-$level" RUSTFLAGS="-C target-feature=+crt-static -C target-cpu=x86-64-$level" \
      cargo build --locked --release -p dae-daemon --bin daed --target x86_64-unknown-linux-gnu
    cp "$cache-$level/x86_64-unknown-linux-gnu/release/daed" "$out/bin/daed-amd64-$level"
  fi
done
if [[ ",$targets," == *",arm64,"* ]]; then
  DAE_DAEMON_VERSION="$DAE_DAEMON_VERSION" \
  CARGO_TARGET_DIR="$cache-arm64" RUSTFLAGS='-C target-feature=+crt-static -C target-cpu=generic' \
  CARGO_TARGET_AARCH64_UNKNOWN_LINUX_GNU_LINKER=aarch64-linux-gnu-gcc \
  CC_aarch64_unknown_linux_gnu=aarch64-linux-gnu-gcc CXX_aarch64_unknown_linux_gnu=aarch64-linux-gnu-g++ \
  AR_aarch64_unknown_linux_gnu=aarch64-linux-gnu-ar \
  cargo build --locked --release -p dae-daemon --bin daed --target aarch64-unknown-linux-gnu
  cp "$cache-arm64/aarch64-unknown-linux-gnu/release/daed" "$out/bin/daed-arm64"
fi
for kind in geoip geosite; do
  curl -fLsS --connect-timeout 15 --max-time 120 --retry 2 "https://cdn.jsdelivr.net/gh/Loyalsoldier/v2ray-rules-dat@release/$kind.dat" -o "$out/geo/$kind.dat" || \
    curl -fLsS --connect-timeout 15 --max-time 120 --retry 2 "https://github.com/Loyalsoldier/v2ray-rules-dat/releases/latest/download/$kind.dat" -o "$out/geo/$kind.dat"
done
file "$out"/bin/*
if [[ ",$targets," == *",v2,"* ]]; then
  "$out/bin/daed-amd64-v2" --version
fi
if [[ "$targets" == "v2,v3,arm64" ]]; then
  python3 "$repo/scripts/package-release.py" "$out" "$version"
fi
