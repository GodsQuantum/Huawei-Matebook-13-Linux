# GPU & alimentation — NVIDIA MX250 à la demande

> **English: [README.md](README.md)** · **简体中文：[README.ZH-CN.md](README.ZH-CN.md)**

> **Chemin actuellement supporté sur la machine de référence MX250/Pascal — v3.2.** Le RTD3 PCIe documenté par NVIDIA exige Turing ou plus récent ; PRIME seul ne garantit donc pas une vraie extinction de cette MX250. Ce gestionnaire fournit le cycle PCI remove/rescan borné nécessaire au repos full Integrated tout en conservant PRIME Render Offload pour les applications gérées.

Cette section résout un problème précis des Huawei MateBook 13 équipés d'un iGPU Intel et d'une NVIDIA GeForce MX250 : **garder réellement le GPU dédié hors circuit au repos tout en lançant certaines applications sur NVIDIA, sans déconnexion ni redémarrage.**

## Pourquoi ne pas rester en Hybrid ?

Sur la configuration MateBook 13/MX250 validée, laisser la NVIDIA disponible en permanence réduit sensiblement l'autonomie même lorsqu'elle semble idle. L'état de repos visé est donc plus strict qu'un simple PRIME Hybrid :

```text
iGPU Intel : présent et utilisé par le bureau
MX250 :      retirée du bus PCI
NVIDIA :     modules déchargés
port PCIe :  suspendu lorsque le matériel le permet
```

Quand une application gérée démarre, le GPU est réénuméré à chaud, NVIDIA R580 est chargé, l'application reçoit les variables PRIME Render Offload et le compositeur reste sur Intel. À la fermeture de la dernière charge, les modules NVIDIA sont déchargés puis la MX250 est à nouveau retirée du PCI.

## Configuration validée

Validation de bout en bout sur :

- Huawei MateBook 13 avec Intel + NVIDIA GeForce MX250 ;
- MX250 PCI `10de:1d13` / GP108M (Pascal) ;
- KDE Plasma Wayland ;
- pilote propriétaire NVIDIA de branche R580.

Le script détecte dynamiquement les adresses PCI de l'Intel, de la MX250 et du root-port. Il refuse par défaut le matériel non-Huawei et exige toujours l'identifiant PCI de la MX250.

### Pilote requis : R580

NVIDIA 590 et les branches suivantes ont abandonné Pascal. Une MX250 doit rester sur la branche propriétaire legacy R580.

Le script connaît les familles de paquets suivantes :

- **Arch / CachyOS** — `nvidia-580xx-dkms` + `nvidia-580xx-utils` ;
- **Fedora** — RPM Fusion `akmod-nvidia-580xx` / `xorg-x11-drv-nvidia-580xx` si le dépôt est déjà activé ;
- **Debian / Ubuntu** — `nvidia-driver-580` lorsqu'il existe dans les dépôts activés.

Le script n'active jamais silencieusement un dépôt tiers.

### Ne pas empiler les gestionnaires GPU ou CPU

Ce gestionnaire contrôle le cycle PCI/modules de la MX250 tant qu'il est installé. N'effectuez pas en parallèle de changements de mode avec `optimus-manager`, EnvyControl, un bouton supergfxctl ou un autre outil qui charge/décharge/retire également la NVIDIA. Si supergfxctl est déjà présent, laissez-le en **Integrated** et ne changez pas de mode pendant une charge GPU on-demand.

Pour la politique CPU/plateforme, conservez un seul composant intégré au bureau comme `power-profiles-daemon` ; n'ajoutez pas TLP/auto-cpufreq uniquement pour ce script. GPU Control affiche le profil actif mais ne remplace pas la politique globale de l'utilisateur. Une application lourde peut utiliser séparément `powerprofilesctl launch` afin de maintenir `performance` uniquement pendant sa durée d'exécution.

Le tableau de bord et `doctor` affichent le nombre de maintiens actifs du profil natif (`POWER_PROFILE_HOLDS`) ; `status` indique également les applications et leurs motifs. `PERFORMANCE_WITHOUT_HOLD` n'est pas la preuve d'un jeu bloqué : le profil Performance peut avoir été choisi volontairement. Une requête indisponible est signalée comme inconnue, et non comme zéro.

Sous CachyOS, utilisez `game-performance` si nécessaire pour chaque jeu, pas pour le client Steam lui-même. L'[API native HoldProfile](https://power-profiles-daemon-3v1n0-b70231ec1c573ac1bbe38f86440a681ab59.pages.freedesktop.org/gdbus-org.freedesktop.UPower.PowerProfiles.html) libère le maintien à la déconnexion du client ou lors d'une libération explicite. Les autres maintiens et les choix ultérieurs de l'utilisateur doivent être respectés. Ne forcez pas la restauration d'un profil sauvegardé à la fermeture du jeu ou lors de l'arrêt du GPU. Voir le [guide CachyOS](https://wiki.cachyos.org/fr/configuration/gaming/) et le [signalement #217](https://github.com/CachyOS/CachyOS-Settings/issues/217). Un profil Performance sélectionné auparavant peut rester actif légitimement. GPU Control ne change jamais la politique CPU.

## Architecture

### Au repos / au boot

L'installation crée :

- un environnement de session Intel/Mesa par défaut (`DRI_PRIME`, filtre Vulkan et sélection GLVND GLX/EGL) pour empêcher les applications GUI ordinaires d'accrocher NVIDIA par simple énumération ;
- l'import automatique des launchers déclarant déjà `PrefersNonDefaultGPU=true` ou `X-KDE-RunOnDiscreteGpu=true` (client Steam exclu) ;
- une politique modprobe empêchant le chargement automatique de NVIDIA/nouveau ;
- un helper root minimal ;
- un service de boot qui décharge NVIDIA et retire la MX250 avant la session graphique lorsque possible ;
- un alias DRM stable pour l'Intel ;
- un drop-in systemd utilisateur pour verrouiller KWin sur Intel ;
- un timer de nettoyage pour les processus crashés ou qui survivent brièvement à leur launcher.

### Lancement d'une application gérée

`huawei-matebook-dgpu-run` prend un lease. Le premier lease :

1. lance un PCI rescan ;
2. retrouve dynamiquement `10de:1d13` ;
3. charge `nvidia`, `nvidia_modeset`, `nvidia_drm` et `nvidia_uvm` ;
4. vérifie qu'aucun compositeur/bureau n'a accroché NVIDIA ;
5. lance l'application avec PRIME Render Offload.

Plusieurs applications gérées peuvent partager la MX250 simultanément grâce aux leases.

### Fermeture

La MX250 n'est coupée que lorsqu'il ne reste :

- aucun lease valide ;
- aucun processus utilisant encore les devices/render nodes NVIDIA.

Le helper décharge alors les modules NVIDIA puis retire la fonction PCI. Si un processus sans rapport détient encore un device NVIDIA, l'arrêt échoue par sécurité : aucun processus n'est tué, aucun module en cours d'usage n'est forcé, et le timer retente le nettoyage plus tard.

## Installation

À lancer avec l'**utilisateur normal**, pas root :

```bash
chmod +x huawei-matebook-13-gpu-manager.sh
./huawei-matebook-13-gpu-manager.sh --lang fr install
```

Un redémarrage est attendu après la première installation afin d'appliquer proprement la politique de boot, le module NVIDIA correspondant au noyau démarré et l'environnement KWin.

L'installateur crée aussi `~/.local/bin/HUAWEI --gpu` (et `gpu-control` en minuscules). Sans argument, `HUAWEI --gpu` affiche un dashboard en lecture seule qui ne réveille pas la dGPU : état Intel/NVIDIA, runtime PCIe, profil d'alimentation actif, disponibilité NVIDIA pour le **noyau réellement démarré**, et liste exacte des applications autorisées à activer la MX250.

### Mise à niveau / réparation

Relancer `install` est idempotent et effectue également les mises à niveau. La v3.2 sait importer l’état v1/v2 pris en charge depuis les launchers existants, sauvegardes, Launch Options Steam et manifestes portables voisins. La migration utilise un snapshot avec rollback ; les anciens helpers ne sont supprimés qu’après validation du nouveau smoke-test GPU et retour en full Integrated.

Sur CachyOS/Arch utilisant réellement Limine, le gestionnaire appelle directement `limine-mkinitcpio` afin de reconstruire ensemble les initramfs et les entrées Limine. Les autres systèmes utilisent selon le cas `mkinitcpio`, `dracut` ou `update-initramfs`.

## Ajouter ou retirer des applications

Après installation, `HUAWEI --gpu` devient le point d'entrée normal :

```bash
HUAWEI --gpu                         # vue d'ensemble sans réveiller la MX250
HUAWEI --gpu add                     # sélection interactive d'une application
HUAWEI --gpu add DaVinciResolve.desktop
HUAWEI --gpu remove DaVinciResolve.desktop
HUAWEI --gpu list
```

Le script source reste directement utilisable et conserve son menu interactif lorsqu'il est lancé sans argument.

Le script crée un override `.desktop` utilisateur et préserve un éventuel launcher local préexistant. Il impose `DBusActivatable=false` sur les applications gérées afin que l'environnement de bureau exécute bien la ligne `Exec=` modifiée.

Depuis la v3, l’état utilisateur canonique est versionné dans le répertoire de configuration XDG (`~/.config/huawei-matebook-gpu-manager/state.json` par défaut), tandis que le script conserve un manifeste portable pour récupérer la sélection après réinstallation. `install` sert aussi de commande de mise à niveau/réparation : il détecte et importe les générations précédentes prises en charge, réconcilie l’installation de façon transactionnelle, valide le cycle MX250, puis seulement supprime l’ancienne infrastructure. Un schéma d’installation plus récent n’est jamais écrasé par une ancienne version du gestionnaire.

## Commande ponctuelle

```bash
./huawei-matebook-13-gpu-manager.sh run -- glxinfo -B
./huawei-matebook-13-gpu-manager.sh run -- blender
```

## Steam

Le client Steam doit rester sur Intel. Les jeux sélectionnés peuvent être enveloppés par le runner GPU :

```bash
HUAWEI --gpu steam-add 730
HUAWEI --gpu steam-remove 730
HUAWEI --gpu steam-all-on
```

`steam-all-on` vise les jeux installés mais exclut volontairement les composants de compatibilité Valve connus comme Proton et Steam Linux Runtime. Ces runtimes restent l'infrastructure du jeu et ne doivent pas devenir eux-mêmes des applications gérées par la dGPU.

Steam doit être complètement fermé lors de la modification de `localconfig.vdf`. Un backup horodaté est créé avant chaque modification et les Launch Options préexistantes sont restaurées au retrait.

L'édition directe du VDF étant plus fragile que les `.desktop`, le support Steam reste **expérimental**.

## Diagnostic et test

```bash
HUAWEI --gpu
HUAWEI --gpu status
HUAWEI --gpu doctor
HUAWEI --gpu test
```

Le dashboard et les diagnostics évitent volontairement `nvidia-smi`, qui n'est pas un bon probe d'idle lorsqu'on cherche à maintenir une dGPU agressivement hors tension. Ils distinguent également un bon état Intel-only d'un décalage noyau/DKMS où NVIDIA est installé pour un autre noyau mais indisponible dans celui qui tourne.

Au repos, la MX250 doit être absente. `HUAWEI --gpu test` utilise Vulkan comme test PRIME indépendant du serveur d'affichage (donc utilisable depuis Wayland/SSH) ; GLX n'est ajouté que si un display X/Xwayland authentifié est réellement joignable. Le test doit ensuite revenir à une dGPU absente, sans module ni utilisateur NVIDIA restant.

## Détail Plasma / KWin

Plasma Wayland moderne peut ouvrir automatiquement les nouveaux render nodes. Si KWin ouvre la MX250, les modules NVIDIA ne peuvent plus être déchargés.

Le script installe donc :

```text
KWIN_DRM_DEVICES=/dev/dri/huawei-matebook-intel
KWIN_RENDER_NODES=
```

Le second réglage est particulièrement pertinent avec le gestionnaire GPU de Plasma 6.7+. Le helper vérifie aussi le résultat à chaque hot-add et **échoue par sécurité** si le compositeur accroche NVIDIA.

## Autres environnements de bureau

Le cœur PCI/NVIDIA/PRIME n'est pas intrinsèquement spécifique à KDE, mais le comportement du compositeur l'est. Plasma Wayland constitue le chemin validé. Sur un autre desktop, le helper refuse le lancement s'il détecte un processus inattendu utilisant NVIDIA juste après l'activation.

## Désinstallation

```bash
./huawei-matebook-13-gpu-manager.sh --lang fr uninstall
```

Les launchers gérés sont restaurés, les services/helpers et le verrou KWin sont supprimés, mais les paquets NVIDIA restent installés. Redémarrer ensuite.

## Sécurité

Le script ne flashe aucun firmware, ne touche pas à la ROM GPU et ne modifie pas les tables ACPI. Les opérations privilégiées sont limitées au chargement/déchargement de modules, au rescan/remove PCI et à la configuration udev/systemd/sudoers nécessaire.

Si le bureau accroche la NVIDIA de manière inattendue, le helper refuse de lancer l'application au lieu de forcer le déchargement d'un GPU vivant.

## Rapports de test

Merci de fournir : révision MateBook si connue **sans numéro de série**, distro/kernel, desktop Wayland/X11, lignes `lspci -nn` Intel + MX250, sortie `status` et retour ou non à une MX250 absente après la dernière application.

Ne joignez pas de numéro de série DMI, UUID, chemins de dossier personnel ou dumps système sans rapport avec le problème.
