import copy
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import agent_bridge as ab

FIXTURE_FILE = HERE / "fixtures" / "fixtures.json"


def load_fixture():
    with open(FIXTURE_FILE, encoding="utf-8") as f:
        return json.load(f)


def get_project(fx, project_id):
    return next(p for p in fx["projects"] if p["projectId"] == project_id)


def make_creator(creator_id, **changes):
    data = {
        "creatorId": creator_id,
        "platform": "TikTok",
        "region": "US",
        "language": "en",
        "skinTone": "fair",
        "followerCount": 20000,
        "avgViews": 5000,
        "gender": "female",
        "hasContact": True,
        "email": creator_id + "@example.com",
    }
    data.update(changes)
    return data


def section_of(report, obj):
    current = None
    for line in report.splitlines():
        if line.startswith("【") and line.endswith("】"):
            current = line[1:-1]
        elif line == "对象：" + obj:
            return current
    return None


class TestFilterCreators(unittest.TestCase):
    def test_filters_fixture_and_keeps_order(self):
        fx = load_fixture()
        ids = [c["creatorId"] for c in ab.filter_creators(fx["creators"], fx["criteria"])]
        self.assertEqual(ids, ["c010", "c003", "c004", "c001", "c009"])

    def test_requires_contact_and_breaks_ties_by_id(self):
        creators = [
            make_creator("b", hasContact=False),
            make_creator("z", followerCount=30000),
            make_creator("a", followerCount=30000),
            make_creator("c", followerCount=10000),
        ]
        got = ab.filter_creators(creators, {"platform": "TikTok"})
        self.assertEqual([c["creatorId"] for c in got], ["a", "z", "c"])


class TestPlanInviteBatch(unittest.TestCase):
    def test_batch_statuses(self):
        fx = load_fixture()
        res = ab.plan_invite_batch(fx["creators"], get_project(fx, "p1"),
                                   ["c001", "c003", "c004", "c010", "c001", "c009"])
        rows = [(r["creatorId"], r["status"], r.get("reason")) for r in res["rows"]]
        self.assertEqual(rows, [
            ("c001", "queued", None),
            ("c003", "queued", None),
            ("c004", "duplicate", "duplicate_email"),
            ("c010", "skipped", "no_email"),
            ("c001", "duplicate", "duplicate_in_request"),
            ("c009", "queued", None),
        ])

    def test_expired_project_skips_every_row(self):
        fx = load_fixture()
        res = ab.plan_invite_batch(fx["creators"], get_project(fx, "p2"), ["c001", "c009"])
        self.assertEqual([(r["status"], r["reason"]) for r in res["rows"]],
                         [("skipped", "project_expired"), ("skipped", "project_expired")])

    def test_project_without_content_skips_every_row(self):
        fx = load_fixture()
        res = ab.plan_invite_batch(fx["creators"], get_project(fx, "p3"), ["c001", "c009"])
        self.assertEqual([(r["status"], r["reason"]) for r in res["rows"]],
                         [("skipped", "no_content"), ("skipped", "no_content")])

    def test_email_cap_and_row_cap(self):
        creators = [make_creator("x%03d" % i) for i in range(205)]
        ids = [c["creatorId"] for c in creators]
        res = ab.plan_invite_batch(creators, {"projectId": "p", "hasContent": True}, ids)
        queued = [r for r in res["rows"] if r["status"] == "queued"]
        capped = [r for r in res["rows"] if r.get("reason") == "batch_cap_exceeded"]
        self.assertEqual(len(queued), 200)
        self.assertEqual(len(capped), 5)
        self.assertEqual(res["rows"][200]["reason"], "batch_cap_exceeded")

        res2 = ab.plan_invite_batch(creators, {"projectId": "p", "hasContent": True}, ids + ["extra"] * 796)
        self.assertFalse(res2["ok"])
        self.assertEqual(res2["reason"], "over_1000_rows")


class TestCheckNegotiation(unittest.TestCase):
    def test_aligned_and_mismatched_deliverables(self):
        fx = load_fixture()
        th1, th2 = fx["negotiation_threads"]
        self.assertTrue(ab.check_negotiation_items(th1["deliverables"], th1["negotiationItems"])["aligned"])
        bad = ab.check_negotiation_items(th2["deliverables"], th2["negotiationItems"])
        self.assertFalse(bad["aligned"])
        self.assertTrue(any("数量" in b for b in bad["blockers"]))


class TestReport(unittest.TestCase):
    def test_sections_and_entry_placement(self):
        fx = load_fixture()
        rep, err = ab.build_artifacts(fx, mode="mock")
        for cat in ab.CATEGORY_ORDER:
            self.assertIn("【" + cat + "】", rep)
        self.assertEqual(section_of(rep, "creator:c001"), "可推进")
        self.assertEqual(section_of(rep, "invite_result:c004"), "需补信息")
        self.assertEqual(section_of(rep, "thread:th001"), "需人确认")
        self.assertEqual(section_of(rep, "invite_result:c005"), "越权拒绝")
        self.assertEqual(section_of(rep, "invite_result:c009"), "成本受限")
        self.assertIn("type=json_parse", err)
        self.assertIn("type=missing_field", err)

    def test_deterministic(self):
        fx = load_fixture()
        self.assertEqual(ab.build_artifacts(fx), ab.build_artifacts(fx))

    def test_missing_field_isolated(self):
        fx = copy.deepcopy(load_fixture())
        fx["creators"].append({"creatorId": "bad1", "platform": "TikTok"})
        rep, err = ab.build_artifacts(fx)
        self.assertIn("type=missing_field object=bad1", err)
        self.assertEqual(section_of(rep, "creator:c001"), "可推进")
        self.assertEqual(section_of(rep, "invite_result:c005"), "越权拒绝")

    def test_call_tool_unknown(self):
        with self.assertRaises(ab.ToolError):
            ab.call_tool("nope", {}, fixture={})

    def test_call_tool_mock_screen(self):
        fx = load_fixture()
        res = ab.call_tool("screen_creators", fx["criteria"], fixture=fx)
        self.assertEqual([c["creatorId"] for c in res["creators"]], ["c010", "c003", "c004", "c001", "c009"])


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env.pop("AGENT_BRIDGE_BASE_URL", None)
        env.pop("AGENT_BRIDGE_TOKEN", None)
        return subprocess.run(
            [sys.executable, str(HERE / "agent_bridge.py"), *args],
            capture_output=True, text=True, encoding="utf-8", env=env,
        )

    def test_invalid_mode_exits_1(self):
        cp = self.run_cli(str(FIXTURE_FILE), "badmode")
        self.assertEqual(cp.returncode, 1)
        self.assertIn("运行失败", cp.stderr)

    def test_https_without_env_reports_message(self):
        cp = self.run_cli(str(FIXTURE_FILE), "https")
        self.assertEqual(cp.returncode, 1)
        self.assertIn("缺少 AGENT_BRIDGE_BASE_URL", cp.stderr)


if __name__ == "__main__":
    unittest.main()
