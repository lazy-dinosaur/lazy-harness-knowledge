"""p2-ov-write-2 defect: stage 4 saves each written unit and a resumed run reuses them without a new call."""
import offline_guard  # noqa: F401
import unittest

import stagewise as sw
import test_stagewise_offline as base


def chain():
    case = base.StagewiseWriting()
    return case.chain()


class WriteResume(unittest.TestCase):
    def test_full_resume_reuses_every_unit(self):
        ports, extract, place = chain()
        saved = []
        first = sw.run_write(ports, place, extract, on_row=saved.append)
        self.assertEqual(len(saved), len([r for r in place['rows'] if not r.get('held')]))
        class NoCalls:
            def __getattr__(self, name):
                if name in ('writer', 'model', 'ask', 'choose'):
                    raise AssertionError('a resumed unit was sent again: ' + name)
                return getattr(ports, name)
        resumed = sw.run_write(ports, place, extract, resume_rows={r['unit_id']: r for r in saved})
        self.assertEqual(resumed['rows'], first['rows'])
        self.assertEqual(resumed['sha'], first['sha'])

    def test_partial_resume_writes_only_the_rest(self):
        ports, extract, place = chain()
        saved = []
        sw.run_write(ports, place, extract, on_row=saved.append)
        again = []
        sw.run_write(ports, place, extract, resume_rows={saved[0]['unit_id']: saved[0]}, on_row=again.append)
        self.assertEqual([r['unit_id'] for r in again], [r['unit_id'] for r in saved[1:]])


if __name__ == '__main__':
    unittest.main()
