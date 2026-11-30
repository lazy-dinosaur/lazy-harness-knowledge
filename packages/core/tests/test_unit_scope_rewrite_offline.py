"""#78 (user option A): the unit-scope signal triggers one rewrite and never a HOLD; a failed scope-only rewrite keeps the original."""
import offline_guard  # noqa: F401
import unittest

import stagewise as sw
import test_place_write_offline as previous
import test_stagewise_offline as base


class ScopeFake(previous.Fake):
    def __init__(self, *a, scope=(0.9, 0.2), **k):
        super().__init__(*a, **k); self.scope = list(scope); self.asked = 0
    def ask(self, state, texts, question):
        if question == sw.UNIT_SCOPE_QUESTION:
            self.asked += 1
            return [self.scope[0] if self.asked == 1 else self.scope[-1]]
        return super().ask(state, texts, question)


def chain(fake):
    ports = fake.ports()
    extract = sw.approve(sw.run_extract(ports, [base.RECORD], host='fake-host'), 'u1')
    place = sw.approve(sw.run_place(ports, extract, base.BASE), 'u2')
    write = sw.approve(sw.run_write(ports, place, extract), 'u3')
    return ports, extract, place, write


class UnitScope(unittest.TestCase):
    def setUp(self):
        import shutil, tempfile
        from pathlib import Path
        self.home = tempfile.mkdtemp(prefix='stagewise-test-', dir=Path(sw.__file__).parent)
        self.addCleanup(shutil.rmtree, self.home, True)

    def test_flag_rewrites_once_and_is_not_a_hold(self):
        fake = ScopeFake(base.TEXT, scope=(0.9, 0.2))
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False)
        first = ground['rows'][0]
        self.assertTrue(first['rewritten'])
        self.assertIsNone(first['held'])
        self.assertNotIn('unit_scope_advice', first)

    def test_still_flagged_after_rewrite_is_advice_only(self):
        fake = ScopeFake(base.TEXT, scope=(0.9, 0.95))
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False)
        self.assertTrue(all(r['held'] is None for r in ground['rows'] if 'fact' in r))
        self.assertTrue(any('unit_scope_advice' in r for r in ground['rows']))


if __name__ == '__main__':
    unittest.main()
