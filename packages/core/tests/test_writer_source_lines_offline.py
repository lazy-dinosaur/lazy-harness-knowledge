"""#74: the writer request carries the line-numbered source once, no anchor catalog, and a large document fits."""
import offline_guard  # noqa: F401
import json
import unittest

import writer_worker as ww


def packet(lines):
    source = '\n'.join(f'- Must: rule number {i} keeps every authored value 작성된 값을 보존한다 `field_{i}`' for i in range(lines))
    unit = {'content': 'rule number 3 keeps every authored value', 'source_ranges': [[4, 4]], 'target_expression': 'doc',
            'inherited_context': [], 'host_id': 'h', 'unit_id': 'u1', 'record_id': 'R', 'index': 0}
    subject = {'name': 'doc', 'description': 'd', 'aliases': [], 'subject_id': 's1',
               'identity_ref': {'host_id': 'h', 'domain': 'd', 'subject_id': 's1'}}
    return {'source': source, 'unit': unit, 'chosen_domain': {'name': 'd', 'description': 'domain d'}, 'chosen_subject': subject}


class SourceLines(unittest.TestCase):
    def test_no_anchor_catalog_and_guidance_derived(self):
        req = ww.build_request('write', packet(40), 10 ** 9)
        env = json.loads(req['context']['messages'][0]['content'])
        ci = env['data']['context_interpretation']
        self.assertNotIn('anchor_catalog', ci)
        self.assertIn('source_refs', ci)
        self.assertNotIn('select exact source-bound anchor IDs', ww.SYSTEM)
        self.assertIn('numbered source line ranges (source_ranges)', ww.SYSTEM)
        self.assertEqual(env['promptVersion'], 'unit-writer-prompt/15')

    def test_request_stays_near_twice_the_source(self):
        p = packet(300)
        req = ww.build_request('write', p, 10 ** 9)
        size = len((req['context']['systemPrompt'] + req['context']['messages'][0]['content']).encode())
        self.assertLess(size, 2 * len(p['source'].encode()) + 20000)


if __name__ == '__main__':
    unittest.main()
