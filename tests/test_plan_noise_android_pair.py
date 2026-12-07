import argparse
import hashlib
from pathlib import Path
import shlex
import tempfile
import unittest
from unittest.mock import patch

from tools import plan_noise_android_pair as planner


def sha(data):
    return hashlib.sha256(data).hexdigest()


class NoisePairPlanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        android = root / "arm 64; test"
        linux = root / "Linux probe 'not-run'"
        android.write_bytes(b"synthetic Android evidence")
        linux.write_bytes(b"synthetic Linux evidence")
        linux.chmod(0o700)
        self.args = argparse.Namespace(
            android_binary=android, linux_binary=linux,
            linux_sha256=sha(linux.read_bytes()), interface="lan0",
            linux_address="192.168.53.20", android_address="192.168.53.21",
            port=4410, pair_profile="legacy-v1", android_serial="Example123", android_abi="arm64-v8a", android_api=34,
        )
        self.row = {"ifname": "lan0", "flags": ["UP"], "addr_info": [
            {"family": "inet", "local": "192.168.53.20", "prefixlen": 24, "scope": "global"},
        ]}
        marker = patch.object(planner, "ANDROID_SHA", sha(android.read_bytes()))
        marker.start()
        self.addCleanup(marker.stop)

    def plan(self, route=None, **overrides):
        args = argparse.Namespace(**(vars(self.args) | overrides))
        return planner.make_plan(args, [self.row], route)

    def test_explicit_scoped_plan_and_quoting(self):
        plan = self.plan()
        self.assertIn("no commands executed", plan["scope"])
        commands = plan["commands"]
        push = shlex.split(commands["stage_after_confirming_unused"])
        self.assertEqual(push, ["adb", "-s", "Example123", "push",
                                str(self.args.android_binary), planner.DEVICE_PATH])
        listen = shlex.split(commands["linux_listener"])
        self.assertEqual(listen[-3:], [str(self.args.linux_binary), "square-listen",
                                      "/ip4/192.168.53.20/tcp/4410"])
        self.assertEqual(plan["expected"]["positive"]["android"], "SQUARE_OK 49")
        self.assertEqual(plan["pairing"]["max_line_bytes_including_line_ending"], 512)
        self.assertEqual(plan["pairing"]["server_after_pairing_seconds"], 30)
        self.assertEqual(plan["pairing"]["client_after_pairing_seconds"], 8)
        self.assertTrue(all(shlex.split(s)[1:3] == ["-s", "Example123"]
                            for k, s in commands.items() if k != "linux_listener"))

    def test_wrong_targets_rejected(self):
        for address in ("192.168.53.20", "192.168.54.10", "192.168.53.0",
                        "192.168.53.255", "127.0.0.1", "8.8.8.8", "::1"):
            with self.subTest(address=address), self.assertRaises(ValueError):
                self.plan(android_address=address)
        for kwargs in ({"interface": "other0"}, {"android_serial": "127.0.0.1:5555"},
                       {"android_serial": "-d"}, {"port": 0}, {"port": 65536},
                       {"android_api": 25}, {"android_abi": "x86_64"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(planner.PlanError):
                self.plan(**kwargs)

    def test_interface_down_missing_duplicate_or_excessively_broad(self):
        original = self.row["addr_info"][0]
        self.row["flags"] = []
        with self.assertRaises(planner.PlanError):
            self.plan()
        self.row["flags"] = ["UP"]
        for records in ([], [original, original], [original | {"prefixlen": 2}],
                        [original | {"prefixlen": True}], [original | {"scope": "host"}]):
            with self.subTest(records=records), self.assertRaises(planner.PlanError):
                self.row["addr_info"] = records
                self.plan()

    def test_explicit_source_bound_linux_route(self):
        row = {"dst": self.args.android_address, "from": self.args.linux_address,
               "dev": self.args.interface, "uid": 1000, "flags": [], "cache": []}
        self.assertEqual(self.plan(route=[row])["linux_route_check"], "snapshot_consistent")
        self.assertEqual(self.plan()["linux_route_check"], "not_provided")
        for bad in ([], [row, row], [None], [row | {"dev": "tun0"}],
                    [row | {"dst": "192.168.53.22"}], [row | {"from": "192.168.53.23"}],
                    [{k: v for k, v in row.items() if k != "from"}],
                    [row | {"gateway": "192.168.53.1"}], [row | {"nexthops": []}],
                    [row | {"type": "blackhole"}], [row | {"encap": {}}]):
            with self.subTest(bad=bad), self.assertRaises(planner.PlanError):
                self.plan(route=bad)

    def test_route_snapshot_bound(self):
        path = self.args.android_binary.parent / "route.json"
        path.write_bytes(b" " * 32769)
        with self.assertRaisesRegex(planner.PlanError, "32 KiB"):
            planner.read_snapshot(path)
        path.write_text('[{"dev": "lan0"}]', encoding="utf-8")
        self.assertEqual(planner.read_snapshot(path), [{"dev": "lan0"}])

    def test_exact_both_pins_and_regular_file(self):
        with self.assertRaisesRegex(planner.PlanError, "SHA-256"):
            self.plan(linux_sha256=sha(b"wrong Linux bytes"))
        with self.assertRaisesRegex(planner.PlanError, "regular"):
            self.plan(android_binary=self.args.android_binary.parent)
        self.args.android_binary.write_bytes(b"modified")
        with self.assertRaisesRegex(planner.PlanError, "SHA-256"):
            self.plan()

    def test_marker_profile_bindings_and_separate_phone_path(self):
        with patch.object(planner, "V2_ANDROID_SHA", planner.ANDROID_SHA), \
                patch.object(planner, "V2_LINUX_SHA", self.args.linux_sha256):
            result = self.plan(pair_profile="marker-v2")
            self.assertEqual(result["observation_schema_version"], 2)
            self.assertEqual(result["lab_revision"], planner.V2_LAB_REVISION)
            self.assertEqual(result["pins"], {
                "android": planner.V2_ANDROID_SHA, "linux": planner.V2_LINUX_SHA,
            })
            self.assertIn(planner.V2_DEVICE_PATH, result["commands"]["android_client"])
            self.assertNotEqual(planner.V2_DEVICE_PATH, planner.DEVICE_PATH)
            self.assertIn("UNLISTED_IDENTITY_DENIED", result["expected"]["negative"])
            with self.assertRaisesRegex(planner.PlanError, "fixed Linux"):
                self.plan(pair_profile="marker-v2", linux_sha256="0" * 64)
            self.args.android_binary.write_bytes(b"other build")
            with self.assertRaisesRegex(planner.PlanError, "SHA-256"):
                self.plan(pair_profile="marker-v2")

    def test_linux_executable_not_android(self):
        self.args.linux_binary.chmod(0o600)
        with self.assertRaisesRegex(planner.PlanError, "executable"):
            self.plan()
        self.args.android_binary.chmod(0o700)
        with self.assertRaisesRegex(planner.PlanError, "Android binary"):
            self.plan(linux_binary=self.args.android_binary, linux_sha256=planner.ANDROID_SHA)


if __name__ == "__main__":
    unittest.main()
