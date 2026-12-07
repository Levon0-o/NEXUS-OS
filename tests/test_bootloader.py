import os
import subprocess
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
HOOK = REPO_ROOT / "config/hooks/live/9999-nexus-grub-timeout.hook.binary"


class GrubTimeoutHookTests(unittest.TestCase):
    def make_tree(self, root: Path, config_text: str | None = None) -> Path:
        config = root / "binary/boot/grub/grub.cfg"
        config.parent.mkdir(parents=True)
        if config_text is not None:
            config.write_text(config_text, encoding="utf-8")
        return config

    def run_hook(self, root: Path):
        env = os.environ.copy()
        env["NEXUS_BINARY_ROOT"] = str(root)
        return subprocess.run(
            [str(HOOK)],
            cwd=REPO_ROOT,
            env=env,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def test_inserts_safe_live_boot_defaults_before_menu_entries(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config = self.make_tree(
                root,
                'source /boot/grub/config.cfg\n'
                '\n'
                'menuentry "Live system (amd64)" {\n'
                '  linux /live/vmlinuz boot=live components\n'
                '}\n',
            )

            result = self.run_hook(root)
            self.assertEqual(result.returncode, 0, result.stderr)

            rendered = config.read_text(encoding="utf-8")
            self.assertIn(
                'source /boot/grub/config.cfg\n'
                '\n'
                '# NEXUS boot menu defaults\n'
                'set default=0\n'
                'set timeout=5\n'
                'set timeout_style=menu\n',
                rendered,
            )
            self.assertLess(
                rendered.index("set timeout=5"),
                rendered.index('menuentry "Live system (amd64)"'),
            )

    def test_hook_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            config = self.make_tree(root, 'source /boot/grub/config.cfg\nmenuentry "Live" {}\n')

            first = self.run_hook(root)
            second = self.run_hook(root)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)

            rendered = config.read_text(encoding="utf-8")
            self.assertEqual(rendered.count("# NEXUS boot menu defaults"), 1)
            self.assertEqual(rendered.count("set timeout=5"), 1)

    def test_fails_closed_when_generated_grub_config_is_missing(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = self.run_hook(Path(temp_dir))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Generated GRUB configuration was not found", result.stderr)

    def test_fails_without_rewriting_unexpected_grub_config(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            original = 'menuentry "Live system (amd64)" {}\n'
            config = self.make_tree(root, original)

            result = self.run_hook(root)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Could not locate the GRUB base configuration", result.stderr)
            self.assertEqual(config.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
