import json
from pathlib import Path
import unittest
from unittest.mock import patch

import review


class ClassroomTests(unittest.TestCase):
    def setUp(self):
        self.cases = json.loads(Path(review.ROOT, "cases.json").read_text())

    def test_demo_score(self):
        rows = review.generate("demo", self.cases)["results"]
        self.assertEqual(sum(c["verified"] for c in rows), 6)
        self.assertEqual(sum(c["regression"] for c in rows), 0)
        self.assertEqual(sum(not c["changed"] for c in rows), 6)

    def test_broken_fix_detected(self):
        plans = {i: expected for i, _, _, expected, _ in self.cases}
        plans.update(N01=[], W04="team", L02=["event", "email"])
        with patch.object(review, "live", return_value=(plans, [], [])):
            rows = {c["id"]: c for c in review.generate("solo", self.cases)["results"]}
        self.assertFalse(rows["N01"]["verified"])
        for i in ("N01", "W04", "L02"):
            self.assertTrue(rows[i]["regression"])

    def test_no_fix_gets_no_credit(self):
        plans = {i: current for i, _, _, _, current in self.cases}
        with patch.object(review, "live", return_value=(plans, [], [])):
            rows = review.generate("solo", self.cases)["results"]
        self.assertFalse(any(c["verified"] for c in rows))

    def test_solo_and_swarm_call_counts(self):
        for mode, count in (("solo", 1), ("swarm", 3)):
            plans = {i: expected for i, _, _, expected, _ in self.cases}
            with patch.object(review, "model_call", return_value=(json.dumps(plans), {})) as call:
                run = review.generate(mode, self.cases)
                self.assertEqual(call.call_count, count)
                self.assertEqual(len(run["usage"]), count)
                for invocation in call.call_args_list:
                    self.assertNotIn('"expected":', json.dumps(invocation.args[2]))

    def test_missing_policy_rejected(self):
        with self.assertRaises(ValueError):
            review.validate({}, self.cases)


if __name__ == "__main__":
    unittest.main()
