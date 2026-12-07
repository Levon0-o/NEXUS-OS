import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "config/includes.chroot/usr/bin/nexus-set-default-wallpaper"
WALLPAPER = REPO_ROOT / "config/includes.chroot/usr/share/backgrounds/nexus/nexus-default.webp"


class DefaultWallpaperTests(unittest.TestCase):
    def make_environment(self, root: Path, command_body: str):
        home = root / "home"
        config = home / ".config"
        bin_dir = root / "bin"
        home.mkdir(parents=True)
        bin_dir.mkdir(parents=True)

        wallpaper = root / "wallpaper.webp"
        wallpaper.write_bytes(b"test image; Plasma is mocked")

        apply_command = bin_dir / "plasma-apply-wallpaperimage"
        apply_command.write_text("#!/bin/sh\n" + command_body, encoding="utf-8")
        apply_command.chmod(0o755)

        sleep_command = bin_dir / "sleep"
        sleep_command.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        sleep_command.chmod(0o755)

        env = os.environ.copy()
        env.update({
            "HOME": str(home),
            "XDG_CONFIG_HOME": str(config),
            "NEXUS_WALLPAPER": str(wallpaper),
            "PATH": f"{bin_dir}:{env.get('PATH', '/usr/bin:/bin')}",
        })
        return env, config, wallpaper

    def run_script(self, env):
        return subprocess.run(
            [str(SCRIPT)], env=env, check=False,
            capture_output=True, text=True, timeout=10
        )

    def test_shipped_wallpaper_is_webp_and_runtime_packages_are_declared(self):
        image = WALLPAPER.read_bytes()
        self.assertEqual(image[:4], b"RIFF")
        self.assertEqual(image[8:12], b"WEBP")
        self.assertGreater(len(image), 10_000)

        packages = (REPO_ROOT / "config/package-lists/nexus.list.chroot").read_text(
            encoding="utf-8"
        )
        self.assertIn("\nplasma-workspace\n", packages)
        self.assertIn("\nqt6-image-formats-plugins\n", packages)

    def test_applies_once_and_does_not_override_later_user_choice(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            log = root / "calls.log"
            env, config, wallpaper = self.make_environment(
                root,
                'printf "%s\\n" "$*" >> "$CALL_LOG"\nexit 0\n',
            )
            env["CALL_LOG"] = str(log)

            first = self.run_script(env)
            self.assertEqual(first.returncode, 0, first.stderr)
            marker = config / "nexus" / "default-wallpaper-applied"
            self.assertTrue(marker.is_file())
            self.assertEqual(
                log.read_text(encoding="utf-8").strip(),
                f"--fill-mode preserveAspectCrop {wallpaper}",
            )

            second = self.run_script(env)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(len(log.read_text(encoding="utf-8").splitlines()), 1)

    def test_retries_until_plasma_is_ready(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            count_file = root / "count"
            env, config, _ = self.make_environment(
                root,
                'count=0\n'
                '[ ! -f "$CALL_COUNT" ] || count=$(cat "$CALL_COUNT")\n'
                'count=$((count + 1))\n'
                'printf "%s" "$count" > "$CALL_COUNT"\n'
                '[ "$count" -ge 3 ]\n',
            )
            env["CALL_COUNT"] = str(count_file)

            result = self.run_script(env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(count_file.read_text(encoding="utf-8"), "3")
            self.assertTrue((config / "nexus" / "default-wallpaper-applied").is_file())

    def test_missing_wallpaper_does_not_write_marker(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            env, config, wallpaper = self.make_environment(root, "exit 0\n")
            wallpaper.unlink()

            result = self.run_script(env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((config / "nexus" / "default-wallpaper-applied").exists())


if __name__ == "__main__":
    unittest.main()
