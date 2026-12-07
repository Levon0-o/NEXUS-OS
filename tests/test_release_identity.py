import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "config/hooks/live/9998-nexus-os-release.hook.chroot"


FAKE_DPKG_DIVERT = """#!/usr/bin/python3
import json
import os
import shutil
import sys
from pathlib import Path

args = sys.argv[1:]
root = Path(os.environ["NEXUS_ROOT"])
state = root / "var/lib/dpkg/nexus-os-release-diversion"
log = Path(os.environ["NEXUS_DIVERT_LOG"])
log.parent.mkdir(parents=True, exist_ok=True)
with log.open("a", encoding="utf-8") as stream:
    stream.write(json.dumps(args) + "\\n")

if "--root" in args:
    index = args.index("--root")
    if Path(args[index + 1]) != root:
        raise SystemExit(2)
    del args[index:index + 2]

if args and args[0] == "--list":
    if state.exists():
        print(state.read_text(encoding="utf-8"))
    raise SystemExit(0)

if "--add" in args and "--rename" in args and "--divert" in args:
    destination = args[args.index("--divert") + 1]
    source = args[-1]
    source_path = root / source.lstrip("/")
    destination_path = root / destination.lstrip("/")
    if destination_path.exists() or not source_path.is_file():
        print("unexpected fake diversion state", file=sys.stderr)
        raise SystemExit(2)
    destination_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source_path), str(destination_path))
    state.parent.mkdir(parents=True, exist_ok=True)
    state.write_text(
        f"local diversion of {source} to {destination}",
        encoding="utf-8",
    )
    raise SystemExit(0)

raise SystemExit(2)
"""


class OsReleaseIdentityTests(unittest.TestCase):
    def make_root(self, parent: Path, etc_mode: str = "relative-symlink"):
        root = parent / "root"
        (root / "usr/lib").mkdir(parents=True)
        (root / "etc").mkdir(parents=True)
        (root / "var/lib/dpkg").mkdir(parents=True)

        original = (
            'PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\n'
            'NAME="Debian GNU/Linux"\n'
            'ID=debian\n'
            'VERSION_ID="13"\n'
        )
        (root / "usr/lib/os-release").write_text(original, encoding="utf-8")
        if etc_mode == "relative-symlink":
            (root / "etc/os-release").symlink_to("../usr/lib/os-release")
        elif etc_mode == "absolute-symlink":
            (root / "etc/os-release").symlink_to("/usr/lib/os-release")
        elif etc_mode == "regular-copy":
            (root / "etc/os-release").write_text(original, encoding="utf-8")
        elif etc_mode == "regular-mismatch":
            (root / "etc/os-release").write_text("ID=unexpected\n", encoding="utf-8")
        else:
            raise ValueError(f"Unknown /etc/os-release test mode: {etc_mode}")

        bin_dir = parent / "bin"
        bin_dir.mkdir()
        fake = bin_dir / "dpkg-divert"
        fake.write_text(FAKE_DPKG_DIVERT, encoding="utf-8")
        fake.chmod(0o755)
        log = parent / "dpkg-divert.jsonl"
        return root, bin_dir, log, original

    def run_hook(self, root: Path, bin_dir: Path, log: Path):
        env = os.environ.copy()
        env.update({
            "NEXUS_ROOT": str(root),
            "NEXUS_DIVERT_LOG": str(log),
            "PATH": f"{bin_dir}:{env.get('PATH', '/usr/bin:/bin')}",
        })
        return subprocess.run(
            [str(HOOK)],
            env=env,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )

    def read_fields(self, path: Path):
        result = {}
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            result[key] = value.strip().strip('"')
        return result

    def test_installs_nexus_identity_and_preserves_debian_release_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, original = self.make_root(parent)
            result = self.run_hook(root, bin_dir, log)

            self.assertEqual(result.returncode, 0, result.stderr)
            fields = self.read_fields(root / "usr/lib/os-release")
            self.assertEqual(fields["ID"], "nexus")
            self.assertEqual(fields["ID_LIKE"], "debian")
            self.assertEqual(fields["NAME"], "NEXUS OS")
            self.assertEqual(fields["PRETTY_NAME"], "NEXUS OS 0.1.0")
            self.assertEqual(fields["VERSION_CODENAME"], "trixie")
            self.assertEqual(
                (root / "usr/lib/os-release.debian").read_text(encoding="utf-8"),
                original,
            )
            self.assertTrue((root / "etc/os-release").is_symlink())
            self.assertEqual(
                os.readlink(root / "etc/os-release"),
                "../usr/lib/os-release",
            )

    def test_hook_is_idempotent_and_does_not_add_a_second_diversion(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, _ = self.make_root(parent)

            first = self.run_hook(root, bin_dir, log)
            second = self.run_hook(root, bin_dir, log)
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)

            calls = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
            additions = [args for args in calls if "--add" in args]
            self.assertEqual(len(additions), 1)
            self.assertTrue((root / "usr/lib/os-release.debian").is_file())
            self.assertEqual(self.read_fields(root / "usr/lib/os-release")["ID"], "nexus")

    @unittest.skipUnless(shutil.which("dpkg-divert"), "dpkg-divert is unavailable")
    def test_real_dpkg_divert_uses_isolated_root_and_preserves_package_file(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, _, _, original = self.make_root(parent)
            env = os.environ.copy()
            env.update({
                "NEXUS_ROOT": str(root.resolve()),
                "PATH": f"{env.get('PATH', '')}:/usr/bin:/usr/sbin:/bin:/sbin",
            })

            first = subprocess.run(
                [str(HOOK)], env=env, check=False,
                capture_output=True, text=True, timeout=10
            )
            self.assertEqual(first.returncode, 0, first.stderr)

            listing = subprocess.run(
                [
                    shutil.which("dpkg-divert"), "--root", str(root),
                    "--list", "/usr/lib/os-release",
                ],
                check=True, capture_output=True, text=True, timeout=10
            )
            self.assertEqual(
                listing.stdout.strip(),
                "local diversion of /usr/lib/os-release to /usr/lib/os-release.debian",
            )
            self.assertEqual(
                (root / "usr/lib/os-release.debian").read_text(encoding="utf-8"),
                original,
            )
            self.assertEqual(
                self.read_fields(root / "usr/lib/os-release")["ID"],
                "nexus",
            )
            self.assertEqual(
                os.readlink(root / "etc/os-release"),
                "../usr/lib/os-release",
            )

            second = subprocess.run(
                [str(HOOK)], env=env, check=False,
                capture_output=True, text=True, timeout=10
            )
            self.assertEqual(second.returncode, 0, second.stderr)
            repeated_listing = subprocess.run(
                [
                    shutil.which("dpkg-divert"), "--root", str(root),
                    "--list", "/usr/lib/os-release",
                ],
                check=True, capture_output=True, text=True, timeout=10
            )
            self.assertEqual(repeated_listing.stdout, listing.stdout)

    def test_regular_etc_release_copy_is_preserved_and_normalized(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, original = self.make_root(parent, "regular-copy")

            result = self.run_hook(root, bin_dir, log)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (root / "etc/os-release.debian").read_text(encoding="utf-8"),
                original,
            )
            self.assertTrue((root / "etc/os-release").is_symlink())
            self.assertEqual(
                os.readlink(root / "etc/os-release"),
                "../usr/lib/os-release",
            )
            self.assertEqual(self.read_fields(root / "usr/lib/os-release")["ID"], "nexus")

    def test_absolute_etc_release_symlink_is_normalized_to_relative(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, _ = self.make_root(parent, "absolute-symlink")

            result = self.run_hook(root, bin_dir, log)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue((root / "etc/os-release").is_symlink())
            self.assertEqual(
                os.readlink(root / "etc/os-release"),
                "../usr/lib/os-release",
            )

    def test_nonidentical_regular_etc_release_is_preserved_and_normalized(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, original = self.make_root(parent, "regular-mismatch")

            result = self.run_hook(root, bin_dir, log)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(
                (root / "etc/os-release.debian").read_text(encoding="utf-8"),
                "ID=unexpected\n",
            )
            self.assertTrue((root / "etc/os-release").is_symlink())
            self.assertEqual(
                os.readlink(root / "etc/os-release"),
                "../usr/lib/os-release",
            )
            self.assertEqual(
                (root / "usr/lib/os-release.debian").read_text(encoding="utf-8"),
                original,
            )
            self.assertEqual(
                self.read_fields(root / "usr/lib/os-release")["ID"],
                "nexus",
            )

    def test_existing_etc_release_backup_fails_without_overwriting_anything(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, original = self.make_root(parent, "regular-mismatch")
            backup = root / "etc/os-release.debian"
            backup.write_text("existing backup\n", encoding="utf-8")
            current = (root / "etc/os-release").read_text(encoding="utf-8")

            result = self.run_hook(root, bin_dir, log)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("backup path already exists", result.stderr)
            self.assertEqual((root / "etc/os-release").read_text(encoding="utf-8"), current)
            self.assertEqual(backup.read_text(encoding="utf-8"), "existing backup\n")
            self.assertEqual((root / "usr/lib/os-release").read_text(encoding="utf-8"), original)
            self.assertFalse((root / "usr/lib/os-release.debian").exists())

    def test_unexpected_diversion_fails_closed(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, _ = self.make_root(parent)
            state = root / "var/lib/dpkg/nexus-os-release-diversion"
            state.write_text(
                "local diversion of /usr/lib/os-release to /usr/lib/os-release.other",
                encoding="utf-8",
            )

            result = self.run_hook(root, bin_dir, log)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unexpected existing diversion", result.stderr)
            self.assertIn("ID=debian", (root / "usr/lib/os-release").read_text(encoding="utf-8"))

    def test_wrong_etc_symlink_fails_without_changing_original(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, _ = self.make_root(parent)
            (root / "etc/os-release").unlink()
            (root / "etc/os-release").symlink_to("/etc/debian_version")

            result = self.run_hook(root, bin_dir, log)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("unexpected symlink target", result.stderr)
            self.assertIn("ID=debian", (root / "usr/lib/os-release").read_text(encoding="utf-8"))

    def test_missing_original_file_fails_without_creating_identity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            parent = Path(temp_dir)
            root, bin_dir, log, _ = self.make_root(parent)
            (root / "usr/lib/os-release").unlink()

            result = self.run_hook(root, bin_dir, log)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("regular /usr/lib/os-release", result.stderr)
            self.assertFalse((root / "usr/lib/os-release.debian").exists())


if __name__ == "__main__":
    unittest.main()
