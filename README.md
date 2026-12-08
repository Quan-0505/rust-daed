# rust-daed

Rust 原生 daed + sticky-ip，基于固定版本的 DaedNext 管理界面和 DaeNext 引擎。

[English](README.en.md) · [安装包](https://github.com/Quan-0505/rust-daed/releases/latest)

## v3.2.4 候选构建

同步上游最新源码并精选移植 `DaedNext-KernelSU`（`v0.1.0-alpha12`）中适用于 Linux/OpenWrt 网关的通用优化：

- **上游源码同步**：DaedNext 界面升至 `12548f7352a0`（Signal 主题、控制台重构、加密 VLESS 传输支持与打包去 `iproute2` 硬依赖），DaeNext 引擎升至 `3d55a5fedb13`（原生 `rtnetlink` 拓扑与陈旧 TC 恢复、空闲加密缓冲与原生堆页回收、内存压力自适应准入、BoringSSL/ML-DSA 更新及原生三档 `RuntimeMapProfile`）。
- **既有补丁保留**：原有 4 份网关补丁（`sticky-ip-full.patch`、`sipa-rawip.patch`、`bpf-lpm-enomem-retry.patch`、`direct-tcp-traffic-accounting.patch`）在新基线上零冲突应用。
- **新增 2 份跨平台补丁**（均在 `source/upstream.json` 锁定 SHA-256 并附回归测试）：
  - `patches/dns-validate-dry-run.patch`（参考 `DaedNext-KernelSU` `1035c16c` / `olicesx/dae@kdae` `096a3d5d`）：`daed validate` 阶段干跑编译 DNS `request`/`response` 路由规则，提前拦截非法出口名称。
  - `patches/lifecycle-lock-interface-recovery.patch`（参考 `DaedNext-KernelSU` `21858174`）：接口恢复自检、候选构建到激活全程持同一生命周期锁，消除多网卡/PPPoE 切换并发竞态。
- **架构取舍**：未引入 Android 专属修改，也未硬改 `maps.rs` 砍半容量——`3d55a5fedb13` 已内置 `RuntimeMapProfile`（`low-memory` / `balanced` / `high-performance`）自动覆盖 6 张核心 eBPF 表，兼顾小内存软路由与大内存旁路由。Debian 打包将 `iproute2` 从强制 `Depends` 调整为 `Recommends`。
- **实机验证状态**：
  - 已在 `40.4`（Pentium Gold G5400T，Linux `7.4.0-rc3-daed-fleet`，`x86-64-v2/SSE` 包）与 `30.3`（Core i3-8100T，Linux `7.4.0-rc3-daed-fleet`，`x86-64-v3/AVX2` 包）完成完整备份、现网数据库只读 `validate --runtime` 预检与 `dpkg -i` 升级验收：
  - 两机启动耗时 `937 ms` / `932 ms`，启动后原生堆回收 `89.37 MB` / `89.30 MB`，运行期 RSS 约 `74.0 MiB` / `73.3 MiB`，6 个 eBPF 程序与 14 张 Map 经 `Rust/Aya tcx` 全部正常挂载，日志零报错；
  - 10 张 SQLite 核心表（账号、节点、订阅、群组、绑定、路由、DNS、全局配置）升级前后哈希完全一致；新版 WebUI 返回 `HTTP 200`；外部 UDP/TCP DNS（国内及海外域名）6/6 通过；百度、Google、ChatGPT、Gemini API 真实 HTTPS 连通与 `daed reload` 热重载均通过；
  - `50.5`、`50.225`、`40.224`、`30.223` 及 ARM64 平台尚未部署验收。详述见 [source/UPSTREAM-20261208.md](source/UPSTREAM-20261208.md)。

## v3.2.3 候选构建

沿用 v3.2.2 固定源码及兼容补丁，新增用户态 direct TCP 统计修复。direct TCP 保留连接字节日志，从总览上传／下载累计计数中排除；复用中继的 SOCKS／HTTP CONNECT 代理继续计量。UDP 和 DNS 计数口径尚未调整。

新增补丁通过 SHA256 锁定，构建包含 direct／代理回归测试。40.4（G5400T）已安装 x86-64-v2/SSE 候选包并完成实机验收。同一地址下载 2 MiB：旧版 direct 总览增量 2,121,106 字节；新版两轮 direct 增量 23,761／148,971 字节（含同期其他业务）；新版 proxy 增量 2,133,717 字节。两条路径均有实际出口日志，回归测试确认 direct TCP 字节不再进入共享总计数。

[完整构建和校验](https://github.com/Quan-0505/rust-daed/actions/runs/47073737120)通过：TCP 55 项通过、1 项基准跳过，BPF 20 项通过，生成两个 DEB 和四个原始 APK。40.4 的账号、节点、订阅、群组及绑定、路由、DNS、全局配置逐项一致；Windows 客户端 UDP／TCP DNS、Google／ChatGPT／Gemini HTTPS、管理页面通过。首次 proxy 对照连接超时，重试下载成功。30.3（i3-8100T）也已安装 AVX2 候选包并通过同条件验收：2 MiB direct 下载的总览增量从 2,125,853 字节降至 18,987 字节（含同期业务），proxy 增量为 2,121,615 字节。原账号、节点、群组、订阅、路由、DNS 和全局配置一致，UDP／TCP DNS、三站 HTTPS 和 WebUI 均通过。50.5（AVX2）与 50.225（SSE）也已按主备顺序升级并验收：先固定 OPNsense 流量与 DNS 到 50.225，启动并升级 50.5，验收后恢复主用 50.5，再升级 50.225。2 MiB direct 下载的总览增量分别从 2,351,349／2,107,844 字节降至 28,595／5,445 字节（含同期业务）；proxy 增量为 2,116,724／2,112,495 字节。两机原配置内容一致，客户端 UDP／TCP DNS、Google／ChatGPT／Gemini HTTPS、READY 和数据库校验均通过。OPNsense 自动主备与 DNS 看护已恢复，当前主用 50.5、备用 50.225。补充日志复查：50.5 存在日本 AnyTLS 节点域名解析超时、UDP 流关闭及偶发 AI 组无可用节点，尚未确定与升级的关系，不能将上述冒烟测试视为无错误的满负载验收；50.225 同期未见此类错误。40.224 与 30.223 尚未升级。

## v3.2.2

[下载 v3.2.2](https://github.com/Quan-0505/rust-daed/releases/tag/v3.2.2)。固定 DaedNext 界面 `76ad4577501b`、DaeNext 引擎 `d0c477e62617`，包含监听器发布、socket cookie 所有权连续性和回滚处理更新，并保留 sticky-ip、SIPA RAWIP 与 BPF LPM 重试兼容补丁。

已在三台 Debian amd64 主机完成实机验证，包括现有 Rust 升级和两台 Go KDAE 迁移：账户及配置保留、服务重启与就绪、重载请求、Web 资源、UDP/TCP DNS、真实 HTTPS 转发。ARM64 包完成交叉编译与包校验，未据此宣称 ARM64 实机验收。F50 仍需使用 veth 网络命名空间。

生产构建采用上游默认功能：Aya/eBPF、jemalloc、BoringSSL。Web 文件安装到 `/usr/share/daed/web`，使用最新上游界面；仓库根目录的开发演示页面不进入安装包。

## 安装包

- Debian/Ubuntu：提供 `rust-daed_3.2.2-linux-x86_64_v2_sse.deb` 和 `rust-daed_3.2.2-linux-x86_64_v3_avx2.deb`。两种 CPU 基线分别编译。
- OpenWrt 25.12：`rust-daed-r2s.apk`、`rust-daed-r3s.apk`、`rust-daed-r4s.apk`、`rust-daed-x86.apk`，实际为 SDK 生成的 APK v3。
- 对应的 `*-v2.apk` 是 APK v2 归档，仅用于匹配的旧 APK 工具链，不能安装到要求 v3 的系统。

访问 `http://设备IP:2023` 创建或使用自己的账号。服务数据保存在 `/etc/daed`，不随安装包分发。Rust 与 [Go KDAE](https://github.com/Quan-0505/daed-kdae) 使用同一程序路径与端口，不能同时运行；切换前备份自己的程序、数据库与设置。

需要 Linux 内核 BTF、TC/eBPF 与 veth 支持；`ip`/`tc` 在原生 `rtnetlink` 引擎下已转为可选排障工具。安装包格式正确并不代表设备内核具备这些功能。升级和安装测试以发布说明中实际列出的平台为准。

## 从源码构建

Linux 构建机需要 Rust stable、nightly + rust-src、bpf-linker、clang/LLVM、libelf、CMake、Perl、pkg-config、GNU C/C++、ARM64 交叉编译器、Node.js 24、pnpm 10.24、Python 3、curl 和 dpkg-deb。

```sh
bash scripts/build-release.sh /absolute/path/to/new-output-directory
# Optional validation; requires root / namespace privileges.
bash scripts/test-release.sh /absolute/path/to/new-output-directory
```

`source/upstream.json` 固定版本、源码提交、补丁 SHA256 和 CPU 基线。准备脚本拒绝覆盖已有源码目录；构建默认两个任务，关闭 LTO，生成独立 amd64-v2/v3 与 ARM64 程序，以及 2 个 DEB 和 4 个原始 APK。`.github/workflows/build-release.yml` 会在 Linux CI 构建并校验这些包；正式发布前由 `.github/workflows/repack-apk-v3.yml` 使用 OpenWrt SDK 转换 v3。

`patches/sticky-ip-full.patch` 与 `source/sticky.rs` 保留 sticky-ip 改动及单元测试；上游许可证与归属保留。项目许可见 [LICENSE](LICENSE)。源码与安装包只使用公开物料，不包含订阅、节点、密码、令牌、数据库或设备备份。

## 2026-11-02 上游同步

当前固定界面源码为 `76ad4577501b`，DaeNext 引擎为 `d0c477e62617`，包含监听器发布、socket cookie 连续性及回滚处理更新。保留 sticky-ip、SIPA RAWIP 和 BPF LPM 兼容补丁。[完整构建与 Linux 校验](https://github.com/Quan-0505/rust-daed/actions/runs/41465457117)已通过。Go 迁移应使用独立 Rust 数据目录，保留原始 Go 数据库；停止旧服务后确认归属，再清理旧引擎残留的 `dae0`／`daens` 网络对象，避免名称冲突。明确设置 systemd 的配置目录和数据库路径，并保留该覆盖配置。
