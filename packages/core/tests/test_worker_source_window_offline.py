"""2026-12-10 (user option A): the naming / re-extract worker roles send an over-budget document as an original-line window."""
import offline_guard  # noqa: F401
import json, unittest

import active_worker as aw
from test_source_window_offline import doc


def packet(source, line):
    return {'source': source, 'unit': {'content': source.splitlines()[line - 1], 'target_expression': '섹션', 'source_ranges': [[line, line]]},
            'domain': {'name': '도메인', 'description': '설명', 'aliases': []}, 'existing': None}


class WorkerWindow(unittest.TestCase):
    def size(self, req):
        return len((req['context']['systemPrompt'] + req['context']['messages'][0]['content']).encode())

    def test_small_is_unchanged(self):
        src = doc(); req = aw.build_request('subject-name', packet(src, 50), 10 ** 7)
        data = json.loads(req['context']['messages'][0]['content'])['data']
        self.assertNotIn('source_window', data); self.assertEqual(data['source_raw'], src)

    def test_over_budget_is_windowed_and_bound_to_the_whole_source(self):
        src = doc(); line = 2 + 42 * 2 + 10
        full = aw.build_request('subject-name', packet(src, line), 10 ** 7)
        req = aw.build_request('subject-name', packet(src, line), self.size(full) - 5000)
        data = json.loads(req['context']['messages'][0]['content'])['data']
        self.assertEqual(data['source_window']['mode'], 'section')
        self.assertIn(f'{line}: ', data['source']); self.assertNotIn('섹션 1의 규칙', data['source'])
        self.assertEqual(req['sourceBinding'], full['sourceBinding'])

    def test_extract_role_is_not_windowed(self):
        src = doc()
        with self.assertRaises(aw.WorkerFailure) as err:
            aw.build_request('extract', {'source': src, 'source_start': 1, 'chunk_range': [1, len(src.splitlines())],
                                         'context': {'document_title': 't', 'heading_path': []}, 'origin': 'v1-document', 'migration': True}, 3000)
        self.assertEqual(err.exception.code, 'E_WORKER_BOUND')

    def test_still_too_big_is_bound(self):
        with self.assertRaises(aw.WorkerFailure) as err:
            aw.build_request('domain-name', packet(doc(), 50), 2000)
        self.assertEqual(err.exception.code, 'E_WORKER_BOUND')


if __name__ == '__main__':
    unittest.main()
