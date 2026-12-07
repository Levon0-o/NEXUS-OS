from pathlib import Path
import sysconfig
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1]
INCLUDES = ROOT / "config/includes.chroot"
CALAMARES = INCLUDES / "etc/calamares"
PACKAGES = (ROOT / "config/package-lists/nexus.list.chroot").read_text(encoding="utf-8")


class InstallerConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings = yaml.safe_load(
            (CALAMARES / "settings.conf").read_text(encoding="utf-8")
        )
        cls.partition = yaml.safe_load(
            (CALAMARES / "modules/partition.conf").read_text(encoding="utf-8")
        )
        cls.welcome = yaml.safe_load(
            (CALAMARES / "modules/welcome.conf").read_text(encoding="utf-8")
        )
        cls.branding = yaml.safe_load(
            (CALAMARES / "branding/nexus/branding.desc").read_text(encoding="utf-8")
        )

    def test_installer_packages_are_in_the_image(self):
        packages = {line.strip() for line in PACKAGES.splitlines() if line.strip() and not line.lstrip().startswith("#")}
        self.assertIn("calamares", packages)
        self.assertIn("calamares-settings-debian", packages)

    def test_calamares_sequence_contains_debian_live_install_modules(self):
        sequence = self.settings["sequence"]
        self.assertEqual(len(sequence), 3)
        self.assertIn("partition", sequence[0]["show"])
        self.assertIn("summary", sequence[0]["show"])
        execution = sequence[1]["exec"]
        for module in (
            "partition", "mount", "unpackfs", "sources-media",
            "machineid", "fstab", "users", "displaymanager",
            "networkcfg", "bootloader-config", "grubcfg", "bootloader",
            "packages", "initramfs", "sources-media-unmount",
            "sources-final", "umount",
        ):
            self.assertIn(module, execution)
        self.assertEqual(sequence[2]["show"], ["finished"])


    def test_every_configured_module_has_an_installed_descriptor(self):
        multiarch = sysconfig.get_config_var("MULTIARCH")
        module_roots = []
        if multiarch:
            module_roots.append(
                Path("/usr/lib") / multiarch / "calamares" / "modules"
            )
        module_roots.append(Path("/usr/lib/calamares/modules"))

        configured_modules = set()
        for phase in self.settings["sequence"]:
            for phase_type in ("show", "exec"):
                configured_modules.update(phase.get(phase_type, []))

        missing = sorted(
            module
            for module in configured_modules
            if not any(
                (root / module / "module.desc").is_file()
                for root in module_roots
            )
        )
        self.assertEqual(
            missing,
            [],
            "Configured Calamares modules are missing installed module.desc files: "
            + ", ".join(missing),
        )

    def test_install_requires_confirmation_and_normal_chroot_mode(self):
        self.assertIs(self.settings["prompt-install"], True)
        self.assertIs(self.settings["dont-chroot"], False)
        self.assertIs(self.settings["oem-setup"], False)
        self.assertEqual(self.settings["branding"], "nexus")
        self.assertEqual(self.settings["uploadServer"]["type"], "none")

    def test_partitioning_has_no_preselected_destructive_action(self):
        self.assertEqual(self.partition["initialPartitioningChoice"], "none")
        self.assertEqual(self.partition["userSwapChoices"], ["none"])
        self.assertEqual(self.partition["initialSwapChoice"], "none")
        self.assertEqual(self.partition["defaultFileSystemType"], "ext4")
        self.assertEqual(self.partition["luksGeneration"], "luks1")
        self.assertTrue(self.partition["allowManualPartitioning"])

    def test_installer_branding_is_nexus(self):
        strings = self.branding["strings"]
        self.assertEqual(self.branding["componentName"], "nexus")
        self.assertEqual(strings["productName"], "NEXUS OS")
        self.assertEqual(strings["bootloaderEntryName"], "NEXUS OS")
        self.assertEqual(self.branding["uploadServer"]["type"], "none")
        self.assertEqual(
            self.branding["images"],
            {
                "productIcon": "nexus-mark.svg",
                "productLogo": "nexus-mark.svg",
                "productWelcome": "nexus-default.webp",
            },
        )
        branding_dir = CALAMARES / "branding/nexus"
        for image_name in self.branding["images"].values():
            self.assertTrue((branding_dir / image_name).is_file(), image_name)
        self.assertEqual(
            self.branding["slideshow"],
            ["/usr/share/backgrounds/nexus/nexus-default.webp"],
        )
        self.assertTrue(
            (INCLUDES / "usr/share/backgrounds/nexus/nexus-default.webp").is_file()
        )

    def test_live_package_cleanup_module_is_scheduled(self):
        self.assertIn("calamares-settings-debian", PACKAGES)
        self.assertIn("packages", self.settings["sequence"][1]["exec"])

    def test_unattended_upgrades_are_not_enabled_by_package_selection(self):
        packages = {line.strip() for line in PACKAGES.splitlines() if line.strip() and not line.lstrip().startswith("#")}
        self.assertNotIn("unattended-upgrades", packages)

    def test_package_owned_installer_launcher_is_rebranded(self):
        launcher = INCLUDES / "usr/share/applications/calamares-install-debian.desktop"
        self.assertTrue(launcher.is_file())
        content = launcher.read_text(encoding="utf-8")
        self.assertIn("Name=Install NEXUS OS", content)
        self.assertIn("Exec=pkexec calamares", content)
        self.assertFalse((INCLUDES / "usr/bin/nexus-installer").exists())
        self.assertFalse((INCLUDES / "usr/share/applications/nexus-installer.desktop").exists())


if __name__ == "__main__":
    unittest.main()
