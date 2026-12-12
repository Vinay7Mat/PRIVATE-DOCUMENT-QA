import unittest

from notice_reader import DEMO, suggest


class NoticeTests(unittest.TestCase):
    def test_quote(self):
        self.assertEqual(suggest(DEMO, "test", lambda *_: 3),
                         "Suggested action (line 3): Upgrade Calendar Sync to 2.4 before Monday.")

    def test_abstain(self):
        for number in (0, 1):
            self.assertIn("No action", suggest(DEMO, "test", lambda *_: number))

    def test_invalid(self):
        for number in (True, -1, 5, "3"):
            with self.assertRaises(ValueError):
                suggest(DEMO, "test", lambda *_: number)
