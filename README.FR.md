**Sécurité — 19 novembre 2026.** Après un blocage du déverrouillage par empreinte et par mot de passe au réveil d’une veille S3 profonde, le QML KDE v12 facultatif est en quarantaine et Pegasus utilise le QML officiel de Plasma 6.8.3. KDE mémorise `Regular` (mot de passe) pour éviter le plantage #528285. `Fingerprint=false` masque la méthode par empreinte dans le sélecteur. L’authentification par empreinte peut encore tourner en parallèle. L’utilisateur a confirmé un déverrouillage par mot de passe après un réveil S3 profond confirmé par le noyau. La répétabilité reste à vérifier. [Rapport d’incident](fingerprint/docs/real-hardware-certification.md).

**Corrections de fiabilité — 19 novembre 2026.** QA63.2 protège la calibration en cas de contact partiel et attend un retrait confirmé avant de poursuivre une tentative déjà scorée. Un [candidat KDE 6.8.3 natif distinct](fingerprint/integration/kscreenlocker-upstream-s3/README.md#plasma-683-native-readiness-candidate) conserve les demandes d’authentification arrivées trop tôt et peut reprendre la conversation d’empreinte implicite après expiration. L’installateur du pilote ne remplace pas KDE. De nouveaux essais physiques LOCK/S3 restent nécessaires ; les résultats historiques QA63 ne certifient pas cette révision.

**État des versions (6 décembre 2026) :** [QA63.3 / qa63-4](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.3-mainline) est la version QA actuelle de main et celle installée sur le MateBook de référence. Deux déverrouillages réels réussis, dont le second dès la première pose. Le profil FDT par défaut et les protections biométriques restent inchangés ; la calibration personnalisée est expérimentale et désactivée par défaut. [QA63.2 / qa63-3](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-qa63.2) reste une référence de retour arrière. La répétabilité LOCK/S3/S4, le démarrage à froid, le rejet d'un doigt inconnu et le secours par mot de passe restent à certifier pour cette version. rel71.74 reste l'ancienne référence stable, distincte de l'installateur source actuel.

<div align="center">

# Huawei MateBook 13 · Linux

**Rendre au MateBook 13 les fonctions matérielles qui lui manquent sous Linux.**

Pilote d’empreintes Goodix **GXFP51A0 / GF3658 ST411** · **MX250** à la demande · prise en charge du MateBook 13 **2020 / 2021** (`WRTB-WXX9`)

[![Quality](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/quality.yml/badge.svg)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/quality.yml)
[![Linux distro builds](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/fingerprint-portability.yml/badge.svg)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/actions/workflows/fingerprint-portability.yml)
[![License](https://img.shields.io/badge/license-GPL--2.0%20%2B%20LGPL--2.1-3dd7cf)](LICENSES.md)
[![Linux](https://img.shields.io/badge/platform-Linux-0B1622)](docs/HARDWARE_SUPPORT_MATRIX.md)
[![Release](https://img.shields.io/badge/fingerprint-rel71.74%20REFERENCE-informational)](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/releases/tag/matebook13-rel71.74)

[**English**](README.md) · [**Français**](README.FR.md) · [**简体中文**](README.ZH-CN.md)

</div>

**Maintenance et agents IA :** [plan du dépôt](docs/PROJECT_MAP.md) · [règles du projet](AGENTS.md) · [état du pilote biométrique](fingerprint/docs/rel71.74-production-20261028.md). QA63.3 est le pilote QA actuel des installateurs ; rel71.74 reste l’ancienne référence stable. Les essais répétés S4 restent ouverts.

**Avertissement biométrie (27/10/2026) :** rel71.69 est une **préversion expérimentale**. Après une hibernation S4 réelle, le capteur a mis 38,69 s à se préparer et le déverrouillage biométrique a échoué. Les réussites ponctuelles en LOCK/S3/S4 ne démontrent pas la fiabilité. Voir [incident confirmé #32](https://github.com/GodsQuantum/Huawei-Matebook-13-Linux/issues/32). Conserver le mot de passe.

## Choisir son installation

**Version QA sélectionnée par les installateurs de `main` : QA63.3 (6 décembre 2026).** Les 3/3 LOCK et 2/2 S3 en une pose ont été mesurés avec l'ancienne QA63 et ne certifient pas cette révision. La release rel71.74 est historique ; conserver l'accès par mot de passe.

**Pilote d’empreintes seul :** `./fingerprint/install.sh` ([archive autonome](fingerprint/DRIVER_ONLY.md)). **Configuration complète (empreintes + MX250) :** `./install.sh`. **Vérification du matériel sans modification :** `./install.sh --doctor-only`.

Lancez les installateurs comme **utilisateur normal**, pas en root. KDE/GNOME gère les empreintes existantes ; l'[assistant guidé GXFP51A0](fingerprint/README.FR.md#enrôlement-guidé-facultatif-toutes-distributions-linux) (`gxfp51a0-enroll`) enregistre un nouveau doigt via fprintd. Cette application est indépendante : elle **ne s'ouvre pas** depuis les paramètres d'empreintes KDE.

## Une seule commande

Après une réinstallation ou un changement de distribution :

```bash
git clone https://github.com/GodsQuantum/huawei-matebook-13-linux.git
cd huawei-matebook-13-linux
./install.sh
```

À lancer avec l'utilisateur normal du bureau, **pas avec sudo**.

Sans argument dans un terminal interactif, `./install.sh` commence par un audit matériel en lecture seule puis ouvre un menu **Whiptail**. L’interface s’adapte automatiquement à la taille du terminal ; `Esc`/Annuler quitte sans modification. **RECOMMENDED** vérifie les composants natifs et n’applique que les composants du dépôt manquants/obsolètes, tandis que **FINGERPRINT** et **GPU** restent strictement limités au composant choisi.

Après une installation/mise à jour réussie, le dépôt installe le raccourci utilisateur :

```bash
HUAWEI
```

`HUAWEI` ouvre le même menu audité. Les options explicites comme `HUAWEI --doctor-only` restent disponibles pour les scripts.

La réexécution de la release fingerprint exactement installée est sûre : l’installeur conserve la session fprintd/TLS active au lieu de recompiler le pilote ou de redémarrer le capteur. Une vraie mise à jour du pilote doit obtenir un nouveau `PREWARM_RESULT=READY` avant que l'installation soit déclarée réussie.

Le dépôt ne corrige que les manques matériels que Linux ne gère pas correctement ; tout ce qui est déjà natif reste géré par le kernel, la distribution et le bureau.

## Matériel de référence validé

Huawei MateBook 13 `WRTB-WXX9` :

- Intel UHD Comet Lake-U
- NVIDIA GeForce MX250 / GP108M `10de:1d13`
- Wi-Fi + Bluetooth Intel CNVi
- audio Intel HDA
- caméra UVC IMC Networks `13d3:56c6`
- touchpad / touch / stylet ELAN
- `huawei_wmi` mainline
- capteur Goodix `GXFP51A0` / GF3658 ST411

Les autres révisions Huawei ne sont jamais supposées identiques.

## Ce que gère le dépôt

| Domaine | État | Politique |
| --- | --- | --- |
| **Fingerprint** | **QA63.3 actuelle · fiabilité S4 non certifiée** | libfprint/fprintd natif ; seuil 7 ; rel71.30 ajoute un enrôlement à captures cohérentes et une récupération prudente des correspondances limites |
| **Énergie MX250** | **GPU Manager v3.2** | Session Intel par défaut ; MX250 retirée du PCI au repos ; R580 + PRIME pour les applis dGPU |
| **Hotkeys / Fn-lock / batterie Huawei** | **Linux mainline** | Utiliser `huawei_wmi`, ne pas le dupliquer |
| **Intel GPU / Wi-Fi / Bluetooth / caméra / touch / stylet / audio** | **Natifs** | Vérifier uniquement |
| **Profils CPU/plateforme** | **Distribution** | Un seul fournisseur, pas d'empilement |
| **Firmware / BIOS** | **Distribution/fabricant** | Jamais flashé automatiquement |

## Fingerprint

**Essais historiques avec v12 (18 novembre 2026).** L’assistant
`gxfp51a0-enroll` a réenregistré l’index droit. Plusieurs déverrouillages
par empreinte sans déplacement de la souris ont réussi avec le correctif
facultatif v12, actif à l’époque. Cinq poses de l’index sur six ont atteint
le seuil fixe de 7. Après deux réveils S3 profonds confirmés par le noyau,
le déverrouillage par empreinte a réussi après repositionnement. La première
pose après S3, le démarrage à froid, la consommation en veille et les cycles
S4 répétés restent à vérifier. Voir les
[critères matériels](fingerprint/docs/real-hardware-certification.md)
et [l’assistant guidé](fingerprint/README.FR.md#enrôlement-guidé-facultatif-toutes-distributions-linux).

**Historique — rel71.69, désormais remplacée par QA63.3.** Sur le MateBook 13 de référence, trois authentifications ont réussi à la première pose (LOCK, retour d’hibernation S4, sortie de veille S3 naturelle du 27 octobre 2026). Le vrai S3 a préchauffé le capteur en 5,153 s et déverrouillé en 8,218 s depuis le réveil, score 15/7. La temporisation SPI Chip Select de 50 µs est vérifiée par traçage noyau ; TLS/FDT, mot de passe et seuil 7 restent intacts. D'autres tests S3, démarrage à froid, reboot et doigt inconnu restent nécessaires pour une certification étendue. Voir [mesures rel71.69](fingerprint/docs/rel71.69-hardware-final-20261027.md) et [Hall of Fame](fingerprint/docs/HALL_OF_FAME.md).

- FAST_READY warm ~**82–83 ms** sur la machine de référence ;
- recovery GPIO264 par pulse court actif-HIGH ;
- récupération d'un vrai deep lock TLS sans reboot/power-cycle ;
- deep-S3 manuel validé côté transport ;
- seuil fixe **7** ;
- aucune fusion de scores ;
- empreintes au format v4 conservées.

Documentation : [rel71.69 référence](fingerprint/docs/rel71.69-hardware-final-20261027.md) · [rel71.30 historique](fingerprint/docs/candidate-71.30.md)

**Ubuntu :** les installateurs prévoient le pilote seul (`./fingerprint/install.sh`) ou l'ensemble HUAWEI/GPU (`./install.sh` après `./install.sh --doctor-only`). Il faut le capteur exact `GXFP51A0` ; la gestion du GPU nécessite une MX250 `10de:1d13` et NVIDIA R580 adapté au noyau. La compilation du pilote en CI est désormais **validée sur Ubuntu 24.04 et 26.04 LTS** (matrice complète : 7/7). Les essais réels du capteur sous Ubuntu, Secure Boot/DKMS, GPU MX250 et l'intégration PAM graphique restent à vérifier.

Installation du pilote seul, sans GPU Manager/HUAWEI (voir [guide autonome](fingerprint/DRIVER_ONLY.md)) :

```bash
./fingerprint/install.sh
```

Distributions prises en charge par l’installateur d’empreintes : **Arch/CachyOS, Debian/Ubuntu, Fedora/RHEL-family, openSUSE et Alpine**.

## Pourquoi la MX250 nécessite un gestionnaire

La MX250 est **Pascal**. Le RTD3 PCIe documenté par NVIDIA exige **Turing ou plus récent** ; PRIME seul ne garantit donc pas une vraie extinction de cette carte.

GPU Manager v3.2 :

1. garde les applications DRI/Vulkan/GLX/EGL ordinaires sur Intel ;
2. retire la MX250 du PCI lorsqu'elle est inactive ;
3. la rescane et charge NVIDIA R580 pour une application dGPU ;
4. utilise PRIME Render Offload ;
5. refuse toute extinction tant qu'un processus utilise NVIDIA ;
6. décharge NVIDIA puis retire uniquement la MX250.

Les applications déclarant déjà `PrefersNonDefaultGPU=true` ou `X-KDE-RunOnDiscreteGpu=true` sont importées automatiquement. Le client Steam reste sur Intel ; les jeux se gèrent séparément.

Pour une application dont les métadonnées sont incorrectes :

```bash
HUAWEI --gpu add
HUAWEI --gpu list
HUAWEI --gpu doctor
```

## Fonctions Huawei natives

Le `huawei_wmi` actuel du kernel couvre déjà hotkeys, Fn-lock, contrôle de charge batterie et LED mic-mute. Le dépôt ne fournit donc aucun driver Huawei redondant et ne choisit jamais silencieusement les seuils de charge.

## Doctor matériel

```bash
./matebook13-doctor.sh
# ou
./install.sh --doctor-only
```

Il vérifie modèle, Huawei WMI, R580/MX250, conflits de gestionnaires d'énergie, deep sleep, fingerprint, caméra, entrées, Wi-Fi/Bluetooth, audio et visibilité de fwupd.

## Architecture / audit

- [Onboarding en une commande](docs/ONE_COMMAND_ONBOARDING.md)
- [Matrice de support auditée](docs/HARDWARE_SUPPORT_MATRIX.md)
- [Fingerprint](fingerprint/README.FR.md)
- [GPU / alimentation](gpu-power/README.FR.md)

## Sécurité

Aucun flash automatique, aucun seuil batterie imposé, aucun kernel pin/downgrade pour le fingerprint, aucun empilement automatique de TLP/tuned/auto-cpufreq/power-profiles-daemon.

## Raccourcis de commande

Les mêmes commandes sont accessibles directement dans le menu Whiptail `HUAWEI`, rubrique **SHORTCUTS / AIDE**.

| Commande | Utilité |
|---|---|
| `HUAWEI` | Ouvre le centre de contrôle MateBook avec audit préalable. |
| `HUAWEI --doctor-only` | Lance uniquement l’audit matériel/logiciel en lecture seule. |
| `HUAWEI --menu` | Force l’ouverture du menu Whiptail interactif. |
| `HUAWEI --no-fingerprint` | Lance l’onboarding sans modifier le fingerprint. |
| `HUAWEI --no-gpu` | Lance l’onboarding sans modifier GPU Manager. |
| `HUAWEI --gpu-driver-preinstalled` | Exige un pilote NVIDIA R580 fourni par la distro et n’en installe jamais. |
| `HUAWEI --gpu` | Affiche la vue d’ensemble du GPU Manager. |
| `HUAWEI --gpu menu` | Ouvre le menu interactif propre à GPU Manager. |
| `HUAWEI --gpu overview` | Alias explicite de la vue d’ensemble. |
| `HUAWEI --gpu status` | Affiche l’état détaillé MX250/NVIDIA/PCI/leases. |
| `HUAWEI --gpu list` | Liste les applications actuellement gérées pour NVIDIA. |
| `HUAWEI --gpu run -- COMMANDE` | Utilise la MX250 pour ce lancement uniquement, puis la libère. Exemple : `HUAWEI --gpu run -- handy`. |
| `HUAWEI --gpu add App.desktop` | Force une application graphique donnée à utiliser la MX250 à chaque lancement normal. Exemple : `HUAWEI --gpu add Handy.desktop`. |
| `HUAWEI --gpu remove App.desktop` | Retire ce wrapper NVIDIA permanent et restaure le lancement normal/Intel. |
| `HUAWEI --gpu add` | Permet de choisir interactivement une application graphique. |
| `HUAWEI --gpu steam-add APPID` | Active NVIDIA à la demande pour un jeu Steam. |
| `HUAWEI --gpu steam-remove APPID` | Retire NVIDIA à la demande pour ce jeu Steam. |
| `HUAWEI --gpu steam-all-on` | Active NVIDIA à la demande pour tous les jeux Steam détectés. |
| `HUAWEI --gpu steam-all-off` | Désactive cette politique globale Steam. |
| `HUAWEI --gpu apply` | Réapplique toutes les règles desktop/Steam sauvegardées. |
| `HUAWEI --gpu install / repair / upgrade` | Installe ou répare/met à jour transactionnellement GPU Manager. |
| `HUAWEI --gpu doctor` | Audit en lecture seule de l’intégrité/configuration GPU Manager. |
| `HUAWEI --gpu test` | Smoke-test réversible : réveil MX250 → NVIDIA → test → extinction. |
| `HUAWEI --gpu uninstall` | Désinstalle l’intégration GPU Manager et restaure les états desktop sauvegardés. |
| `HUAWEI --gpu --lang en|fr|zh COMMANDE` | Choisit la langue CLI/menu de GPU Manager. |

GPU Manager ne cherche volontairement pas à « deviner » quelles applications seraient gourmandes. À l’installation/réparation, il peut importer les fichiers `.desktop` qui demandent explicitement le GPU discret avec `PrefersNonDefaultGPU=true` ou `X-KDE-RunOnDiscreteGpu=true`. Les autres applications restent sur Intel par défaut. Utilisez `HUAWEI --gpu run -- app` pour un usage NVIDIA ponctuel, ou `HUAWEI --gpu add App.desktop` pour rendre ce choix permanent pour cette application.

Pour Handy, la configuration recommandée est de laisser l’autostart sur Intel et d’utiliser `HUAWEI --gpu run -- handy` uniquement lorsque la MX250 est réellement souhaitée.

## Licence

GPL-2.0-only à la racine ; les fichiers du pilote fingerprint conservent leurs licences SPDX.
