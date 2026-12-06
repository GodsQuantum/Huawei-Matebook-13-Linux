**安全公告（2026-11-19）**：一次深度 S3 睡眠恢复后，指纹与密码均无法解锁。可选的 KDE QML v12 已隔离，Pegasus 已恢复 Plasma 6.8.3 原版 QML。锁屏记住的认证方式已设为 `Regular`（密码），以避开 KDE 崩溃问题 #528285。`Fingerprint=false` 会在选择器中隐藏指纹方式，并行指纹认证仍可运行。用户确认在一次经内核证实的深度 S3 恢复后成功使用密码解锁。重复验证仍待完成。[事故报告](docs/real-hardware-certification.md)。

**可靠性修订（2026-11-19）**：QA63.2 防止部分触摸污染校准，并在已评分的尝试继续前等待确认手指离开。另有独立的 [KDE 6.8.3 原生候选补丁](integration/kscreenlocker-upstream-s3/README.md#plasma-683-native-readiness-candidate)，保留过早发出的认证请求，并可在超时后重启隐式指纹会话。驱动安装器不会替换 KDE。仍须重新进行真机 LOCK/S3 测试；旧 QA63 的结果不能认证本次修订。

**版本状态（2026-12-06）**：[QA63.3 / qa63-4](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.3-mainline) 是当前主分支 QA 源码版本，已在参考 MateBook 安装。两次真实锁屏解锁成功，第二次为首次触摸成功。默认 FDT 配置及生物识别保护不变；自定义校准仍属实验功能，默认禁用。[QA63.2 / qa63-3](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.2) 保留为回退参考。该版本的重复 LOCK/S3/S4、冷启动、未注册手指拒绝及密码回退仍待认证。rel71.74 为较早的稳定参考版，而非当前源码安装器。

**当前 QA 源码安装器：QA63.3（2026-12-06），Arch 包版本为 QA63-4。**
**v12 历史试验（2026-11-18）**。当时启用的可选补丁可在不移动鼠标的情况下启动指纹认证，
并隐藏提示。重新录入右手食指后多次成功解锁，一次采样得分低于 7。
两次经内核证实的深度 S3 恢复后，均在重新放置手指后成功解锁。
三周期验证、S3 恢复后的首次触摸成功率、待机耗电、冷启动和 S4 仍待验证。

早期 QA63 真机测试中，三次 LOCK 和两次深度 S3 均在首次触摸时成功。±18° 未注册手指拒绝、S4、冷启动与重启仍需验证。请保留密码登录。rel71.74 是之前发布的历史标签。

**历史参考机发行版：rel71.74（2026-10-28）。** 锁屏指纹一次触摸成功，S3 一次触摸为用户报告。最近 S3/S4 因 KDE 与 Cloud9 NFS 自动挂载冲突未真正睡眠。重复 S4 和其他机型未认证；保留密码登录。详见 [证据与限制](docs/rel71.74-production-20261028.md)。

# Goodix GXFP51A0 / GF3658 ST411 Linux 驱动

> **仅供 QA 测试的分支（rel71.55，2026 年 10 月 23 日）：** 原生 S3 取消修复和 Plasma Login Manager 6.8.1 并行指纹/PAM 实现已通过软件构建测试，**但 S3、重新启动和冷启动尚未通过真机认证。** 当时 Pegasus 安装的是 rel71.55 QA 测试版；目前为 QA63，尚未通过硬件认证；保留 rel71.49 与原版 KDE 6.8.1 回滚方案。参见 [硬件认证条件](docs/real-hardware-certification.md)。

面向 Huawei MateBook 13 2021 系列中 SPI Goodix GXFP51A0 的实验性原生 libfprint 驱动。

> **English: [README.md](README.md)** · **Français : [README.FR.md](README.FR.md)**

## 历史状态 — 2026-10-08

### 推荐预览版 rel71.30；已完整验证的回退版本 rel71.24

当时的默认版本为 rel71.30（现已被 QA63.3 取代）。在 MateBook 13 参考机通过 KDE 图形界面完成指纹录入后，8/8 次正确指纹验证达到阈值 7。之后的人工负面测试中，未注册手指连续获得 2/3/4 分并被拒绝，已注册右手食指获得 16 分并成功解锁。此结果并非对所有设备的安全性统计证明。独立机器、Ubuntu/GNOME、冷启动和 deep-S3 测试尚未完成。rel71.24 是最近完整验证过的 cold-boot/deep-S3 回退版本；rel71.18 保留为更早的不可变回退基线。

关键 recovery 在 libfprint 枚举之前执行：

```text
restart fprintd
→ 只 unbind spi-GXFP51A0:00
→ GPIO264 active-HIGH ~10 ms 短脉冲
→ LOW + 完全 release GPIO request
→ detached settle
→ 只 rebind spi-GXFP51A0:00
→ udev settle
→ resident fprintd
```

已经连续出现 TLS digest failure 的传感器无需 reboot / power-cycle 即恢复。warm Claim 仍保持 **82–83 ms FAST_READY**；普通 KDE 锁屏和一次手动 deep-S3 suspend/resume 均已验证。

认证策略保持固定阈值 **7**、20-view enrollment、template v4；不融合分数，也不根据低分在同一次按压内重试。一次可用物理按压只评分一次，低于 7 必须抬起后重新放置。

详见 [`docs/validated-checkpoint-71.24.md`](docs/validated-checkpoint-71.24.md) 与 [`docs/recovery-architecture-2026-10-06.md`](docs/recovery-architecture-2026-10-06.md)。

## 安装

重复运行是幂等的：已精确安装的 release 不会重新 build/restart 传感器；真正的驱动更新必须得到新的 `PREWARM_RESULT=READY`。

推荐从源码 checkout 执行：

```bash
./fingerprint/install.sh
```

安装器自动识别 Arch/CachyOS、Debian/Ubuntu、Fedora/RHEL-family、
openSUSE 与 Alpine。Arch/CachyOS 使用原生 pacman 包；systemd 系统通过
service-local `LD_LIBRARY_PATH` **只让 fprintd 使用** `/usr/local`
libfprint。非 systemd 系统通过 `/etc/dbus-1/system-services` 中更高优先级
的 D-Bus activation wrapper 实现同样隔离，不修改全局 `ld.so.conf`。
Meson `libdir` 会动态检测（Debian multiarch、`lib64`、普通 `lib`），且在
修改系统文件之前会用发行版自己的 fprintd 验证 staged candidate 的 ABI。

常用模式：

```bash
./fingerprint/install.sh --build-only
./fingerprint/install.sh --no-install-deps
./fingerprint/install.sh --no-desktop-integration
```

回滚：

```bash
sudo /var/lib/gxfp51a0-local-install/uninstall.sh
```

Arch/CachyOS 也可以直接执行：

```bash
./fingerprint/install-arch.sh
```

安装器不会删除 enrollment，也不会删除已经验证的 PMK cache。rel42 升级
只清理 rel24–rel40 遗留的非敏感 timing 整数。

历史 Plasma 6.7.5 兼容包需要显式选择 `--legacy-plasma-patches`。
独立的 KDE 6.8.3 原生候选补丁不会随驱动自动安装。
桌面继续使用原生 fprintd/PAM 集成，QML v12 仍处于隔离状态。

### 可选的隐私保护 matcher 验证

Benjamin Allègre（Sigfrodr）在 Sigfrodr/libfprint-goodixtls 中发布了 tools/eval/fp_eval.py，作为 Milan-SPI 系列的本地统一评估工具。它使用互不重叠的 enrol/probe 划分，只输出 EER、FAR/FRR、分数分布和 d-prime 等聚合统计；原始指纹图像和模板始终留在测试者自己的机器上。该工具适合为 SIGFM 提供可用于 upstream 的多用户验证，但不是驱动的运行时依赖；release build 仍不包含生物特征 capture dump 功能。

## 各发行版安装说明

rel24–rel61 的旧测试记录保存在[技术历史](docs/history/)、[研究日志](docs/research-log.md)以及 Git 历史中，它们不是当前的安装步骤。当前 QA 安装器使用 QA63.3；rel71.30 曾是历史预览版，rel71.24 是更早的回退测试版本。

### Arch / CachyOS

从仓库根目录执行：

    ./fingerprint/install-arch.sh

安装器检查 GXFP51A0、构建 QA63.3 驱动、安装 libfprint-goodix51a0，并使用已有的原生 fprintd 服务及必要的 gpiochip 权限。不会新增预热服务、周期 keepalive 或外部 S3 恢复钩子。默认保留桌面包及 QML；历史 Plasma 6.7.5 集成需要显式选择 `--legacy-plasma-patches`。之后可使用桌面标准设置，或：

    # 请通过 KDE/GNOME 原生图形界面添加、删除和验证指纹。
    # 安装程序不启动命令行录入或验证。

驱动要求 20 次 enrollment 按压。每次轻微移动手指，让 80×64 小传感器覆盖不同区域。

### 可选的图形化指纹录入向导

安装包提供独立 GTK3/PyGObject 应用 `gxfp51a0-enroll`（在应用菜单搜索
**GXFP51A0 Guided Fingerprint Enrollment**，或运行 `gxfp51a0-enroll`）。
它仅使用标准 fprintd D-Bus：**KDE 系统设置 → 用户 → 指纹始终打开 KDE
原生界面，绝不会自动启动本向导**。

向导建议 20 个稍有变化的按压位置，只有驱动确认采集成功时才推进；
提示位置不是传感器测得的覆盖数据。它只列出**尚未注册的手指**，
不会删除或覆盖其他指纹。重新录入前先确认密码可用，使用 KDE/GNOME
原生设置**只删除需替换的手指**，再单独启动向导完成 20 次有效采集。
之后以该手指重复测试数次真实锁屏解锁。

验证时，驱动与**所有已注册的手指**比较并选择得分最高的候选，
而非只检测列表中的第一个；认证阈值固定为 7。
运行该可选向导需要 Python3、PyGObject、GTK3。
不会额外安装守护进程、修改 PAM 或导出指纹模板。

### 旧开发模板

当前磁盘格式为 driver template v4 / SIGFM v3。如果之前安装过本仓库的早期开发版本，可能需要一次性删除旧模板并重新 enrollment：

    # 如需删除旧指纹，请使用桌面图形界面，不要批量删除。

全新安装不需要此步骤。

### Debian / Ubuntu / Fedora / openSUSE / Alpine / 其他 Linux

可移植源码安装器会重建精确固定的 libfprint candidate，并将替换隔离在 `/usr/local`：

    ./fingerprint/install.sh

支持 Arch/CachyOS、Debian/Ubuntu、Fedora、openSUSE、Alpine 的构建依赖。Arch/CachyOS 委托给原生 pacman 包；其他系统先 stage candidate 并验证发行版 fprintd ABI，再通过 systemd drop-in 或 D-Bus activation wrapper 只让 fprintd 使用本地 libfprint，同时保存 rollback manifest。

回滚：

    sudo /var/lib/gxfp51a0-local-install/uninstall.sh

只验证构建而不安装：

    ./fingerprint/install.sh --build-only

## Matcher

生产 matcher 使用：

- 自适应背景减除；
- percentile normalization + unsharp；
- 两级 multi-scale FAST-9 keypoints；
- 非定向 BRIEF-256 descriptors；
- mutual-best cross-check + Lowe ratio filter；
- 200 次 rigid RANSAC，2 px inlier tolerance；
- 最小二乘 rigid refinement；
- 在 20 个 enrollment view 中取最佳分数。

驱动不会在失败后降低阈值、累加多个弱分数，也不会从失败/低置信验证中学习。`GXFP_MATCH_DIAGNOSTICS` 下的 pixel/ZNCC scorer 仅供研究，不参与认证决策。

## 贡献者验证

    make -C fingerprint verify

主要 release gate 包括：

    SOURCE_MANIFEST=PASS
    LIBFPRINT_BUILD=PASS
    GOODIX51A0_OBJECT_COMPILED=YES
    GOODIX51A0_FASTBRIEF_RANSAC_IN_LIBRARY=YES
    GOODIX51A0_IDENTIFY_PATH_IN_LIBRARY=YES
    RELEASE_BIOMETRIC_DUMP_HOOK=ABSENT
    SOFTWARE_BUILD_READY=YES
    ACTIVE_SENSOR_IO=NONE
    GPIO_WRITES=NONE
    MMIO_WRITES=NONE
    FIRMWARE_ACTIONS=NONE

验证 target 不执行主动传感器传输、GPIO/MMIO 写入或固件操作。普通用户不需要 `fingerprint/tools/` 下的维护诊断。

## 安全与隐私

请勿提交或发布：

- 指纹采集图像或 enrollment 模板；
- PMK/PSK/密钥材料或设备专用 fixture；
- Goodix/Huawei 专有二进制或固件；
- 序列号或私有机器标识。

已验证的 PMK cache 仍作为受保护的 runtime 状态保存在 `/var/lib/fprint/`。rel43 不持久化任何自适应 timing；升级时只删除旧版留下的非敏感 timing 整数。v4 fprintd 模板属于生物特征数据，应按敏感认证数据保护。驱动不会刷写传感器固件。

## 支持范围

已证明的目标是上述 GXFP51A0 / GF3658 / ST411 精确组合。即使 ACPI HID 相同，其他机器仍可能有不同的 GPIO 接线、固件或主板集成。

这是 reverse-engineered 的实验性生物识别软件。当前验证主要来自参考设备和同一用户的跨手指负样本，不等同于大规模跨人群生物识别认证。不要把指纹单独视为高保证级安全因素。

更多信息：

- [桌面原生集成](docs/native-desktop-integration.md)
- [provenance](PROVENANCE.md)
- [驱动源码](driver/goodix51a0/)
- [research log](docs/research-log.md)
- [当前 handoff](docs/rel71.74-production-20261028.md)

生产驱动子树使用 `LGPL-2.1-or-later`，具体以各文件 SPDX 标记和 [PROVENANCE.md](PROVENANCE.md) 为准。
