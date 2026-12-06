**Current GitHub `main` installable QA driver: QA63.3 (2026-12-06).**
The Arch package uses `libfprint-goodix51a0 1.94.100.goodix51a0.qa63-4`;
the portable installer uses `rel71.74-qa63.3`. This revision protects warm
calibration against partial contact and preserves the active attempt while
waiting for a confirmed lift. The earlier QA63's 3/3 LOCK and 2/2 true deep-S3
first-placement successes do not certify this changed source. Fresh physical
checks remain required, including unknown fingers, S4, BOOT and REBOOT.
No extra daemon or sleep hook; enrollment and password fallback remain intact.

**Tagged stable reference release rel71.74 (2026-10-28)** supersedes rel71.69. The [QA63.3 installable QA source prerelease](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.3-mainline) is newer than this stable reference. [QA63.2](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.2) remains available for rollback; the earlier QA63.3 field-test tag remains build-only. The mainline QA profile is not fully hardware certified. Repeatable S4 is not yet certified; retain passwords and rollback packages. [Release evidence](docs/rel71.74-production-20261028.md).

**Historical rel71.69 fingerprint reliability warning (2026-10-27):** rel71.69 is now an **experimental prerelease**. An S4 hibernation resume on the reference machine required 38.69 s to prepare the sensor, and biometric login was unavailable. Previous isolated successful LOCK/S3/S4 trials do not certify reliable sleep, boot or first-touch login. See [confirmed issue #32](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/issues/32). Preserve password fallback; avoid depending on fingerprint alone.

# GXFP51A0 / GF3658 ST411 — standalone fingerprint driver

This is the **driver-only** distribution, with no Huawei GPU Manager or HUAWEI control center. The **current source checkout** includes an optional standalone GTK3 guided wizard (not integrated into KDE/GNOME System Settings); the older rel71.74 release assets predate this new application.

**Historical default rel71.69 (2026-10-27), now superseded.** The reference MateBook 13/GXFP51A0 has demonstrated three operator-attested first-touch authentications across LOCK, S4 hibernation resume and genuine S3. Real S3 wake-to-positive was 8.218 s with score 15/7. The Linux SPI CS→first-clock timing fix is confirmed by kernel SPI tracepoints. The native fprintd/PAM integration preserves password access, biometric threshold 7, encrypted TLS records and existing enrollment. More cycles and multi-machine validation remain open. See [hardware evidence](docs/rel71.69-hardware-final-20261027.md) and [Hall of Fame](docs/HALL_OF_FAME.md).

## Supported hardware and limitations

- ACPI device ID: `GXFP51A0`, Goodix GF3658 / ST411, chip `0x2504`.
- Reference firmware: `GF_ST411SEC_APP_14115`, image 80 × 64.
- Other Goodix and Huawei revisions are **not** automatically supported.
- The native libfprint driver uses standard fprintd (D-Bus) and the desktop's existing fingerprint PAM integration.
- Arch/CachyOS binary is x86_64-specific. Linux source building targets Arch, Debian/Ubuntu, Fedora, openSUSE and Alpine, but hardware/runtime checks on those distros need community validation.
- No firmware flashing, no GPIO112 writes, no global PAM override, no biometric capture export.
- **Ubuntu installation uses this SOURCE archive, not the Arch .pkg.tar.zst binary.** In Ubuntu 24.04/26.04, the script selects `apt-get`, builds pinned libfprint 1.94.100 under an isolated `/usr/local` scope, and performs a staged ABI check against the Ubuntu `fprintd` executable before installation. Installation still requires working SPI/ACPI and an intact distribution PAM/GNOME/KDE environment; Ubuntu sensor/runtime success has **not** been measured on a real Ubuntu laptop.
- **Full Huawei/GPU installer is separate** (the complete repository's `./install.sh`): it requires Huawei DMI, the actual MX250 PCI ID `10de:1d13` for dGPU setup, systemd and a working proprietary NVIDIA R580 kernel module for the running kernel. Ubuntu 24.04 and 26.04 provide `nvidia-driver-580` packages, but available repository components, Secure Boot/DKMS and PRIME operation must be checked per machine. The driver-only archive does not include that installer.

## Option A — GitHub driver-only source archive (all supported distros)

Download [`gxfp51a0-driver-only-rel71.74.tar.gz`](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/download/matebook13-rel71.74/gxfp51a0-driver-only-rel71.74.tar.gz) from the **rel71.74** release, then extract it. This older archive does not include the guided wizard from the current checkout. Its top-level directory contains **only** `fingerprint/` and no MateBook-specific GPU/application manager.

From the extracted archive root:

```bash
./fingerprint/install.sh
```

Run as your normal user; install requires `sudo` for system integration. The installer validates the GXFP51A0 ACPI device ID before making a normal installation. Arch/CachyOS builds the native pacman package; the portable installer uses an isolated `/usr/local` libfprint and distro fprintd integration.

You can alternatively clone the full repo and execute `./fingerprint/install.sh` without running the main `./install.sh` HUAWEI manager.

## Option B — Arch/CachyOS precompiled driver

Download the [rel71.74 Arch package](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/download/matebook13-rel71.74/libfprint-goodix51a0-1.94.100.goodix51a0-71.74-x86_64.pkg.tar.zst). This is NOT the newer QA63.3 package. Compare its SHA-256 with the release notes and install via `sudo pacman -U` after reviewing package contents and conflicts. This replaces the distro `libfprint` package with the reviewed driver package; do not force package conflicts. The package includes native libfprint/fprintd resident configuration; no extra prewarm helper or sleep service.

## Fingerprints — native GUI or optional guided wizard

**The installer never enrolls or deletes fingers.** Native KDE/GNOME
settings remain the default. The optional packaged gxfp51a0-enroll wizard
is an alternative fprintd graphical client for new fingers only, never an
installer hook or a destructive fingerprint manager. Open your distribution's graphical settings:

- **KDE Plasma:** System Settings → Users → Configure Fingerprint Authentication.
- **GNOME:** Settings → System → Users → Fingerprint Login (wording may vary).

Remove an existing print **only when deliberately re-enrolling that finger**; leave others intact. The native driver forms a connected 20-accepted-view enrollment and will request a replacement placement if the image is disconnected. The D-Bus `num-enroll-stages` value may be 21 because fprintd adds an internal identification stage.

Use native lock-screen verification. Password login remains available.

## Community test report

File new hardware reports under the existing [hardware issue](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/issues/32) or another appropriately scoped GitHub issue. A useful **privacy-safe** report includes:

1. Device manufacturer/model/year, ACPI HID, sensor model, firmware version if known.
2. Distribution, kernel, fprintd and package versions.
3. Whether GUI enrollment completed, rough number of rejected placements, and first-placement unlock successes out of 10.
4. Whether other fingers are correctly rejected; latency and any GET_IMAGE/FDT errors.
5. Cold boot and deep-S3 resume observations, if tested.

**Never post fingerprint templates, PMKs, Windows firmware blobs, complete biometric dumps, passwords, or unique per-device key material.**

See [rel71.69 hardware proof](docs/rel71.69-hardware-final-20261027.md), the [Hall of Fame](docs/HALL_OF_FAME.md) and [historical rollback instructions](docs/validated-checkpoint-71.24.md).

---

## Français — installation rapide

Le sous-ensemble **`fingerprint/` du dépôt actuel** contient le pilote, son installateur et l'assistant graphique **facultatif** `gxfp51a0-enroll`, mais pas les outils GPU ni le gestionnaire HUAWEI. L'archive historique rel71.74 ne contient pas cet assistant. Depuis la racine extraite, lancer `./fingerprint/install.sh`. KDE/GNOME gère les empreintes existantes ; l'assistant guidé, lancé **séparément** depuis le menu des applications, peut enregistrer un nouveau doigt via fprintd. Il ne remplace pas l'interface KDE et ne démarre jamais automatiquement.

Historique : rel71.69 a connu des réussites isolées LOCK, S4 et S3 sur Pegasus (seuil 7 inchangé). Le S3 naturel a permis une authentification en 8,218 s depuis le réveil. Vérifier séparément les autres machines, les boots à froid, les cycles répétés et les doigts inconnus. Conserver les paquets de retour arrière vérifiés. Publier les retours avec configuration et statistiques agrégées, jamais avec des empreintes ou secrets.

## Optional desktop-independent guided enrollment

gxfp51a0-enroll is a GTK3 UI using native fprintd D-Bus Claim,
EnrollStart, EnrollStatus, EnrollStop and Release. It advances only on
accepted scans, suggests 20 gradually varied poses and preserves all existing
prints. No PAM, libfprint, or KDE modifications and no automatic enrollment.
