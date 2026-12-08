"""The guest door's record of whom it hung up on stays small, however many
addresses knock and however often."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import vnc  # noqa: E402


class RefusalsTest(unittest.TestCase):
    def test_one_line_a_minute_for_an_address(self):
        r = vnc.Refusals(kept=4, quiet=60)
        lines = [r.line("192.0.2.9", "not let in", t) for t in range(40)]
        self.assertEqual(sum(1 for l in lines if l), 1)
        self.assertIn("39 more since the last line", r.line("192.0.2.9", "not let in", 61))

    def test_keeps_count_for_no_more_addresses_than_it_may(self):
        r = vnc.Refusals(kept=4, quiet=60)
        lines = [r.line(f"192.0.2.{i}", "not let in", 1 + i / 1000) for i in range(200)]
        self.assertLessEqual(len(r.addresses), 4)
        written = [l for l in lines if l]
        # Four addresses on their own, then one line for all the rest.
        self.assertEqual(len(written), 5)
        self.assertIn("hung up on 1 connection from addresses it isn't counting", written[-1])
        # The rest are counted, and written together once the minute is over.
        later = r.line("198.51.100.1", "not let in", 62)
        self.assertIn("195 more from other addresses", later)
        self.assertLessEqual(len(r.addresses), 4)

    def test_forgets_an_address_once_its_minute_is_over_whatever_it_counted(self):
        r = vnc.Refusals(kept=4, quiet=60)
        for t in range(5):
            r.line("192.0.2.9", "not let in", t)
        self.assertEqual(r.addresses["192.0.2.9"][1], 4)
        line = r.line("192.0.2.10", "not let in", 61)
        self.assertNotIn("192.0.2.9", r.addresses)
        self.assertIn("4 more from other addresses", line)

    def test_a_steady_stream_of_new_addresses_stays_bounded(self):
        r = vnc.Refusals(kept=8, quiet=60)
        written = 0
        for i in range(20000):          # one new address every 10 ms for 200 s
            if r.line(f"2001:db8::{i:x}", "not let in", i / 100):
                written += 1
            self.assertLessEqual(len(r.addresses), 8)
        # Eight addresses plus one shared line in each minute, at most.
        self.assertLessEqual(written, (200 // 60 + 1) * 9)


if __name__ == "__main__":
    unittest.main()
