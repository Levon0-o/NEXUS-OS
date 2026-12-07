import importlib.util
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

APP_DIR = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/share/nexus-gaming-hub"
SPEC = importlib.util.spec_from_file_location("nexus_performance_engine", APP_DIR / "performance.py")
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Could not load NEXUS Performance Engine.")
engine = importlib.util.module_from_spec(SPEC)
__import__("sys").modules[SPEC.name] = engine
SPEC.loader.exec_module(engine)


class ProfileParsingTests(unittest.TestCase):
    def test_parse_available_power_profiles(self):
        output = """  performance:
    Driver: platform_profile
* balanced:
    Driver: placeholder
  power-saver:
    Driver: placeholder
"""
        self.assertEqual(engine.parse_available_profiles(output), {"performance", "balanced", "power-saver"})

    def test_parse_profiles_handles_no_performance_profile(self):
        output = """* balanced:
    Driver: placeholder
  power-saver:
    Driver: placeholder
"""
        self.assertEqual(engine.parse_available_profiles(output), {"balanced", "power-saver"})

    def test_parse_profiles_does_not_match_unrelated_text(self):
        self.assertEqual(engine.parse_available_profiles("No power profile information available."), set())

    def test_read_power_source_allows_profiles_on_ac_only(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            battery = root / "BAT0"
            mains = root / "AC"
            battery.mkdir()
            mains.mkdir()
            (battery / "type").write_text("Battery", encoding="ascii")
            (mains / "type").write_text("Mains", encoding="ascii")
            (mains / "online").write_text("0", encoding="ascii")
            self.assertEqual(engine.read_power_source(temporary), (False, "Battery power"))
            (mains / "online").write_text("1", encoding="ascii")
            self.assertEqual(engine.read_power_source(temporary), (True, "AC power"))

    def test_read_power_source_allows_non_battery_desktops(self):
        with tempfile.TemporaryDirectory() as temporary:
            self.assertEqual(engine.read_power_source(temporary), (True, "No battery detected"))


class GpuDetectionTests(unittest.TestCase):
    def test_read_gpu_vendors_from_sysfs(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index, vendor in enumerate(("0x8086", "0x10de")):
                device = Path(temporary) / f"card{index}" / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor, encoding="ascii")
            self.assertEqual(engine.read_gpu_vendors(temporary), {"intel", "nvidia"})

    def test_nvidia_prime_requires_hybrid_gpu_and_driver(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index, vendor in enumerate(("0x8086", "0x10de")):
                device = Path(temporary) / f"card{index}" / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor, encoding="ascii")
            self.assertEqual(
                engine.detect_gpu_modes(temporary, {"nvidia-smi": "/usr/bin/nvidia-smi"}),
                ["auto", "nvidia"],
            )
            self.assertEqual(engine.detect_gpu_modes(temporary, {}), ["auto"])

    def test_nvidia_prime_supports_amd_integrated_hybrid(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index, vendor in enumerate(("0x1002", "0x10de")):
                device = Path(temporary) / f"card{index}" / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor, encoding="ascii")
            self.assertEqual(
                engine.detect_gpu_modes(temporary, {"nvidia-smi": "/usr/bin/nvidia-smi"}),
                ["auto", "nvidia"],
            )

    def test_nvidia_prime_launch_supports_amd_integrated_hybrid(self):
        plan = engine.build_launch_plan(
            ["/games/test"],
            gpu_mode="nvidia",
            use_gamemode=False,
            available_tools={"nvidia-smi": "/usr/bin/nvidia-smi"},
            gpu_vendors={"amd", "nvidia"},
            environment={},
        )
        self.assertEqual(plan.environment["__NV_PRIME_RENDER_OFFLOAD"], "1")
        self.assertEqual(plan.environment["__GLX_VENDOR_LIBRARY_NAME"], "nvidia")

    def test_amd_prime_requires_hybrid_gpu(self):
        with tempfile.TemporaryDirectory() as temporary:
            for index, vendor in enumerate(("0x8086", "0x1002")):
                device = Path(temporary) / f"card{index}" / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor, encoding="ascii")
            self.assertEqual(engine.detect_gpu_modes(temporary, {}), ["auto", "amd"])


    @patch.object(engine, "find_tool", side_effect=AssertionError("must not probe host PATH"))
    def test_explicit_empty_tool_map_is_deterministic(self, _find_tool):
        with tempfile.TemporaryDirectory() as temporary:
            for index, vendor in enumerate(("0x8086", "0x10de")):
                device = Path(temporary) / f"card{index}" / "device"
                device.mkdir(parents=True)
                (device / "vendor").write_text(vendor, encoding="ascii")
            self.assertEqual(engine.detect_gpu_modes(temporary, {}), ["auto"])


class LaunchPlanTests(unittest.TestCase):
    def test_launch_plan_composes_all_integrations_without_shell(self):
        tools = {
            "gamemoderun": "/usr/games/gamemoderun",
            "mangohud": "/usr/bin/mangohud",
            "gamescope": "/usr/bin/gamescope",
            "powerprofilesctl": "/usr/bin/powerprofilesctl",
            "nvidia-smi": "/usr/bin/nvidia-smi",
        }
        plan = engine.build_launch_plan(
            ["/games/example-game", "--fullscreen"],
            gpu_mode="nvidia",
            use_gamemode=True,
            use_mangohud=True,
            use_gamescope=True,
            use_performance_profile=True,
            available_tools=tools,
            available_profiles={"balanced", "performance", "power-saver"},
            gpu_vendors={"intel", "nvidia"},
            environment={"PATH": "/usr/bin"},
            power_source_allows_performance=True,
        )
        self.assertEqual(list(plan.argv), [
            "/usr/games/gamemoderun", "/usr/bin/gamescope", "-f", "--",
            "/usr/bin/mangohud", "--", "/games/example-game", "--fullscreen",
        ])
        self.assertEqual(plan.environment["__NV_PRIME_RENDER_OFFLOAD"], "1")
        self.assertEqual(plan.environment["__GLX_VENDOR_LIBRARY_NAME"], "nvidia")
        self.assertEqual(set(plan.integrations), {
            "NVIDIA PRIME", "MangoHud", "Gamescope", "GameMode"
        })

    @patch.object(engine, "run_command", return_value=(0, "* performance:\n  balanced:\n"))
    def test_launch_plan_discovers_profiles_for_normal_launch(self, _command):
        plan = engine.build_launch_plan(
            ["/games/test"],
            use_gamemode=False,
            available_tools={"powerprofilesctl": "/usr/bin/powerprofilesctl"},
            gpu_vendors={"intel"},
            environment={},
            power_source_allows_performance=True,
        )
        self.assertEqual(plan.argv[:3], ("/usr/bin/powerprofilesctl", "launch", "--profile"))
        self.assertIn("Performance power hold", plan.integrations)

    def test_launch_plan_skips_performance_profile_on_battery(self):
        plan = engine.build_launch_plan(
            ["/games/test"],
            use_gamemode=False,
            available_tools={"powerprofilesctl": "/usr/bin/powerprofilesctl"},
            available_profiles={"performance", "balanced"},
            gpu_vendors={"intel"},
            environment={},
            power_source_allows_performance=False,
        )
        self.assertEqual(plan.argv, ("/games/test",))
        self.assertNotIn("Performance power hold", plan.integrations)

    def test_launch_plan_skips_power_hold_when_not_supported(self):
        plan = engine.build_launch_plan(
            ["/games/test"],
            available_tools={
                "gamemoderun": "/usr/games/gamemoderun",
                "powerprofilesctl": "/usr/bin/powerprofilesctl",
            },
            available_profiles={"balanced", "power-saver"},
            gpu_vendors={"intel"},
            environment={},
        )
        self.assertEqual(list(plan.argv), ["/usr/games/gamemoderun", "/games/test"])
        self.assertNotIn("Performance power hold", plan.integrations)

    def test_launch_plan_rejects_unavailable_optional_tools(self):
        with self.assertRaisesRegex(ValueError, "MangoHud is not installed"):
            engine.build_launch_plan(
                ["/games/test"], use_mangohud=True, available_tools={},
                available_profiles=set(), gpu_vendors=set(), environment={},
            )

    def test_launch_plan_rejects_unsupported_prime_mode(self):
        with self.assertRaisesRegex(ValueError, "NVIDIA PRIME offload is unavailable"):
            engine.build_launch_plan(
                ["/games/test"], gpu_mode="nvidia", available_tools={},
                available_profiles=set(), gpu_vendors={"intel"}, environment={},
            )

    def test_launch_plan_rejects_empty_or_invalid_command(self):
        with self.assertRaisesRegex(ValueError, "Select a game executable"):
            engine.build_launch_plan([])
        with self.assertRaisesRegex(ValueError, "empty or invalid"):
            engine.build_launch_plan(["/games/test", ""])

    @patch.object(engine.subprocess, "Popen")
    def test_start_game_never_uses_a_shell(self, mocked_popen):
        plan = engine.LaunchPlan(
            argv=("/usr/games/gamemoderun", "/games/test"),
            environment={"PATH": "/usr/bin"},
            integrations=("GameMode",),
        )
        engine.start_game(plan)
        self.assertEqual(mocked_popen.call_args.kwargs["shell"], False)
        self.assertEqual(mocked_popen.call_args.args[0], ["/usr/games/gamemoderun", "/games/test"])

    def test_cli_requires_explicit_command_separator(self):
        self.assertEqual(engine.main(["--mangohud", "/games/test"]), 2)


if __name__ == "__main__":
    unittest.main()
