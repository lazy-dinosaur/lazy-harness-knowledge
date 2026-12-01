"""p2-s7-1 (user option A): stage 5 runs the ledger's verbatim claim check (E_CLAIM_QUOTE) so the single rewrite can fix it."""
import offline_guard  # noqa: F401
import shutil, tempfile, unittest
from pathlib import Path

import runner
import stagewise as sw
import test_place_write_offline as previous
import test_stagewise_offline as base
from test_unit_scope_rewrite_offline import chain


class Leaky(previous.Fake):
    """The first write adds an identifier from nowhere; the rewrite (when allowed) drops it."""
    def __init__(self, *a, fix=True, **k):
        super().__init__(*a, **k); self.fix = fix; self.rewrites = []
    def model(self, name, packet, task):
        out = super().model(name, packet, task)
        if name.startswith('rewrite-'):
            self.rewrites.append(packet.get('errors'))
            if self.fix:
                return out
        if isinstance(out.get('fact'), str):
            out['fact'] = out['fact'].rstrip('.') + ' (ZZ_FLAG9 기준).'
        return out


class ClaimQuote(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix='stagewise-test-', dir=Path(sw.__file__).parent)
        self.addCleanup(shutil.rmtree, self.home, True)

    def test_helper(self):
        self.assertEqual(runner.claim_quote_missing('IF `a.b` THEN ZZ_FLAG9 된다', 'a.b 있음'), ['ZZ_FLAG9'])
        self.assertEqual(runner.claim_quote_missing('`a.b` 된다', 'x a.b'), [])

    def test_absent_identifier_triggers_the_rewrite(self):
        fake = Leaky(base.TEXT)
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False, unit_scope_check=False)
        done = [r for r in ground['rows'] if r.get('rewritten')]
        self.assertTrue(done)
        self.assertTrue(any(e.get('code') == 'E_CLAIM_QUOTE' for errs in fake.rewrites for e in (errs or [])))
        for r in done:
            self.assertNotIn('ZZ_FLAG9', r['fact']['fact']); self.assertIsNone(r['held'])

    def test_still_absent_after_rewrite_is_held_at_stage_5(self):
        fake = Leaky(base.TEXT, fix=False)
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False, unit_scope_check=False)
        held = [r for r in ground['rows'] if r.get('held')]
        self.assertTrue(held)
        self.assertTrue(all(any(e['code'] == 'E_CLAIM_QUOTE' for e in r['held']) for r in held))


if __name__ == '__main__':
    unittest.main()
