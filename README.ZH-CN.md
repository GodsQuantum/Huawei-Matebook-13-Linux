**安全公告（2026-11-19）**：一次深度 S3 睡眠恢复后，指纹与密码均无法解锁。可选的 KDE QML v12 已隔离，Pegasus 已恢复 Plasma 6.8.3 原版 QML。锁屏记住的认证方式已设为 `Regular`（密码），以避开 KDE 崩溃问题 #528285。`Fingerprint=false` 会在选择器中隐藏指纹方式，并行指纹认证仍可运行。用户确认在一次经内核证实的深度 S3 恢复后成功使用密码解锁。重复验证仍待完成。[事故报告](fingerprint/docs/real-hardware-certification.md)。

**可靠性修订（2026-11-19）**：QA63.2 防止部分触摸污染校准，并在已评分的尝试继续前等待确认手指离开。另有独立的 [KDE 6.8.3 原生候选补丁](fingerprint/integration/kscreenlocker-upstream-s3/README.md#plasma-683-native-readiness-candidate)，保留过早发出的认证请求，并可在超时后重启隐式指纹会话。驱动安装器不会替换 KDE。仍须重新进行真机 LOCK/S3 测试；旧 QA63 的结果不能认证本次修订。

**版本状态（2026-12-06）**：[QA63.3 / qa63-4](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.3-mainline) 是当前主分支 QA 源码版本，已在参考 MateBook 安装。两次真实锁屏解锁成功，第二次为首次触摸成功。默认 FDT 配置及生物识别保护不变；自定义校准仍属实验功能，默认禁用。[QA63.2 / qa63-3](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.2) 保留为回退参考。该版本的重复 LOCK/S3/S4、冷启动、未注册手指拒绝及密码回退仍待认证。rel71.74 为较早的稳定参考版，而非当前源码安装器。

<div align="center">

# Huawei MateBook 13 · Linux

**补齐 MateBook 13 在 Linux 下缺失的硬件支持。**

Goodix **GXFP51A0 / GF3658 ST411** 指纹驱动 · NVIDIA **MX250** 按需电源管理 · 面向 MateBook 13 **2020 / 2021**（`WRTB-WXX9`）

[![Quality](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/quality.yml/badge.svg)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/quality.yml)
[![Linux distro builds](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/fingerprint-portability.yml/badge.svg)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/fingerprint-portability.yml)
[![License](https://img.shields.io/badge/license-GPL--2.0%20%2B%20LGPL--2.1-3dd7cf)](LICENSES.md)
[![Linux](https://img.shields.io/badge/platform-Linux-0B1622)](docs/HARDWARE_SUPPORT_MATRIX.md)
[![Release](https://img.shields.io/badge/fingerprint-rel71.74%20REFERENCE-informational)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-rel71.74)

[**English**](README.md) · [**Français**](README.FR.md) · [**简体中文**](README.ZH-CN.md)

</div>

**维护人员与 AI 代理：** [项目结构](docs/PROJECT_MAP.md) · [维护规范](AGENTS.md) · [指纹驱动当前状态](fingerprint/docs/rel71.74-production-20261028.md)。QA63.3 为当前 QA 安装器驱动；rel71.74 为较早的稳定参考版。多次 S4 可靠性仍未认证。

**指纹可靠性警告（2026-10-27）：** rel71.69 现在标记为**实验性预览版本**。一次真实 S4 休眠恢复需要 38.69 秒才能完成传感器准备，且指纹登录未成功。之前个别 LOCK、S3、S4 成功案例不能证明可靠性。参见 [问题 #32](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/issues/32)，务必保留密码登录。

## 选择安装方式

**当前 `main` QA 安装器默认：QA63.3（2026-12-06）。** 3/3 次 LOCK 和 2/2 次 deep S3 首次触摸成功来自旧 QA63 的测试，不能认证本次修订。rel71.74 为历史发布版本，请始终保留密码登录。

**仅安装指纹驱动：** `./fingerprint/install.sh`（[独立源码包](fingerprint/DRIVER_ONLY.md)）。**完整 MateBook 13 配置（指纹 + MX250）：** `./install.sh`。**只读硬件检查：** `./install.sh --doctor-only`。

请以**普通桌面用户**身份运行安装程序，不要直接使用 root。KDE/GNOME 原生设置可管理已有指纹；另有独立的 [GXFP51A0 可选引导式录入程序](fingerprint/README.ZH-CN.md#可选的图形化指纹录入向导)（`gxfp51a0-enroll`），通过 fprintd 录入新手指。该程序**不会从 KDE 指纹设置中自动启动**。

## 一条命令

全新安装 Linux 或更换发行版后：

```bash
git clone https://github.com/GodsQuantum/huawei-matebook-13-linux.git
cd huawei-matebook-13-linux
./install.sh
```

请以普通桌面用户运行，不要直接使用 `sudo`。

在交互式终端中不带参数运行 `./install.sh` 时，脚本会先执行只读硬件审计，然后打开 **Whiptail** 菜单。界面会根据当前终端自动调整大小；按 `Esc`/Cancel 可直接退出且不做任何修改。**RECOMMENDED** 会检查原生系统组件，并只应用缺失/过期的仓库组件；**FINGERPRINT** 和 **GPU** 则严格只处理所选组件。

成功安装或更新后，会创建用户命令：

```bash
HUAWEI
```

`HUAWEI` 会打开同一个审计菜单；`HUAWEI --doctor-only` 等显式参数仍可用于脚本和自动化。

重复运行已经安装的相同指纹驱动版本 是安全的：安装器会保留当前 fprintd/TLS 会话，不会重新编译驱动或重启传感器。真正的驱动升级必须通过新的 `PREWARM_RESULT=READY` 语义 gate 后才报告成功。

仓库只补齐 Linux 尚未正确支持的硬件缺口；已经由 kernel / distro / desktop 正常支持的部分保持原生管理。

## 已验证参考硬件

Huawei MateBook 13 `WRTB-WXX9`：

- Intel Comet Lake-U UHD
- NVIDIA GeForce MX250 / GP108M `10de:1d13`
- Intel CNVi Wi-Fi + Bluetooth
- Intel HDA audio
- IMC Networks UVC camera `13d3:56c6`
- ELAN touchpad / touch / stylus
- 主线 `huawei_wmi`
- Goodix `GXFP51A0` / GF3658 ST411 指纹传感器

其它 Huawei 硬件版本不会被默认视为完全相同。

## 仓库管理范围

| 模块 | 状态 | 策略 |
| --- | --- | --- |
| **指纹** | **QA63.3 当前 QA 版本 · S4 尚未认证** | 仓库原生 libfprint/fprintd；阈值 7；rel71.30 增加连通式录入与保守的单视图 near-miss rescue |
| **MX250 电源** | **GPU Manager v3.2** | Intel 默认；空闲时 MX250 从 PCI 移除；需要时使用 R580 + PRIME |
| **Huawei hotkeys / Fn-lock / 电池接口** | **Linux mainline** | 使用 `huawei_wmi`，不重复安装驱动 |
| **Intel GPU / Wi-Fi / Bluetooth / camera / touch / stylus / audio** | **原生支持** | 只验证 |
| **CPU/平台电源策略** | **发行版负责** | 只保留一个策略服务 |
| **Firmware / BIOS** | **发行版/厂商负责** | 绝不自动刷写 |

## 指纹

**v12 历史试验（2026-11-18）**。独立的 `gxfp51a0-enroll` 向导重新录入了右手食指。
当时启用的可选 v12 补丁无需移动鼠标即可通过指纹解锁，六次食指采样中有五次达到固定阈值 7。
两次经内核证实的深度 S3 恢复后，均在重新放置手指后成功解锁。
S3 恢复后的首次触摸成功率、冷启动、待机耗电和多次 S4 仍待验证。
参见[硬件认证标准](fingerprint/docs/real-hardware-certification.md)和
[引导式录入](fingerprint/README.ZH-CN.md#可选的图形化指纹录入向导)。

**历史数据 — rel71.69（当前已非默认版本）**。在参考 MateBook 13 上，2026 年 10 月 27 日的普通锁屏、S4 休眠恢复及真实 S3 深度睡眠恢复均一次按指成功。S3 恢复后 5.153 秒完成传感器预热、8.218 秒完成认证，得分 15/7。通过 Linux 内核 SPI 跟踪确认 50 微秒 Chip Select 准备时间；保留密码登录、TLS 和固定阈值 7。其他设备、冷启动、多次 S3 和非录入手指测试仍需进一步验证。参见 [rel71.69 硬件记录](fingerprint/docs/rel71.69-hardware-final-20261027.md)。

- 参考机 warm FAST_READY 约 **82–83 ms**
- GPIO264 active-HIGH 短脉冲 recovery
- 无需 reboot / power-cycle 即恢复真实 TLS deep lock
- 手动 deep-S3 transport 已验证
- 固定阈值 **7**
- 不融合分数
- 保留与 v4 版指纹模板的兼容性

技术记录：[rel71.69 参考版](fingerprint/docs/rel71.69-hardware-final-20261027.md) · [rel71.30 历史版](fingerprint/docs/candidate-71.30.md)

在参考 MateBook 13 上又完成了负面测试：未录入手指的 2/3/4 分均被拒绝，已录入右手食指获得 16 分并成功解锁（阈值保持 7）。Ubuntu 可选择仅安装指纹驱动 `./fingerprint/install.sh`，或完整 HUAWEI/GPU 安装 `./install.sh`；必须匹配 `GXFP51A0` 与显卡 `10de:1d13`，Ubuntu 24.04/26.04 LTS 的源码编译 CI 全部通过（7/7 发行版矩阵），但 Ubuntu 真实指纹硬件、GPU 和 GUI/PAM 运行仍未验证。

指纹安装器支持 **Arch/CachyOS、Debian/Ubuntu、Fedora/RHEL-family、openSUSE、Alpine**。

## 为什么 MX250 需要仓库管理

MX250 属于 **Pascal**。NVIDIA 文档中的 PCIe RTD3 需要 **Turing 或更新架构**，因此普通 PRIME 无法保证 MX250 真正断电。

GPU Manager v3.2 会：

1. 普通 DRI/Vulkan/GLX/EGL 应用默认使用 Intel；
2. 空闲时让 MX250 从 PCI 消失；
3. dGPU 应用启动时 rescan 并加载 NVIDIA R580；
4. 使用标准 PRIME Render Offload；
5. NVIDIA 仍被使用时拒绝关卡；
6. 应用结束后卸载 NVIDIA 并只移除 MX250。

已经声明 `PrefersNonDefaultGPU=true` 或 `X-KDE-RunOnDiscreteGpu=true` 的应用会自动导入。Steam 客户端保持 Intel，游戏单独管理。

## Huawei 原生功能

当前 kernel 的 `huawei_wmi` 已支持 hotkeys、Fn-lock、电池充电阈值和 mic-mute LED，因此仓库不会再安装一份重复的 Huawei platform driver，也不会偷偷设置电池阈值。

## Doctor

```bash
./matebook13-doctor.sh
# 或
./install.sh --doctor-only
```

会检查 Huawei WMI、R580/MX250、电源管理冲突、deep sleep、指纹、摄像头、输入设备、Wi-Fi/Bluetooth、audio 与 fwupd 可见性。

## 架构 / 审计

- [一条命令 onboarding](docs/ONE_COMMAND_ONBOARDING.md)
- [硬件支持审计矩阵](docs/HARDWARE_SUPPORT_MATRIX.md)
- [指纹](fingerprint/README.ZH-CN.md)
- [GPU / 电源](gpu-power/README.ZH-CN.md)

## 安全

默认流程不会自动刷写 firmware，不会静默修改电池阈值，不会为了指纹固定/降级 kernel，也不会自动叠加多个 CPU 电源管理器。

## 命令快捷方式

同样的说明也可以在 `HUAWEI` Whiptail 菜单中的 **SHORTCUTS / HELP** 页面查看。

| 命令 | 作用 |
|---|---|
| `HUAWEI` | 打开先审计再操作的 MateBook 控制中心。 |
| `HUAWEI --doctor-only` | 仅执行只读硬件/软件审计。 |
| `HUAWEI --menu` | 强制打开交互式 Whiptail 菜单。 |
| `HUAWEI --no-fingerprint` | 执行 onboarding，但跳过指纹改动。 |
| `HUAWEI --no-gpu` | 执行 onboarding，但跳过 GPU Manager 改动。 |
| `HUAWEI --gpu-driver-preinstalled` | 要求发行版已提供 NVIDIA R580，脚本绝不安装驱动。 |
| `HUAWEI --gpu` | 显示 GPU Manager 总览。 |
| `HUAWEI --gpu menu` | 打开 GPU Manager 自己的交互式菜单。 |
| `HUAWEI --gpu overview` | 显式显示同一总览/仪表盘。 |
| `HUAWEI --gpu status` | 显示 MX250/NVIDIA/PCI/lease 的详细状态。 |
| `HUAWEI --gpu list` | 列出当前由 NVIDIA 策略管理的应用。 |
| `HUAWEI --gpu run -- COMMAND` | 仅本次启动使用 MX250，程序退出后自动释放。示例：`HUAWEI --gpu run -- handy`。 |
| `HUAWEI --gpu add App.desktop` | 让某个桌面应用今后正常启动时始终使用 MX250。示例：`HUAWEI --gpu add Handy.desktop`。 |
| `HUAWEI --gpu remove App.desktop` | 移除该永久 NVIDIA 包装，恢复默认/Intel 启动。 |
| `HUAWEI --gpu add` | 交互式选择一个桌面应用进行管理。 |
| `HUAWEI --gpu steam-add APPID` | 为一个 Steam 游戏启用按需 NVIDIA。 |
| `HUAWEI --gpu steam-remove APPID` | 移除该 Steam 游戏的按需 NVIDIA。 |
| `HUAWEI --gpu steam-all-on` | 为检测到的所有 Steam 游戏启用按需 NVIDIA。 |
| `HUAWEI --gpu steam-all-off` | 关闭 Steam 全局策略。 |
| `HUAWEI --gpu apply` | 重新应用已保存的 desktop/Steam 路由规则。 |
| `HUAWEI --gpu install / repair / upgrade` | 安装或事务式修复/升级 GPU Manager。 |
| `HUAWEI --gpu doctor` | 对 GPU Manager 做只读完整性审计。 |
| `HUAWEI --gpu test` | 可逆 MX250 测试：唤醒 → 加载 NVIDIA → 测试 → 释放。 |
| `HUAWEI --gpu uninstall` | 删除 GPU Manager 集成并恢复保存的 desktop 状态。 |
| `HUAWEI --gpu --lang en|fr|zh COMMAND` | 选择 GPU Manager CLI/菜单语言。 |

GPU Manager 不会猜测哪些应用“看起来很吃 GPU”。安装/修复时，它只会自动导入明确通过 `PrefersNonDefaultGPU=true` 或 `X-KDE-RunOnDiscreteGpu=true` 请求独显的 `.desktop`。其他应用默认继续使用 Intel。偶尔需要 NVIDIA 时使用 `HUAWEI --gpu run -- app`；如果希望某应用以后每次正常启动都使用 NVIDIA，则使用 `HUAWEI --gpu add App.desktop`。

对于 Handy，建议让自启动继续使用 Intel；只有明确需要 MX250 时再运行 `HUAWEI --gpu run -- handy`。

## 许可证

仓库根目录为 GPL-2.0-only；fingerprint 驱动文件保留各自 SPDX 许可证。
