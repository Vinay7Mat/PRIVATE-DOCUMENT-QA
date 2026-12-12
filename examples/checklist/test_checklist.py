import unittest

from checklist import checklist

NOTICE = "Team\n\nMaya must submit forms by Friday.\nReturn keys."
FIRST = dict(line=3, action="submit forms", owner="Maya", deadline="Friday")
SECOND = dict(line=4, action="Return keys", owner="", deadline="")


def run_reader(*rows):
    return checklist(NOTICE, reader=lambda lines, model: list(rows))


class ChecklistTests(unittest.TestCase):
    def test_source_order_and_duplicates(self):
        report = run_reader(SECOND, FIRST, FIRST)
        self.assertEqual(report["skipped"], 0)
        a, b = report["items"]
        self.assertEqual(a, dict(FIRST, source=NOTICE.splitlines()[2]))
        self.assertEqual(b, dict(SECOND, source="Return keys.", owner=None, deadline=None))

    def test_reject_unsupported_fields(self):
        for change in [dict(owner="Leo"), dict(deadline="June"), dict(action="Return keys"),
                       dict(action=" "), dict(line=True), dict(line=0), dict(line=5), dict(owner=None)]:
            with self.subTest(change=change):
                result = run_reader(FIRST | change, SECOND)
                self.assertEqual(result["skipped"], 1)
                self.assertEqual([t["line"] for t in result["items"]], [4])

    def test_recover_verbatim_span(self):
        row = dict(SECOND, action="return keys", owner="none", deadline="N/A")
        result = checklist("Title\n\n\nPlease return the keys.", reader=lambda *_: [row])
        item = result["items"][0]
        self.assertEqual(item["action"], "return the keys")
        self.assertIsNone(item["owner"])
        self.assertIsNone(item["deadline"])

    def test_empty(self):
        self.assertEqual(run_reader(), {"items": [], "skipped": 0})

    def test_bad_response(self):
        with self.assertRaises(ValueError):
            checklist(NOTICE, reader=lambda *_: {})

    def test_input_limits_before_inference(self):
        for bad in [" ", "a" * 4001, "x\n" * 61]:
            with self.assertRaises(ValueError):
                checklist(bad, reader=lambda *_: self.fail("unexpected inference"))

