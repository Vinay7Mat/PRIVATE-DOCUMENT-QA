import unittest

from benchmark import CASES, benchmark, score


class BenchmarkTests(unittest.TestCase):
    def test_duplicates_and_wrong_owner(self):
        item = dict(line=1, action="Send forms", owner="Lee", deadline=None)
        expected = [(1, "Send forms", "Lee", None)]
        self.assertEqual(score([item, item], expected), (1, 1, 0))
        self.assertEqual(score([dict(item, owner=None)], expected), (0, 1, 1))

    def test_no_tasks(self):
        self.assertEqual(score([], []), (0, 0, 0))

    def test_warmup_excluded(self):
        calls = []

        def fake(text, model):
            calls.append(model)
            return {"items": [], "skipped": 0}

        report = benchmark("fake", 2, fake)
        self.assertEqual(len(calls), 1 + 2 * len(CASES))
        self.assertEqual(len(report["runs"]), 2 * len(CASES))
        self.assertEqual(report["missed"], 2 * sum(len(case[2]) for case in CASES))
        self.assertEqual(report["f1"], 0)
