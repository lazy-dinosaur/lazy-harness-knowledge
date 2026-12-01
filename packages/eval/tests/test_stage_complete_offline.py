"""Stage 7 driver and reading check (user option A): chained sub-runs, caps carried, stop on the first failure."""
import offline_guard  # noqa: F401
import tempfile, unittest
from pathlib import Path

import stage_complete as sc
import stage_read as sr


def plan(**kw):
    p = {'run': 's7', 'records': [{'record_id': 'A', 'path': 'a.md', 'sha256': 'x'}], 'extracts_given': {'B': '/given/B.json'},
         'order': ['A', 'B'], 'base': '/base.json', 'questions': '/q.json', 'caps': {'sdk': 1, 'jev_http': 1, 'embedding_post': 1, 'embedding_inputs': 1},
         'stage_cash_cap_usd': 0.3, 'cash_cap_usd': 1.0, 'absolute_ceiling_usd': 5.6, 'prior_spent_usd': 3.9, 'jev_reserve_usd': 0.0347,
         'approval': 'user ok', 'passes': 2}
    p.update(kw); return p


class Driver(unittest.TestCase):
    def test_chain_order_caps_and_paths(self):
        seen = []
        def fake(sub, dry):
            seen.append(sub); return {'outcome': 'completed', 'accounting': {'cash_usd': 0.1}}
        with tempfile.TemporaryDirectory() as d:
            s = sc.run(plan(), run_stage=fake, state_home=d)
        self.assertEqual(s['outcome'], 'completed')
        self.assertEqual([x['stage'] for x in seen], list(sc.STAGES) * 2)
        self.assertEqual([r['record_id'] for r in seen[0]['records']], ['A'])  # only the fresh record is extracted
        self.assertEqual(seen[1]['extracts']['B'], '/given/B.json')
        self.assertTrue(seen[1]['extracts']['A'].endswith('s7-p1-extract/stage1-approved-A.json'))
        self.assertAlmostEqual(seen[3]['prior_spent_usd'], 3.9 + 0.3)
        self.assertAlmostEqual(s['spent_usd'], 1.2)
        self.assertTrue(seen[5]['restore_dump'].endswith('s7-p1-store/store-db.dump'))
        self.assertIn('stage 7, pass 1, write', seen[2]['place_approval'])

    def test_stops_at_first_failure_and_respects_total_cap(self):
        def fake(sub, dry):
            return {'outcome': 'completed' if sub['stage'] != 'write' else 'boom', 'accounting': {'cash_usd': 0.45}}
        with tempfile.TemporaryDirectory() as d:
            s = sc.run(plan(stage_cash_cap_usd=0.6, cash_cap_usd=1.0), run_stage=fake, state_home=d)
        self.assertIn('boom', s['outcome']); self.assertEqual(len(s['passes']), 1)

    def test_plan_checks(self):
        with self.assertRaises(sc.Stop):
            sc.check(plan(order=['A']))
        with self.assertRaises(sc.Stop):
            sc.check(plan(cash_cap_usd=2.0))


class Read(unittest.TestCase):
    def test_coverage_and_three_per_call(self):
        calls = []
        def ask(state, texts, q):
            calls.append(len(texts)); return [0.9 if 'yes' in t else 0.1 for t in texts]
        qs = [{'qid': 'q1', 'question': 'Q?', 'nuggets': ['yes a', 'no b', 'yes c', 'yes d']}]
        rep = sr.run_read(qs, lambda q: 'brief', sr.ask_in_threes(ask))
        self.assertEqual((rep['covered'], rep['total']), (3, 4)); self.assertEqual(calls, [3, 1])


if __name__ == '__main__':
    unittest.main()
