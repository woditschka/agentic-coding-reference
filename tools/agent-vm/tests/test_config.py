import json
import pathlib
import tempfile
import unittest

import agent_vm_config as config

from tests.marks import parallel_safe

suite_mark = parallel_safe

TOOL = pathlib.Path(__file__).resolve().parent.parent
ALLOW = 'allow = ["api.anthropic.com"]'


class PolicyFile(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "claude-vm.toml"
            path.write_text(text)
            return config.load_policy(path)

    def test_the_shipped_file_is_valid_and_copies_no_hooks(self):
        policy = config.load_policy(TOOL / "claude-vm.toml")
        self.assertIn("api.anthropic.com", policy.allow)
        self.assertFalse(policy.copy_hooks)

    def test_a_misspelled_entry_is_refused_by_name(self):
        for text in (
            f"[egress]\n{ALLOW}\nalow = []",
            f"[egres]\n{ALLOW}",
            f"[egress]\n{ALLOW}\n[claude]\nhooks = true",
        ):
            with (
                self.subTest(text=text),
                self.assertRaisesRegex(config.ConfigError, "unknown entry"),
            ):
                self.read(text)

    def test_an_entry_that_is_no_host_is_refused(self):
        for host in (
            "",
            "*",
            "1.1.1.1",
            "https://x.com",
            "x.com:443",
            "a b",
            ".com",
            "x\\n.com",
        ):
            with self.subTest(host=host), self.assertRaises(config.ConfigError):
                self.read(f'[egress]\nallow = ["api.anthropic.com", "{host}"]')

    def test_a_policy_without_claudes_own_host_is_refused(self):
        with self.assertRaisesRegex(config.ConfigError, "api.anthropic.com"):
            self.read('[egress]\nallow = ["example.com"]')

    def test_a_quoted_switch_is_refused(self):
        with self.assertRaises(config.ConfigError):
            self.read(f'[egress]\n{ALLOW}\n[claude]\ncopy_hooks = "false"')


class DerivedFiles(unittest.TestCase):
    def setUp(self):
        policy = config.Policy(("api.anthropic.com", "raw.example.com", ".example.com"))
        dockerfile = (TOOL.parent / "agent-dev/Dockerfile").read_text()
        self.files = config.policy_files(policy, "text", dockerfile)

    def test_the_proxy_listens_on_this_machine_alone(self):
        ports = [
            line
            for line in self.files["squid.conf"].splitlines()
            if line.startswith("http_port")
        ]
        self.assertEqual(ports, ["http_port 127.0.0.1:3128"])

    def test_the_proxy_refuses_a_name_before_it_resolves_one(self):
        rules = self.files["squid.conf"].splitlines()
        self.assertLess(
            rules.index("http_access deny !allowed"),
            rules.index("http_access deny to_private"),
        )
        self.assertEqual(rules[-1], "http_access deny all")

    def test_a_host_its_domain_covers_is_listed_once(self):
        self.assertEqual(
            self.files["allowlist.txt"], "api.anthropic.com\n.example.com\n"
        )

    def test_the_sandbox_gets_the_same_hosts_and_stays_closed(self):
        sandbox = json.loads(self.files["managed-settings.json"])["sandbox"]
        self.assertEqual(
            sandbox["network"]["allowedDomains"],
            ["api.anthropic.com", "raw.example.com", "example.com", "*.example.com"],
        )
        self.assertTrue(sandbox["enabled"])
        self.assertTrue(sandbox["failIfUnavailable"])
        self.assertFalse(sandbox["allowUnsandboxedCommands"])
        self.assertTrue(sandbox["network"]["allowManagedDomainsOnly"])

    def test_every_tool_version_comes_from_the_dockerfile(self):
        for name in config.VERSION_PATTERNS:
            with self.subTest(name=name):
                self.assertRegex(
                    self.files["versions.env"], rf"(?m)^{name}=v?[\dA-F.]+$"
                )

    def test_a_version_named_twice_differently_is_refused(self):
        with self.assertRaisesRegex(config.ConfigError, "2 versions for JAVA_MAJOR"):
            config.tool_versions(
                "java-25-amazon-corretto-jdk java-26-amazon-corretto-jdk"
            )


class MachinesFile(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "hosts.toml"
            path.write_text(text)
            return config.load_machines(path)

    def test_the_shipped_file_names_one_vm_of_this_mac(self):
        machine = config.load_machines(TOOL / "hosts.toml").pick(None)
        self.assertEqual((machine.name, machine.kind), ("claude-vm", "parallels"))
        self.assertIsNone(machine.cpus)

    def test_a_name_that_could_leave_its_folder_or_its_line_is_refused(self):
        for name in ("../x", "a/b", "A", "x y", "-x", "x\\ny", "x-admin", "*"):
            with self.subTest(name=name), self.assertRaises(config.ConfigError):
                self.read(f'[machines."{name}"]\ntype = "parallels"')

    def test_an_address_that_is_an_option_or_a_second_line_is_refused(self):
        for address in ("-oProxyCommand=x", "a\\n  ProxyCommand x", "a b", "", "%h"):
            with self.subTest(address=address), self.assertRaises(config.ConfigError):
                self.read(f'[machines.x]\ntype = "ssh"\naddress = "{address}"')

    def test_a_size_that_is_no_number_or_too_small_is_refused(self):
        for value in ("true", '"8"', "0", "-1", "1.5"):
            with self.subTest(value=value), self.assertRaises(config.ConfigError):
                self.read(f'[machines.x]\ntype = "parallels"\ncpus = {value}')

    def test_a_machine_the_file_does_not_name_is_refused(self):
        machines = self.read('[machines.x]\ntype = "parallels"')
        with self.assertRaisesRegex(config.ConfigError, "names no machine 'y'"):
            machines.pick("y")
