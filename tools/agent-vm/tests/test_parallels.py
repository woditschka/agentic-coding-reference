import copy
import unittest

import agent_vm_parallels as parallels
import connect
from agent_vm_show import StepError

from tests.marks import parallel_safe

suite_mark = parallel_safe

CLOSED_VM = {
    "Hardware": {
        "cpu": {"cpus": 6},
        "memory": {"size": "8192Mb"},
        "hdd0": {"size": "65536Mb"},
        "net0": {"type": "shared"},
    },
    "Host Shared Folders": {"enabled": False},
    "Host defined sharing": "Off",
    "Shared Profile": {"enabled": False},
    "SmartMount": {"enabled": False},
    "Shared Applications": {"enabled": False},
    "Miscellaneous Sharing": {"Shared clipboard mode": "off", "Shared cloud": "off"},
    "USB and Bluetooth": {
        "Automatic sharing cameras": "off",
        "Automatic sharing smart cards": "off",
    },
    "Advanced": {
        "Share host location": "off",
        "Public SSH keys synchronization": "off",
    },
    "GuestTools": {"state": "not_installed"},
}


class Isolation(unittest.TestCase):
    def test_a_closed_vm_has_no_open_door(self):
        self.assertEqual(parallels.open_doors(CLOSED_VM), [])

    def test_each_open_door_is_named(self):
        for name, path in parallels.DOORS.items():
            with self.subTest(name=name):
                opened = copy.deepcopy(CLOSED_VM)
                table = opened
                for key in path[:-1]:
                    table = table[key]
                table[path[-1]] = True if table[path[-1]] is False else "on"
                self.assertEqual(parallels.open_doors(opened), [name])

    def test_a_door_parallels_no_longer_describes_counts_as_open(self):
        found = parallels.open_doors({})
        for name in parallels.DOORS:
            with self.subTest(name=name):
                self.assertIn(name, found)

    def test_a_bridged_network_and_installed_tools_are_named(self):
        opened = copy.deepcopy(CLOSED_VM)
        opened["Hardware"]["net0"]["type"] = "bridged"
        opened["GuestTools"]["state"] = "installed"
        self.assertEqual(len(parallels.open_doors(opened)), 2)

    def test_a_second_network_card_is_named(self):
        opened = copy.deepcopy(CLOSED_VM)
        opened["Hardware"]["net1"] = {"type": "bridged"}
        self.assertEqual(len(parallels.open_doors(opened)), 1)


class Sizing(unittest.TestCase):
    def test_the_vm_gets_the_larger_part_and_the_mac_keeps_enough(self):
        self.assertEqual(
            parallels.proposed_size(14, 24, 345), parallels.Size(12, 16, 160)
        )
        self.assertEqual(
            parallels.proposed_size(10, 16, 1000), parallels.Size(8, 8, 256)
        )

    def test_a_small_mac_is_refused_with_its_numbers(self):
        with self.assertRaisesRegex(StepError, "8 GB memory"):
            parallels.proposed_size(8, 8, 500)

    def test_the_size_is_read_back_from_the_description(self):
        self.assertEqual(parallels.described_size(CLOSED_VM), parallels.Size(6, 8, 64))
        self.assertIsNone(parallels.described_size({}))


class Address(unittest.TestCase):
    def test_only_an_address_of_the_shared_network_is_dialled(self):
        listing = '[{"Network": {"ipAddresses": [{"ip": "%s"}]}}]'
        self.assertEqual(connect.shared_address(listing % "10.211.55.7"), "10.211.55.7")
        for address in ("192.168.1.4", "10.211.56.1", "127.0.0.1", "999.1.1.1"):
            with self.subTest(address=address):
                self.assertIsNone(connect.shared_address(listing % address))
