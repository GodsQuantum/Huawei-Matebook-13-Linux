#!/usr/bin/env python3
import json
import os
import re
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "gpu-power" / "huawei-matebook-13-gpu-manager.sh"


def bash(code: str, env=None, check=False):
    e = os.environ.copy()
    if env:
        e.update(env)
    p = subprocess.run(["bash", "-c", code], text=True, capture_output=True, env=e)
    if check and p.returncode:
        raise AssertionError(f"bash failed rc={p.returncode}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")
    return p


def test_env(td: Path):
    home = td / "home"
    config = td / "config"
    state = td / "state"
    local_apps = td / "apps"
    sys_pci = td / "sys" / "bus" / "pci" / "devices"
    dmi = td / "sys" / "class" / "dmi" / "id"
    scripts = td / "scripts"
    desktop_scan = td / "desktop-scan"
    for p in (home, config, state, local_apps, sys_pci, dmi, scripts, desktop_scan):
        p.mkdir(parents=True, exist_ok=True)
    return {
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(config),
        "XDG_STATE_HOME": str(state),
        "HUAWEI_GPU_TEST_MODE": "1",
        "HUAWEI_GPU_LIB_ONLY": "1",
        "HUAWEI_GPU_LOCAL_APPS": str(local_apps),
        "HUAWEI_GPU_SYSFS_PCI_DEVICES": str(sys_pci),
        "HUAWEI_GPU_DMI_ROOT": str(dmi),
        "HUAWEI_GPU_SCAN_DIRS": str(scripts),
        "HUAWEI_GPU_DESKTOP_SCAN_DIRS": str(desktop_scan),
        "HUAWEI_GPU_USER_BIN": str(td / "user-bin"),
        "HUAWEI_GPU_SYSTEM_CONFIG": str(td / "etc" / "huawei.conf"),
        "HUAWEI_GPU_LEGACY_V1_RUNNER": str(td / "usr" / "local" / "bin" / "legacy-dgpu-run"),
        "HUAWEI_GPU_LEGACY_V1_POWER": str(td / "usr" / "local" / "sbin" / "legacy-dgpu-power"),
        "HUAWEI_GPU_LEGACY_V1_SUDOERS": str(td / "etc" / "sudoers.d" / "legacy-dgpu"),
    }


class ManagerV3Tests(unittest.TestCase):
    def source_cmd(self, body=""):
        return f'source "{SCRIPT}"\n{body}'

    def test_00_library_mode_and_version_contract(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd('printf "%s|%s|%s\\n" "$VERSION" "$STATE_SCHEMA" "$INSTALL_SCHEMA"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), "3.2.2|3|4")

    def test_01_state_round_trip(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            code = self.source_cmd(textwrap.dedent(r'''
                MANAGED_DESKTOP_APPS=("DaVinciResolve.desktop" "blender.desktop")
                MANAGED_STEAM_APPS=("730" "1234")
                STEAM_ALL=1
                save_user_state
                MANAGED_DESKTOP_APPS=(); MANAGED_STEAM_APPS=(); STEAM_ALL=0
                load_user_state
                printf 'D=%s\n' "${MANAGED_DESKTOP_APPS[*]}"
                printf 'S=%s\n' "${MANAGED_STEAM_APPS[*]}"
                printf 'A=%s\n' "$STEAM_ALL"
            '''))
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("D=DaVinciResolve.desktop blender.desktop", p.stdout)
            self.assertIn("S=730 1234", p.stdout)
            self.assertIn("A=1", p.stdout)
            state = Path(env["XDG_CONFIG_HOME"]) / "huawei-matebook-gpu-manager" / "state.json"
            obj = json.loads(state.read_text())
            self.assertEqual(obj["state_schema"], 3)

    def test_02_migrate_schema_1_and_2_to_3(self):
        for schema, payload in [
            (1, {"state_schema": 1, "desktop_apps": ["A.desktop"], "steam_apps": ["42"], "steam_all": True}),
            (2, {"state_schema": 2, "managed_desktop_apps": ["B.desktop"], "managed_steam_apps": ["84"], "steam_all": False}),
        ]:
            with self.subTest(schema=schema), tempfile.TemporaryDirectory() as d:
                env = test_env(Path(d))
                state = Path(env["XDG_CONFIG_HOME"]) / "huawei-matebook-gpu-manager" / "state.json"
                state.parent.mkdir(parents=True, exist_ok=True)
                state.write_text(json.dumps(payload))
                p = bash(self.source_cmd('migrate_state_file; load_user_state; printf "%s|%s|%s\\n" "${MANAGED_DESKTOP_APPS[*]}" "${MANAGED_STEAM_APPS[*]}" "$STEAM_ALL"'), env)
                self.assertEqual(p.returncode, 0, p.stderr)
                obj = json.loads(state.read_text())
                self.assertEqual(obj["state_schema"], 3)
                self.assertIn(".desktop", p.stdout)

    def test_03_import_v1_desktop_and_preserve_env_when_normalized(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            app = Path(env["HUAWEI_GPU_LOCAL_APPS"]) / "DaVinciResolve.desktop"
            legacy_runner = env["HUAWEI_GPU_LEGACY_V1_RUNNER"]
            app.write_text(textwrap.dedent(f'''\
                [Desktop Entry]
                Name=DaVinci Resolve
                Exec=env DBUS_SESSION_BUS_ADDRESS=abcdef QT_QPA_PLATFORM=xcb {legacy_runner} /opt/resolve/bin/resolve %u
            '''))
            # Use the real legacy path inside the launcher; discovery must recognize historical canonical names too.
            out = td / "normalized.desktop"
            code = self.source_cmd(f'''
                import_legacy_desktop_apps
                printf 'APPS=%s\\n' "${{MANAGED_DESKTOP_APPS[*]}}"
                strip_known_runners_from_desktop "{app}" "{out}"
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DaVinciResolve.desktop", p.stdout)
            text = out.read_text()
            self.assertNotIn(legacy_runner, text)
            self.assertIn("DBUS_SESSION_BUS_ADDRESS=abcdef QT_QPA_PLATFORM=xcb /opt/resolve/bin/resolve %u", text)

    def test_04_import_adjacent_script_manifest_is_idempotent(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            old = Path(env["HUAWEI_GPU_SCAN_DIRS"]) / "Huawei-Gestion-GPUv2.sh"
            old.write_text(textwrap.dedent('''\
                #!/usr/bin/env bash
                # === HUAWEI_GPU_CONFIG_BEGIN ===
                MANAGED_DESKTOP_APPS=(
                  "DaVinciResolve.desktop"
                  "blender.desktop"
                )
                MANAGED_STEAM_APPS=(
                  "730"
                )
                STEAM_ALL=0
                # === HUAWEI_GPU_CONFIG_END ===
            '''))
            code = self.source_cmd(r'''
                import_adjacent_script_manifests
                import_adjacent_script_manifests
                printf 'D=%s\n' "${MANAGED_DESKTOP_APPS[*]}"
                printf 'S=%s\n' "${MANAGED_STEAM_APPS[*]}"
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.count("DaVinciResolve.desktop"), 1)
            self.assertEqual(p.stdout.count("blender.desktop"), 1)
            self.assertEqual(p.stdout.count("730"), 1)

    def test_05_import_legacy_steam_runner(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            vdf = td / "localconfig.vdf"
            legacy_runner = env["HUAWEI_GPU_LEGACY_V1_RUNNER"]
            vdf.write_text(textwrap.dedent('''\
                "UserLocalConfigStore"
                {
                    "Software"
                    {
                        "Valve"
                        {
                            "Steam"
                            {
                                "apps"
                                {
                                    "730"
                                    {
                                        "LaunchOptions" "MANGOHUD=1 {RUNNER} %command% -novid"
                                    }
                                }
                            }
                        }
                    }
                }
            ''').replace('{RUNNER}', legacy_runner))
            env["HUAWEI_GPU_STEAM_LOCALCONFIG"] = str(vdf)
            p = bash(self.source_cmd('import_legacy_steam_apps; printf "%s\\n" "${MANAGED_STEAM_APPS[*]}"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), "730")

    def test_06_detect_v1_artifact(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            runner = Path(env["HUAWEI_GPU_LEGACY_V1_RUNNER"])
            runner.parent.mkdir(parents=True, exist_ok=True); runner.write_text("#!/bin/sh\n")
            p = bash(self.source_cmd('discover_legacy_generations; printf "%s\\n" "$LEGACY_GENERATIONS"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("v1", p.stdout.split())

    def test_07_cleanup_is_after_migration_commit(self):
        text = SCRIPT.read_text()
        m = re.search(r'install_core\(\) \{(?P<body>.*?)\n\}', text, re.S)
        self.assertIsNotNone(m)
        body = m.group("body")
        self.assertIn("migration_commit", body)
        self.assertIn("cleanup_legacy_v1", body)
        self.assertLess(body.index("migration_commit"), body.index("cleanup_legacy_v1"))

    def test_08_doctor_contract_and_list_rc(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd('list_managed; rc=$?; doctor; printf "LIST_RC=%s\\n" "$rc"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("LIST_RC=0", p.stdout)
            self.assertIn("STATE_SCHEMA=3", p.stdout)
            self.assertIn("INSTALL_SCHEMA=", p.stdout)
            self.assertIn("LEGACY_COMPONENTS=", p.stdout)

    def test_09_no_rtd3_claim_for_pascal(self):
        text = SCRIPT.read_text()
        self.assertNotIn('NVreg_DynamicPowerManagement=0x02', text)
        self.assertRegex(text, r'(?i)RTD3.*Turing|Turing.*RTD3')

    def test_10_import_is_read_only_until_transaction_snapshot(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            app = Path(env["HUAWEI_GPU_LOCAL_APPS"]) / "DaVinciResolve.desktop"
            legacy_runner = env["HUAWEI_GPU_LEGACY_V1_RUNNER"]
            app.write_text(f'[Desktop Entry]\nName=DaVinci\nExec={legacy_runner} /opt/resolve/bin/resolve\n')
            p = bash(self.source_cmd('import_legacy_state; printf "%s\\n" "${MANAGED_DESKTOP_APPS[*]}"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DaVinciResolve.desktop", p.stdout)
            state = Path(env["XDG_CONFIG_HOME"]) / "huawei-matebook-gpu-manager" / "state.json"
            self.assertFalse(state.exists(), "legacy import must not persist before migration_begin snapshot")

    def test_11_install_transaction_success_order(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            code = self.source_cmd(r'''
                ensure_dirs(){ :; }
                manager_lock_acquire(){ echo lock; }
                bold(){ :; }; line(){ :; }; info(){ :; }; warn(){ :; }
                bootstrap_user_state(){ echo bootstrap; }
                import_legacy_state(){ echo import; LEGACY_COMPONENTS=1; LEGACY_GENERATIONS=v1; }
                normalize_idle_state(){ echo idle; }
                hardware_discover(){ echo hw; }
                migration_begin(){ echo begin; MIGRATION_ACTIVE=1; }
                sync_persistent_state(){ echo sync; }
                install_reconcile_steps(){ echo reconcile; }
                smoke_test(){ echo smoke; }
                migration_commit(){ echo commit; MIGRATION_COMMITTED=1; }
                cleanup_legacy_v1(){ echo cleanup; }
                install_core
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            sequence = [x for x in p.stdout.splitlines() if x in {"lock","bootstrap","import","idle","hw","begin","sync","reconcile","smoke","commit","cleanup"}]
            self.assertLess(sequence.index("begin"), sequence.index("reconcile"))
            self.assertLess(sequence.index("smoke"), sequence.index("commit"))
            self.assertLess(sequence.index("commit"), sequence.index("cleanup"))

    def test_12_install_failure_rolls_back_and_preserves_rc(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            code = self.source_cmd(r'''
                ensure_dirs(){ :; }
                manager_lock_acquire(){ :; }
                bold(){ :; }; line(){ :; }; info(){ :; }; warn(){ :; }
                bootstrap_user_state(){ :; }
                import_legacy_state(){ LEGACY_COMPONENTS=1; LEGACY_GENERATIONS=v1; }
                normalize_idle_state(){ :; }
                hardware_discover(){ :; }
                migration_begin(){ MIGRATION_ACTIVE=1; }
                sync_persistent_state(){ :; }
                install_reconcile_steps(){ return 42; }
                migration_rollback(){ echo ROLLBACK; }
                migration_commit(){ echo COMMIT; }
                cleanup_legacy_v1(){ echo CLEANUP; }
                set +e
                install_core
                rc=$?
                set -e
                printf 'RC=%s\n' "$rc"
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("ROLLBACK", p.stdout)
            self.assertIn("RC=42", p.stdout)
            self.assertNotIn("COMMIT", p.stdout)
            self.assertNotIn("CLEANUP", p.stdout)

    def test_13_refuse_install_schema_downgrade(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            cfg = Path(env["HUAWEI_GPU_SYSTEM_CONFIG"])
            cfg.parent.mkdir(parents=True, exist_ok=True)
            cfg.write_text('MANAGER_VERSION="7.0.0"\nINSTALL_SCHEMA=7\n')
            p = bash(self.source_cmd('set +e; assert_install_schema_compatible; rc=$?; printf "RC=%s\\n" "$rc"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("RC=2", p.stdout)
            self.assertIn("newer", p.stderr.lower())

    def test_14_runner_uses_standard_prime_without_global_vulkan_filter(self):
        text = SCRIPT.read_text()
        self.assertIn('export __NV_PRIME_RENDER_OFFLOAD=1', text)
        self.assertIn('export __VK_LAYER_NV_optimus=NVIDIA_only', text)
        self.assertIn('unset VK_LOADER_DRIVERS_SELECT', text)
        self.assertIn('HUAWEI_GPU_VK_DRIVER_FILTER', text)

    def test_15_power_helper_checks_all_common_nvidia_device_nodes(self):
        text = SCRIPT.read_text()
        self.assertIn('/dev/nvidia-uvm-tools', text)
        self.assertIn('/dev/nvidia-caps/*', text)

    def test_16_saved_desktop_apply_propagates_failure(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd(r'''
                MANAGED_DESKTOP_APPS=("missing.desktop")
                apply_desktop_app(){ return 37; }
                set +e
                apply_saved_desktop_apps
                rc=$?
                printf 'RC=%s\n' "$rc"
            '''), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("RC=37", p.stdout)

    def test_17_steam_existing_options_without_placeholder_put_runner_first(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            vdf = td / "localconfig.vdf"
            vdf.write_text(textwrap.dedent('''\
                "UserLocalConfigStore"
                {
                    "Software" { "Valve" { "Steam" { "apps"
                    {
                        "730"
                        {
                            "LaunchOptions"        "-novid   -high"
                        }
                    } } } }
                }
            '''))
            env["HUAWEI_GPU_STEAM_LOCALCONFIG"] = str(vdf)
            runner = td / "runner"; env["HUAWEI_GPU_RUNNER"] = str(runner)
            p = bash(self.source_cmd('steam_running(){ return 1; }; steam_edit_launchoption add 730'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            text = vdf.read_text()
            self.assertIn(f'{runner} %command% -novid   -high', text)
            self.assertNotIn(f'-novid   -high {runner}', text)

    def test_18_steam_remove_restores_exact_original_spacing(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            vdf = td / "localconfig.vdf"
            original = 'MANGOHUD=1   gamemoderun %command%   -novid'
            vdf.write_text(textwrap.dedent(f'''\
                "UserLocalConfigStore"
                {{
                    "Software" {{ "Valve" {{ "Steam" {{ "apps"
                    {{
                        "730"
                        {{
                            "LaunchOptions"        "{original}"
                        }}
                    }} }} }} }}
                }}
            '''))
            env["HUAWEI_GPU_STEAM_LOCALCONFIG"] = str(vdf)
            env["HUAWEI_GPU_RUNNER"] = str(td / "runner")
            p = bash(self.source_cmd('steam_running(){ return 1; }; steam_edit_launchoption add 730; steam_edit_launchoption remove 730'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(original, vdf.read_text())

    def test_19_v1_desktop_backup_survives_upgrade_and_remove(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            env["HUAWEI_GPU_RUNNER"] = str(td / "usr/local/bin/huawei-matebook-dgpu-run")
            local_apps = Path(env["HUAWEI_GPU_LOCAL_APPS"])
            app = local_apps / "DaVinciResolve.desktop"
            original = '[Desktop Entry]\nName=DaVinci Resolve\nExec=env DBUS_SESSION_BUS_ADDRESS=abcdef QT_QPA_PLATFORM=xcb /opt/resolve/bin/resolve %u\n'
            app.write_text(original.replace('/opt/resolve/bin/resolve', env["HUAWEI_GPU_LEGACY_V1_RUNNER"] + ' /opt/resolve/bin/resolve'))
            legacy = Path(env["XDG_STATE_HOME"]) / "huawei-gpu-manager" / "desktop" / "DaVinciResolve.desktop"
            legacy.mkdir(parents=True)
            (legacy / "captured").touch()
            (legacy / "had_local").write_text('1\n')
            (legacy / "original.desktop").write_text(original)
            p = bash(self.source_cmd(r'''
                apply_desktop_app DaVinciResolve.desktop false
                remove_desktop_app DaVinciResolve.desktop false
            '''), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(app.read_text(), original)

    def test_20_interactive_menu_survives_install_failure(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd(r'''
                install_core(){ return 42; }
                clear(){ :; }
                pause(){ :; }
                warn(){ :; }
                main_menu <<< $'1\n0\n'
                echo SURVIVED
            '''), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn('SURVIVED', p.stdout)

    def test_21_old_adjacent_manifest_does_not_override_existing_v3_state(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            old = Path(env["HUAWEI_GPU_SCAN_DIRS"]) / "Huawei-Gestion-GPU-old.sh"
            old.write_text('# === HUAWEI_GPU_CONFIG_BEGIN ===\nMANAGED_DESKTOP_APPS=(\n  "DaVinciResolve.desktop"\n)\nMANAGED_STEAM_APPS=(\n)\nSTEAM_ALL=0\n# === HUAWEI_GPU_CONFIG_END ===\n')
            state = Path(env["XDG_CONFIG_HOME"]) / "huawei-matebook-gpu-manager" / "state.json"
            state.parent.mkdir(parents=True, exist_ok=True)
            state.write_text(json.dumps({"state_schema":3,"manager_version":"3.0.0","managed_desktop_apps":[],"managed_steam_apps":[],"steam_all":False,"legacy_generations":[]}))
            legacy_runner = Path(env["HUAWEI_GPU_LEGACY_V1_RUNNER"])
            legacy_runner.parent.mkdir(parents=True, exist_ok=True)
            legacy_runner.write_text("#!/bin/sh\n")
            p = bash(self.source_cmd('bootstrap_user_state; import_legacy_state; printf "D=%s\\n" "${MANAGED_DESKTOP_APPS[*]}"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip(), "D=")

    def test_22_adjacent_manifest_is_imported_on_fresh_reinstall(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            old = Path(env["HUAWEI_GPU_SCAN_DIRS"]) / "Huawei-Gestion-GPU-old.sh"
            old.write_text('# === HUAWEI_GPU_CONFIG_BEGIN ===\nMANAGED_DESKTOP_APPS=(\n  "DaVinciResolve.desktop"\n)\nMANAGED_STEAM_APPS=(\n)\nSTEAM_ALL=0\n# === HUAWEI_GPU_CONFIG_END ===\n')
            p = bash(self.source_cmd('bootstrap_user_state; import_legacy_state; printf "D=%s\\n" "${MANAGED_DESKTOP_APPS[*]}"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DaVinciResolve.desktop", p.stdout)

    def test_23_import_backup_inventory_recovers_managed_apps_without_old_script(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            v2_desktop = Path(env["XDG_STATE_HOME"]) / "huawei-matebook-gpu-manager" / "desktop" / "DaVinciResolve.desktop"
            v2_desktop.mkdir(parents=True)
            (v2_desktop / "captured").touch()
            v1_desktop = Path(env["XDG_STATE_HOME"]) / "huawei-gpu-manager" / "desktop" / "blender.desktop"
            v1_desktop.mkdir(parents=True)
            (v1_desktop / "captured").touch()
            v2_steam = Path(env["XDG_STATE_HOME"]) / "huawei-matebook-gpu-manager" / "steam" / "original"
            v2_steam.mkdir(parents=True)
            (v2_steam / "730.json").write_text('{}')
            p = bash(self.source_cmd('import_legacy_backup_inventory; printf "D=%s\nS=%s\n" "${MANAGED_DESKTOP_APPS[*]}" "${MANAGED_STEAM_APPS[*]}"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DaVinciResolve.desktop", p.stdout)
            self.assertIn("blender.desktop", p.stdout)
            self.assertIn("730", p.stdout)

    def test_24_public_script_contains_no_private_machine_codename(self):
        text = SCRIPT.read_text(encoding="utf-8")
        self.assertNotIn("Pe" + "gasus", text)
        self.assertNotIn("pe" + "gasus", text)

    def test_25_dynamic_legacy_v1_path_discovery(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            # Clear explicit test overrides so discovery must inspect generic legacy artifacts.
            env["HUAWEI_GPU_LEGACY_V1_RUNNER"] = ""
            env["HUAWEI_GPU_LEGACY_V1_POWER"] = ""
            env["HUAWEI_GPU_LEGACY_V1_SUDOERS"] = ""
            bindir = td / "usr-local-bin"; sbindir = td / "usr-local-sbin"; sudoers = td / "sudoers.d"
            for x in (bindir, sbindir, sudoers): x.mkdir(parents=True, exist_ok=True)
            env["HUAWEI_GPU_USR_LOCAL_BIN"] = str(bindir)
            env["HUAWEI_GPU_USR_LOCAL_SBIN"] = str(sbindir)
            env["HUAWEI_GPU_SUDOERS_DIR"] = str(sudoers)
            power = sbindir / "legacy-dgpu-power"
            power.write_text('#!/bin/sh\n# NVIDIA MX250 10de:1d13\n')
            runner = bindir / "legacy-dgpu-run"
            runner.write_text(f'#!/bin/sh\nPOWER="{power}"\nexport __NV_PRIME_RENDER_OFFLOAD=1\n')
            sf = sudoers / "legacy-dgpu"
            sf.write_text(f'user ALL=(root) NOPASSWD: {power} on\n')
            p = bash(self.source_cmd('discover_legacy_v1_paths; printf "R=%s\nP=%s\nS=%s\n" "$LEGACY_V1_RUNNER" "$LEGACY_V1_POWER" "$LEGACY_V1_SUDOERS"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(str(runner), p.stdout)
            self.assertIn(str(power), p.stdout)
            self.assertIn(str(sf), p.stdout)

    def test_26_legacy_kwin_cleanup_is_tied_to_legacy_udev_alias(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            env["HUAWEI_GPU_LEGACY_V1_UDEV"] = ""
            env["HUAWEI_GPU_LEGACY_V1_KWIN"] = ""
            udev = td / "udev"; kwin = td / "kwin"
            udev.mkdir(); kwin.mkdir()
            env["HUAWEI_GPU_UDEV_RULES_DIR"] = str(udev)
            env["HUAWEI_GPU_KWIN_DROPIN_DIR"] = str(kwin)
            rule = udev / "61-legacy-igpu.rules"
            rule.write_text('SUBSYSTEM=="drm", KERNEL=="card*", KERNELS=="0000:00:02.0", SYMLINK+="dri/legacy-intel"\n')
            unrelated = kwin / "60-unrelated.conf"
            unrelated.write_text('[Service]\nEnvironment=KWIN_DRM_DEVICES=/dev/dri/something-else\n')
            legacy = kwin / "61-legacy.conf"
            legacy.write_text('[Service]\nEnvironment=KWIN_DRM_DEVICES=/dev/dri/legacy-intel\nEnvironment=KWIN_RENDER_NODES=\n')
            p = bash(self.source_cmd('discover_legacy_v1_paths; printf "U=%s\nK=%s\n" "$LEGACY_V1_UDEV" "$LEGACY_V1_KWIN"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn(str(rule), p.stdout)
            self.assertIn(str(legacy), p.stdout)
            self.assertNotIn(str(unrelated), p.stdout)

    def test_27_limine_active_prefers_limine_mkinitcpio(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            bindir = td / "bin"; bindir.mkdir()
            log = td / "calls.log"
            for name in ("limine-mkinitcpio", "mkinitcpio"):
                f = bindir / name
                f.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n')
                f.chmod(0o755)
            limine_cfg = td / "etc-default-limine"; limine_cfg.write_text('KERNEL_CMDLINE[default]="quiet"\n')
            env["PATH"] = str(bindir) + os.pathsep + os.environ.get("PATH", "")
            env["HUAWEI_GPU_LIMINE_CONFIG"] = str(limine_cfg)
            env["HUAWEI_GPU_LIMINE_BOOT_CONFIG"] = str(td / "missing-limine.conf")
            p = bash(self.source_cmd('sudo(){ "$@"; }; rebuild_initramfs'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            calls = log.read_text().splitlines()
            self.assertEqual(calls, ["limine-mkinitcpio "])

    def test_28_non_limine_arch_falls_back_to_mkinitcpio_p(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            bindir = td / "bin"; bindir.mkdir()
            log = td / "calls.log"
            for name in ("limine-mkinitcpio", "mkinitcpio"):
                f = bindir / name
                f.write_text(f'#!/bin/sh\necho "{name} $*" >> "{log}"\n')
                f.chmod(0o755)
            env["PATH"] = str(bindir) + os.pathsep + os.environ.get("PATH", "")
            env["HUAWEI_GPU_LIMINE_CONFIG"] = str(td / "missing-default-limine")
            env["HUAWEI_GPU_LIMINE_BOOT_CONFIG"] = str(td / "missing-limine.conf")
            p = bash(self.source_cmd('sudo(){ "$@"; }; rebuild_initramfs'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            calls = log.read_text().splitlines()
            self.assertEqual(calls, ["mkinitcpio -P"])


    def test_29_doctor_uses_functional_sudo_path_not_sudoers_readability(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            helper = td / "helper"
            runner = td / "runner"
            cfg = td / "system.conf"
            udev = td / "61-gpu.rules"
            missing_sudoers = td / "sudoers-not-readable-by-design"
            helper.write_text('#!/bin/sh\n[ "$1" = status ] && { echo GPU_PRESENT=NO; echo LEASES=0; exit 0; }\nexit 0\n')
            runner.write_text('#!/bin/sh\nexit 0\n')
            cfg.write_text('INSTALL_SCHEMA=4\n')
            udev.write_text('SUBSYSTEM=="drm"\n')
            helper.chmod(0o755); runner.chmod(0o755)
            user_env = Path(env["XDG_CONFIG_HOME"]) / "environment.d" / "61-huawei-matebook-intel-default.conf"
            user_env.parent.mkdir(parents=True, exist_ok=True)
            user_env.write_text("DRI_PRIME=pci-0000_00_02_0\nVK_LOADER_DRIVERS_SELECT=*intel*\n")
            env["HUAWEI_GPU_POWER_HELPER"] = str(helper)
            env["HUAWEI_GPU_RUNNER"] = str(runner)
            env["HUAWEI_GPU_SYSTEM_CONFIG"] = str(cfg)
            env["HUAWEI_GPU_UDEV_RULE"] = str(udev)
            env["HUAWEI_GPU_SUDOERS_FILE"] = str(missing_sudoers)
            code = self.source_cmd(r'''
                discover_legacy_generations(){ LEGACY_COMPONENTS=0; LEGACY_GENERATIONS=""; }
                plasma_wayland_detected(){ return 1; }
                find_dgpu_bdf(){ return 1; }
                modinfo(){ return 1; }
                lsmod(){ :; }
                sudo(){ [[ "${1:-}" == -n ]] && shift; "$@"; }
                doctor
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("CONFIG_DRIFT=NO", p.stdout)


    def test_30_intel_default_environment_and_nvidia_runner_contract(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            code = self.source_cmd(r"""
                load_discovered(){ IGPU_BDF=0000:00:02.0; }
                systemctl(){ return 0; }
                install_intel_default_env
            """)
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            user_env = Path(env["XDG_CONFIG_HOME"]) / "environment.d" / "61-huawei-matebook-intel-default.conf"
            text = user_env.read_text()
            self.assertIn("DRI_PRIME=pci-0000_00_02_0", text)
            self.assertIn("VK_LOADER_DRIVERS_SELECT=*intel*", text)
            self.assertIn("__GLX_VENDOR_LIBRARY_NAME=mesa", text)
            script = SCRIPT.read_text()
            self.assertIn("unset DRI_PRIME", script)
            self.assertIn("unset VK_LOADER_DRIVERS_SELECT", script)
            self.assertIn("unset __EGL_VENDOR_LIBRARY_FILENAMES", script)
            self.assertIn("export __GLX_VENDOR_LIBRARY_NAME=nvidia", script)
            self.assertIn("export __NV_PRIME_RENDER_OFFLOAD=1", script)

    def test_31_steam_all_filters_valve_runtime_components(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            apps = Path(env["HOME"]) / ".local/share/Steam/steamapps"
            apps.mkdir(parents=True)
            (apps / "appmanifest_730.acf").write_text('"AppState" { "appid" "730" "name" "Counter-Strike 2" }\n')
            (apps / "appmanifest_1628350.acf").write_text('"AppState" { "appid" "1628350" "name" "Steam Linux Runtime 3.0 (sniper)" }\n')
            p = bash(self.source_cmd("steam_games_tsv"), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("730\tCounter-Strike 2", p.stdout)
            self.assertNotIn("1628350", p.stdout)

    def test_32_unified_huawei_removes_only_managed_aliases(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            user_bin = Path(env["HUAWEI_GPU_USER_BIN"])
            user_bin.mkdir(parents=True)
            old = user_bin / "huawei-matebook-gpu-manager"
            old.write_text("#!/usr/bin/env bash\n# Huawei MateBook 13 GPU Manager\n")
            (user_bin / "GPU-control").symlink_to(old.name)
            (user_bin / "gpu-control").symlink_to(old.name)
            p = bash(self.source_cmd("install_manager_cli"), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertFalse(old.exists())
            self.assertFalse((user_bin / "GPU-control").is_symlink())
            self.assertFalse((user_bin / "gpu-control").is_symlink())

    def test_32b_kwin_680_avoids_symlink_and_render_nodes_override(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            code = self.source_cmd(r"""
                plasma_wayland_detected(){ return 0; }
                kwin_version(){ echo 6.8.0; }
                systemctl(){ return 0; }
                load_discovered(){ :; }
                mkdir -p "$KWIN_DROPIN_DIR"
                printf '[Service]\n# Keep KWin on the Intel iGPU\nEnvironment=KWIN_RENDER_NODES=\n' > "$KWIN_DROPIN"
                install_kwin_isolation
                [[ ! -e "$KWIN_DROPIN" ]]
            """)
            x = bash(code,env)
            self.assertEqual(x.returncode,0,x.stderr)

    def test_32c_kwin_681_pins_intel_without_disabling_render_nodes(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            code = self.source_cmd(r"""
                plasma_wayland_detected(){ return 0; }
                kwin_version(){ echo 6.8.1; }
                systemctl(){ return 0; }
                load_discovered(){ :; }
                install_kwin_isolation
                grep -Fq "KWIN_DRM_DEVICES=$INTEL_ALIAS" "$KWIN_DROPIN"
                ! grep -q KWIN_RENDER_NODES "$KWIN_DROPIN"
            """)
            x = bash(code,env)
            self.assertEqual(x.returncode,0,x.stderr)

    def test_32d_kwin_only_repair_without_packages(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            conf = Path(env["HUAWEI_GPU_SYSTEM_CONFIG"])
            conf.parent.mkdir(parents=True)
            conf.write_text('DGPU_DEVICE="0x1d13"\n')
            card = td / "card"
            card.write_text("")
            alias = td / "alias"
            alias.symlink_to(card)
            code = self.source_cmd(f"""
                INTEL_ALIAS='{alias}'
                plasma_wayland_detected(){{ return 0; }}
                kwin_version(){{ echo 6.8.1; }}
                load_discovered(){{ :; }}
                systemctl(){{ :; }}
                doctor(){{ echo DOCTOR_OK; }}
                repair_kwin_only
                grep -Fqx 'Environment=KWIN_DRM_DEVICES={alias}' "$KWIN_DROPIN"
            """)
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DOCTOR_OK", p.stdout)

    def test_32e_kwin_only_repair_refuses_missing_install(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd("repair_kwin_only"), env)
            self.assertNotEqual(p.returncode, 0)
            self.assertIn("not installed", p.stderr)

    def test_32f_kwin_renderer_classification(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            p = bash(self.source_cmd("""
                classify_kwin_renderer 'Mesa Intel(R) UHD Graphics'
                classify_kwin_renderer 'llvmpipe LLVM'
                classify_kwin_renderer 'NVIDIA GeForce'
                classify_kwin_renderer ''
            """), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(p.stdout.strip().splitlines(),
                             ["INTEL", "SOFTWARE", "NVIDIA_UNEXPECTED", "UNKNOWN"])

    def test_33_dashboard_is_no_wake_and_source_checkout_is_not_rewritten(self):
        text = SCRIPT.read_text()
        overview = re.search(r"overview\(\) \{(?P<body>.*?)\n\}", text, re.S)
        self.assertIsNotNone(overview)
        self.assertNotIn("nvidia-smi", overview.group("body"))
        self.assertIn("rev-parse --is-inside-work-tree", text)

    def test_33b_power_profile_diagnostics_are_read_only_and_distinguish_holds(self):
        for profile, raw_holds, fail, expected_count, expected_context in (
            ("power-saver", "", "0", "0", "NO_HOLD"),
            ("performance", "", "0", "0", "PERFORMANCE_WITHOUT_HOLD"),
            ("performance", "Hold:\n  Profile: performance\n  Application ID: game\n  Reason: test",
             "0", "1", "HELD"),
            ("power-saver", "Hold:\n  Profile: performance\n\nHold:\n  Profile: power-saver",
             "0", "2", "HELD"),
            ("performance", "", "1", "UNKNOWN", "UNKNOWN"),
            ("performance", "unsupported output", "0", "UNKNOWN", "UNKNOWN"),
            ("unexpected", "", "0", "0", "UNKNOWN"),
        ):
            with self.subTest(profile=profile, raw_holds=raw_holds, fail=fail):
                with tempfile.TemporaryDirectory() as d:
                    td = Path(d); env = test_env(td)
                    calls = td / "ppd-calls"
                    env.update({"TEST_PROFILE": profile, "TEST_HOLDS": raw_holds,
                                "TEST_FAIL": fail, "TEST_CALLS": str(calls)})
                    code = self.source_cmd(r'''
                        powerprofilesctl() {
                            printf '%s\n' "$*" >> "$TEST_CALLS"
                            [[ "$LC_ALL" == C ]] || return 99
                            case "$1" in
                                get) printf '%s\n' "$TEST_PROFILE" ;;
                                list-holds) [[ "$TEST_FAIL" == 0 ]] || return 1
                                            printf '%s' "$TEST_HOLDS" ;;
                                *) return 99 ;;
                            esac
                        }
                        show_power_profile_diagnostics --details
                    ''')
                    out = bash(code, env)
                    self.assertEqual(out.returncode, 0, out.stderr)
                    self.assertIn("POWER_PROFILE_HOLDS=" + expected_count, out.stdout)
                    self.assertIn("POWER_PROFILE_CONTEXT=" + expected_context, out.stdout)
                    self.assertEqual(calls.read_text().splitlines(), ["get", "list-holds"])
                    if expected_count == "UNKNOWN":
                        self.assertIn("POWER_PROFILE_HOLD_DETAILS:\nunavailable", out.stdout)
                    if expected_count == "1":
                        self.assertIn("Application ID: game", out.stdout)

    def test_33c_power_profile_provider_absent(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            out = bash(self.source_cmd(r'''
                command() {
                    if [[ "$*" == "-v powerprofilesctl" ]]; then return 1; fi
                    builtin command "$@"
                }
                show_power_profile_diagnostics --details
            '''), env)
            self.assertEqual(out.returncode, 0, out.stderr)
            self.assertIn("POWER_PROFILE=N/A", out.stdout)
            self.assertIn("POWER_PROFILE_HOLDS=UNKNOWN", out.stdout)
            self.assertIn("POWER_PROFILE_CONTEXT=UNKNOWN", out.stdout)

    def test_34_steam_localconfig_discovers_real_userdata_config_depth(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            cfg = Path(env["HOME"]) / ".local/share/Steam/userdata/123/config/localconfig.vdf"
            cfg.parent.mkdir(parents=True)
            cfg.write_text('"UserLocalConfigStore" {}\n')
            p = bash(self.source_cmd("steam_localconfig"), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(Path(p.stdout.strip()), cfg)

    def test_35_steam_all_failure_is_transactional(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            code = self.source_cmd(r'''
                steam_running(){ return 1; }
                steam_games_tsv(){ printf '730\tCounter-Strike 2\n'; }
                steam_add_game(){ return 42; }
                sync_persistent_state(){ echo SHOULD_NOT_SYNC; }
                STEAM_ALL=0
                set +e
                steam_enable_all true
                rc=$?
                set -e
                printf 'RC=%s ALL=%s\n' "$rc" "$STEAM_ALL"
            ''')
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("RC=42 ALL=0", p.stdout)
            self.assertNotIn("SHOULD_NOT_SYNC", p.stdout)

    def test_36_steam_running_does_not_use_full_cmdline_matching(self):
        text = SCRIPT.read_text()
        self.assertIn('pgrep -u "$USER_UID" -x steamwebhelper', text)
        self.assertNotIn("pgrep -u \"$USER_UID\" -f 'steamwebhelper'", text)

    def test_37_simplified_chinese_ui_and_locale_detection(self):
        with tempfile.TemporaryDirectory() as d:
            env = test_env(Path(d))
            env["LANG"] = "zh_CN.UTF-8"
            p = bash(self.source_cmd('LANG_CHOICE=""; choose_language; printf "%s|%s\\n" "$LANG_CHOICE" "$(msg install_title)"'), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("zh|安装 / 修复按需 GPU 管理", p.stdout)

    def test_38_local_prime_wrapper_is_auto_imported(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            scan = Path(env["HUAWEI_GPU_DESKTOP_SCAN_DIRS"])
            wrapper = td / "gpu-wrapper"
            wrapper.write_text("#!/usr/bin/env bash\nexec prime-run /opt/example/bin/app \"$@\"\n")
            wrapper.chmod(0o755)
            (scan / "example.desktop").write_text(
                f"[Desktop Entry]\nName=Example\nExec={wrapper} %u\n"
            )
            p = bash(self.source_cmd(
                'MANAGED_DESKTOP_APPS=(); import_declared_dgpu_desktops; printf "%s\n" "${MANAGED_DESKTOP_APPS[*]}"'
            ), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("example.desktop", p.stdout)

    def test_39_busy_nvidia_user_defers_idle_normalization_without_aborting_install(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            code = self.source_cmd(r"""
                ensure_dirs(){ :; }
                manager_lock_acquire(){ :; }
                assert_install_schema_compatible(){ :; }
                mode_switcher_guard(){ :; }
                bootstrap_user_state(){ :; }
                import_legacy_state(){ :; }
                import_declared_dgpu_desktops(){ :; }
                normalize_idle_state(){ return 75; }
                hardware_discover(){ echo DISCOVERED; }
                migration_begin(){ echo SNAPSHOT; }
                sync_persistent_state(){ :; }
                install_reconcile_steps(){ echo RECONCILED; }
                migration_commit(){ echo COMMITTED; }
                discover_legacy_generations(){ LEGACY_COMPONENTS=0; LEGACY_GENERATIONS=""; }
                LEGACY_COMPONENTS=0
                install_core
            """)
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("DISCOVERED", p.stdout)
            self.assertIn("RECONCILED", p.stdout)
            self.assertIn("COMMITTED", p.stdout)
            self.assertIn("currently in use", p.stderr)

    def test_40_declared_discrete_desktop_apps_are_auto_imported_but_steam_is_not(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            scan = Path(env["HUAWEI_GPU_DESKTOP_SCAN_DIRS"])
            (scan / "gpu-app.desktop").write_text(
                "[Desktop Entry]\nName=GPU App\nExec=gpu-app\nPrefersNonDefaultGPU=true\n"
            )
            (scan / "kde-gpu.desktop").write_text(
                "[Desktop Entry]\nName=KDE GPU App\nExec=kde-gpu\nX-KDE-RunOnDiscreteGpu=true\n"
            )
            (scan / "intel-app.desktop").write_text(
                "[Desktop Entry]\nName=Intel App\nExec=intel-app\nPrefersNonDefaultGPU=false\n"
            )
            (scan / "steam.desktop").write_text(
                "[Desktop Entry]\nName=Steam\nExec=steam\nPrefersNonDefaultGPU=true\n"
            )
            p = bash(self.source_cmd(
                'MANAGED_DESKTOP_APPS=(); import_declared_dgpu_desktops; printf "%s\n" "${MANAGED_DESKTOP_APPS[*]}"'
            ), env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("gpu-app.desktop", p.stdout)
            self.assertIn("kde-gpu.desktop", p.stdout)
            self.assertNotIn("intel-app.desktop", p.stdout)
            self.assertNotIn("steam.desktop", p.stdout)

    def test_41_empty_legacy_scan_is_success_under_errexit(self):
        with tempfile.TemporaryDirectory() as d:
            td = Path(d); env = test_env(td)
            code = self.source_cmd(r"""
                set -e
                USER_STATE_PREEXISTED=0
                discover_legacy_generations(){ LEGACY_COMPONENTS=0; LEGACY_GENERATIONS=""; }
                import_adjacent_script_manifests(){ return 0; }
                import_legacy_backup_inventory(){ return 0; }
                steam_localconfig(){ return 1; }
                import_legacy_state
                echo IMPORT_OK
            """)
            p = bash(code, env)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertIn("IMPORT_OK", p.stdout)

    def test_42_chinese_documentation_is_present_and_linked(self):
        root = ROOT
        for rel in ("README.ZH-CN.md", "gpu-power/README.ZH-CN.md", "fingerprint/README.ZH-CN.md"):
            self.assertTrue((root / rel).is_file(), rel)
        self.assertIn("README.ZH-CN.md", (root / "README.md").read_text())
        self.assertIn("README.ZH-CN.md", (root / "README.FR.md").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
