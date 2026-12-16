#!/usr/bin/env python3
"""Tests for check.plan (no network).  python3 check_test.py"""
import unittest

import check

SVC = [{"id": "inbox", "name": "Kasbo Inbox", "url": "x"}]


class Plan(unittest.TestCase):
    def test_first_run_up_is_quiet(self):
        nxt, inc, lines = check.plan(SVC, {"inbox": (True, "90 ms")}, {}, 100)
        self.assertEqual(nxt["inbox"]["state"], "up")
        self.assertEqual((inc, lines), ([], []))

    def test_down_then_up(self):
        st = {"inbox": {"name": "Kasbo Inbox", "state": "up", "since": 0}}
        st, inc, lines = check.plan(SVC, {"inbox": (False, "HTTP 503")}, st, 600)
        self.assertEqual(st["inbox"], {"name": "Kasbo Inbox", "state": "down", "since": 600})
        self.assertEqual(lines, ["🔴 Kasbo Inbox is DOWN: HTTP 503"])
        self.assertEqual(inc[0]["state"], "down")
        same, inc2, lines2 = check.plan(SVC, {"inbox": (False, "HTTP 503")}, st, 900)
        self.assertEqual((same, inc2, lines2), (st, [], []))
        st, inc, lines = check.plan(SVC, {"inbox": (True, "80 ms")}, st, 1800)
        self.assertEqual(lines, ["✅ Kasbo Inbox is back up (was down 20 min)"])
        self.assertEqual(st["inbox"]["state"], "up")


if __name__ == "__main__":
    unittest.main()
