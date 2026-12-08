## v3.2.4 candidate

Advances pinned upstream sources to DaedNext UI `12548f7352a0` and DaeNext core `3d55a5fedb13` (matching the core revision validated in `Quan-0505/DaedNext-KernelSU` `v0.1.0-alpha12`), bringing native `rtnetlink` topology/TC recovery, idle crypto buffer and native heap reclamation, memory-pressure adaptive admission, automatic `RuntimeMapProfile` (`low-memory` / `balanced` / `high-performance`) eBPF sizing, BoringSSL updates, the redesigned Signal WebUI, and encrypted VLESS transports.

All four existing gateway patches (`sticky-ip-full`, `sipa-rawip`, `bpf-lpm-enomem-retry`, `direct-tcp-traffic-accounting`) apply cleanly and remain SHA-256 pinned alongside two newly ported cross-platform patches with unit regression tests:

- `patches/dns-validate-dry-run.patch` (from `DaedNext-KernelSU` `1035c16c` / `olicesx/dae@kdae` `096a3d5d`): dry-run compiles DNS `request`/`response` routing matchers during `daed validate` so invalid upstream actions fail early.
- `patches/lifecycle-lock-interface-recovery.patch` (from `DaedNext-KernelSU` `21858174`): holds the product runtime lifecycle lock continuously from interface observation through preparation and activation.

Android-only modifications and compile-time `maps.rs` halving are intentionally excluded in favor of upstream `RuntimeMapProfile`. Debian packaging changes `iproute2` from a hard `Depends` to `Recommends`. Live upgrade validation has passed on `40.4` (G5400T, `x86-64-v2/SSE`) and `30.3` (i3-8100T, `x86-64-v3/AVX2`), both on Linux `7.4.0-rc3-daed-fleet`: preflight `validate --runtime`, `dpkg -i` upgrade, `937 ms` / `932 ms` startup with `89.37 MB` / `89.30 MB` post-startup heap reclamation (~`74 MiB` / `73 MiB` RSS), zero database diffs across all 10 core tables, new WebUI `HTTP 200`, external UDP/TCP DNS, real HTTPS checks (Baidu/Google/ChatGPT/Gemini API), and `daed reload`. `50.5`, `50.225`, `40.224`, `30.223`, and ARM64 hosts have not been upgraded yet; see [source/UPSTREAM-20261208.md](source/UPSTREAM-20261208.md).

## v3.2.3 candidate

Retains v3.2.2 pinned sources and compatibility patches. Excludes direct TCP relay bytes from overview totals while preserving connection logs and shared proxy relay accounting. UDP and DNS accounting are unchanged. The SHA256-pinned patch has native TCP regression coverage. The SSE candidate is installed and validated on 40.4 (G5400T). For a 2 MiB payload, the old direct overview increased by 2,121,106 bytes, while two new direct samples increased by 23,761 and 148,971 bytes including concurrent background traffic. The new proxy sample increased by 2,133,717 bytes. Both paths were confirmed in live logs. The initial proxy attempt timed out and the retry succeeded.

The full build passed 55 TCP tests (one ignored benchmark), 20 BPF tests, and package checks. Device accounts, nodes, subscriptions, groups, routing, DNS and global configuration matched the pre-upgrade state. Client UDP/TCP DNS, Google/ChatGPT/Gemini HTTPS and the WebUI passed. 30.3 (i3-8100T) also passed with the AVX2 candidate: a 2 MiB direct download changed the overview by 18,987 bytes including concurrent traffic, compared with 2,125,853 bytes on v3.2.2. The new proxy sample increased by 2,121,615 bytes. Original configuration was preserved, and client UDP/TCP DNS, three HTTPS sites and the WebUI passed. 50.5 (AVX2) and 50.225 (SSE) also passed a sequential HA upgrade: traffic and DNS were pinned to the standby before starting and upgrading the primary; the primary was restored before upgrading the standby. For 2 MiB direct downloads, overview deltas fell from 2,351,349 / 2,107,844 bytes to 28,595 / 5,445 bytes including concurrent traffic; proxy deltas were 2,116,724 / 2,112,495 bytes. Configuration content, client UDP/TCP DNS, Google/ChatGPT/Gemini HTTPS, readiness and database integrity passed on both. Automatic gateway and DNS failover are restored, with 50.5 primary and 50.225 standby. A subsequent log review found repeated Japanese AnyTLS node hostname resolution timeouts, closed UDP streams and occasional unavailable AI dialers on 50.5. The cause and relation to the upgrade remain undetermined; the smoke tests do not establish error-free full-load acceptance. No corresponding errors were observed on 50.225 in the same review. 40.224 and 30.223 have not been upgraded. [Build and artifacts](https://github.com/Quan-0505/rust-daed/actions/runs/47073737120)

# rust-daed

Rust-native daed with sticky-ip, pinned DaedNext UI and DaeNext engine.

[简体中文](README.md) · [Releases](https://github.com/Quan-0505/rust-daed/releases/latest)

[Version 3.2.2](https://github.com/Quan-0505/rust-daed/releases/tag/v3.2.2) pins UI `76ad4577501b` and DaeNext `d0c477e62617`, including listener publication and socket ownership continuity fixes. Sticky-ip, SIPA RAWIP and BPF LPM retry compatibility are retained.

The full Linux build passed. Three Debian amd64 hosts passed live deployment validation, including an existing Rust upgrade and two Go KDAE migrations: preserved account/configuration state, service restart and readiness, reload requests, web assets, UDP/TCP DNS and real HTTPS forwarding. ARM64 packages were cross-built and package-verified; ARM64 hardware acceptance is not claimed.

For Go migration, use a separate Rust state directory and preserve the Go database. After stopping the old daemon and verifying ownership, remove its leftover `dae0`/`daens` runtime objects before Rust starts. Keep explicit config/state paths in the systemd override for future upgrades.

Production builds retain the upstream default native Aya/eBPF, jemalloc and BoringSSL features. The real upstream UI is installed under `/usr/share/daed/web`; the development mock dashboard at this repository root is not shipped.

Two Debian packages use separately compiled x86-64-v2 and x86-64-v3 binaries. Four canonical OpenWrt 25.12 APKs are actual SDK-built APK v3; `*-v2.apk` files preserve the original format for matching APK v2 systems. No tar archive is relabelled as v3.

The service listens on port 2023 and stores private state under `/etc/daed`. Go KDAE and Rust daed share program paths/ports and cannot run together. Back up your own state before switching. Linux BTF, TC/eBPF and veth support are required (`ip`/`tc` are now optional troubleshooting tools with native `rtnetlink`).

Build on Linux with stable Rust, nightly/rust-src, bpf-linker, clang/LLVM/libelf, CMake, Perl, pkg-config, C/C++ and ARM64 cross compilers, Node.js 24, pnpm 10.24, Python 3, curl and dpkg-deb:

```sh
bash scripts/build-release.sh /absolute/path/to/new-output-directory
# Optional validation; requires root / namespace privileges.
bash scripts/test-release.sh /absolute/path/to/new-output-directory
```

`source/upstream.json` pins source commits, patch hashes and CPU baselines. Source preparation refuses an existing destination. Builds use two jobs, static CRT, one codegen unit and LTO disabled. The Linux CI build validates all package payloads; the SDK workflow converts canonical APK assets to v3. Only public source, web assets and geodata are packaged; no accounts, subscriptions, nodes, passwords, tokens, databases or device backups are included. See [LICENSE](LICENSE).
