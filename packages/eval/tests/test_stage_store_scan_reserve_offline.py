"""User 2026-11-14 option A: the stage-6 contradiction scan asks no more questions per Jev call than the reserve covers."""
import offline_guard  # noqa: F401
import io, json
import unittest

import capture_audit
import stage_store


class Reserve(unittest.TestCase):
    def test_questions_per_call_from_reserve(self):
        self.assertEqual(stage_store.scan_questions_per_call({'jev_reserve_usd': 0.0347}), 3)
        self.assertEqual(stage_store.scan_questions_per_call({'jev_reserve_usd': 0.034681653}), 3)
        self.assertEqual(stage_store.scan_questions_per_call({'jev_reserve_usd': 0.0116}), 1)
        with self.assertRaises(stage_store.Stop):
            stage_store.scan_questions_per_call({'jev_reserve_usd': 0.01})

    def test_make_judge_chunk_limits_questions_per_request(self):
        sizes = []
        def http(req, timeout=None):
            body = json.loads(req.data)
            sizes.append(len(body['questions']))
            class R(io.BytesIO):
                def __enter__(s): return s
                def __exit__(s, *a): return False
            return R(json.dumps({'answers': {k: {'type': 'noul', 'noul': 0.0} for k in body['questions']}}).encode())
        judge = capture_audit.make_judge({'jev_model': 'm', 'jev_base_url': 'http://x', 'jev_api_key': 'k'}, http, chunk=3)
        out = judge({'fact': 'f'}, ['a', 'b', 'c', 'd', 'e', 'f', 'g'], 'q {i}')
        self.assertEqual(sizes, [3, 3, 1])
        self.assertEqual(len(out), 7)
        with self.assertRaises(ValueError):
            capture_audit.make_judge({}, http, chunk=0)


if __name__ == '__main__':
    unittest.main()
