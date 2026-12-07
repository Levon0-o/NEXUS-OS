import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERIFIER = ROOT / "scripts/verify-iso-contents.sh"
REQUIRED_TOOLS = ("mksquashfs", "unsquashfs", "xorriso")


@unittest.skipUnless(
    all(shutil.which(tool) for tool in REQUIRED_TOOLS),
    "SquashFS and ISO tools are unavailable",
)
class IsoContentsVerificationTests(unittest.TestCase):
    def make_iso(self, directory: Path, *, valid_identity: bool = True) -> Path:
        rootfs = directory / "rootfs"
        (rootfs / "usr/lib").mkdir(parents=True)
        (rootfs / "etc").mkdir(parents=True)

        identity = (
            'NAME="NEXUS OS"\n'
            'PRETTY_NAME="NEXUS OS 0.1.0"\n'
            'ID=nexus\n'
            'ID_LIKE=debian\n'
            'VERSION="0.1.0 (Trixie)"\n'
            'VERSION_ID=0.1.0\n'
            'VERSION_CODENAME=trixie\n'
            'DEBIAN_CODENAME=trixie\n'
        )
        if not valid_identity:
            identity = identity.replace("ID=nexus\n", "ID=debian\n")

        (rootfs / "usr/lib/os-release").write_text(identity, encoding="utf-8")
        (rootfs / "usr/lib/os-release.debian").write_text(
            'NAME="Debian GNU/Linux"\nID=debian\nVERSION_ID=13\n',
            encoding="utf-8",
        )
        (rootfs / "etc/os-release").symlink_to("../usr/lib/os-release")

        squashfs = directory / "filesystem.squashfs"
        subprocess.run(
            [
                "mksquashfs",
                str(rootfs),
                str(squashfs),
                "-noappend",
                "-no-progress",
                "-processors",
                "1",
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

        iso_root = directory / "iso-root"
        live_dir = iso_root / "live"
        live_dir.mkdir(parents=True)
        shutil.copy2(squashfs, live_dir / "filesystem.squashfs")
        iso = directory / "synthetic-nexus.iso"
        subprocess.run(
            [
                "xorriso",
                "-as",
                "mkisofs",
                "-quiet",
                "-R",
                "-o",
                str(iso),
                str(iso_root),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )
        return iso

    def run_verifier(self, iso: Path):
        return subprocess.run(
            [str(VERIFIER), str(iso)],
            check=False,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_valid_iso_has_nexus_identity_and_preserved_debian_metadata(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            iso = self.make_iso(Path(temp_dir))
            result = self.run_verifier(iso)

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("NEXUS ISO identity verified", result.stdout)

    def test_iso_with_debian_id_instead_of_nexus_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            iso = self.make_iso(Path(temp_dir), valid_identity=False)
            result = self.run_verifier(iso)

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ID=nexus", result.stderr)


if __name__ == "__main__":
    unittest.main()
