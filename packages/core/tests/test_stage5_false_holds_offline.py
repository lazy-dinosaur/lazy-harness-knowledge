"""#78 stage 5 false holds: subset ranges accepted, unexplained Q2 verdict is advice; stage 5 resumes per unit."""
import offline_guard  # noqa: F401
import inspect
import unittest

import stagewise as sw
import writer_worker as ww


class Ranges(unittest.TestCase):
    def out(self, ranges):
        return {'fact': 'x', 'keywords': ['k'], 'source_ranges': ranges, 'reason': 'r'}

    def test_subset_is_replaced_by_bounds(self):
        got = ww.validate_output(self.out([[22, 22]]), 'write', [[21, 21], [22, 22]])
        self.assertEqual(got['source_ranges'], [[21, 21], [22, 22]])

    def test_line_outside_the_unit_still_fails(self):
        with self.assertRaises(ww.WriterFailure):
            ww.validate_output(self.out([[22, 23]]), 'write', [[21, 21], [22, 22]])


class Resume(unittest.TestCase):
    def test_run_ground_takes_resume_rows_and_on_row(self):
        params = inspect.signature(sw.run_ground).parameters
        self.assertIn('resume_rows', params); self.assertIn('on_row', params)


class Q2(unittest.TestCase):
    def test_empty_offender_is_advice(self):
        import source_grounding as sg
        src = inspect.getsource(sg)
        self.assertIn("status='advice-no-offender'", src)


if __name__ == '__main__':
    unittest.main()
