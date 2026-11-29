"""#66: stage 6 runs the canon contradiction scan after each digestion, inside the unit-first scope."""
import offline_guard  # noqa: F401
import unittest
from unittest.mock import patch

import stage_store
import subject_contract as sc


class Scan(unittest.TestCase):
    def store(self):
        st = stage_store.StageStore.__new__(stage_store.StageStore)
        st.dsn, st.host, st.contra = 'dsn', 'h', 'CONTRA'
        st.paid = type('P', (), {'scope': None})()
        return st

    def test_scan_calls_the_canon_scan_with_the_contradiction_judge(self):
        seen = []
        def fake(dsn, unit_id, judge, **kw):
            seen.append((dsn, unit_id, judge, sc._UNIT_FIRST.get(), kw)); return {'scanned': 1, 'contradictions': 0, 'evidence_needed': 0}
        st = self.store()
        with patch('store_pg.scan_contradictions', fake):
            self.assertEqual(st.scan('u1')['scanned'], 1)
        self.assertEqual(seen, [('dsn', 'u1', 'CONTRA', True, {})])
        self.assertEqual(st.paid.scope, 'u1')
        self.assertFalse(sc._UNIT_FIRST.get())


class RunStoreOrder(unittest.TestCase):
    def test_scan_follows_digest_and_report_has_audit(self):
        import stagewise
        calls = []
        class Fake:
            def install(self, rows): return {}
            def record(self, uid, fact): calls.append(('record', uid)); return 'e-' + uid
            def digest(self, uid, domain): calls.append(('digest', uid)); return {}
            def scan(self, uid): calls.append(('scan', uid)); return {'scanned': 1, 'contradictions': 1, 'evidence_needed': 0}
            def audit(self): return {'ledger': {'absorbed': 1}}
            def find(self, text, k): return []
        import importlib, sys
        sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[2] / 'core' / 'tests'))
        base = importlib.import_module('test_stagewise_store_offline')
        g, p, e = base.reports()
        rep = stagewise.run_store(Fake(), g, p, e, host='h')
        order = [c for c in calls if c[1] == calls[0][1]]
        self.assertEqual([c[0] for c in order], ['record', 'digest', 'scan'])
        self.assertEqual(rep['audit'], {'ledger': {'absorbed': 1}})
        self.assertEqual(rep['summary']['contradictions'], rep['summary']['stored'])


if __name__ == '__main__':
    unittest.main()
