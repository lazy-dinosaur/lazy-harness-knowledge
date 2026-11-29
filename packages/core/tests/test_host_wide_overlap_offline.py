"""User 2026-11-14: overlaps (duplicates at digestion, contradiction vector neighbours) are looked for across the host."""
import offline_guard  # noqa: F401
import inspect
import unittest
from unittest.mock import patch

import store_pg
import worktime_driver as wd


class Cur:
    def __init__(self, rows): self.rows = rows
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def execute(self, *a): pass
    def fetchall(self): return self.rows


class Conn:
    def __init__(self, rows): self.rows = rows
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def cursor(self): return Cur(self.rows)


class DigestionExcerpt(unittest.TestCase):
    def test_same_subject_list_plus_host_nearest_first_without_repeats(self):
        same_subject = [('f1', '같은 주어 문장'), ('f2', '두 번째')]
        near = [{'id': 'x9', 'text': '다른 주어 같은 뜻'}, {'id': 'f1', 'text': '같은 주어 문장'}]
        seen = {}
        def search(dsn, host, q, **kw):
            seen.update(kw); return near
        with patch('store_pg.connect', lambda dsn: Conn(same_subject)), \
             patch('subject_dict.lookup', lambda *a: {'subject_id': 'S'}), patch('store_pg.search', search):
            out = wd.existing_excerpt('dsn', 'h', {'fact': 'q', 'subject': 's', '_domain': 'd'}, vector=[0.1])
        self.assertEqual(out.split('\n'), ['다른 주어 같은 뜻', '같은 주어 문장', '두 번째'])
        self.assertEqual((seen['mode'], seen['limit'], seen['vector']), ('hybrid', 5, [0.1]))

    def test_text_mode_uses_text_search(self):
        modes = []
        def search(dsn, host, q, **kw):
            modes.append(kw['mode']); return [{'id': 'x1', 'text': 't'}]
        with patch('store_pg.connect', lambda dsn: Conn([])), \
             patch('subject_dict.lookup', lambda *a: None), patch('store_pg.search', search):
            wd.existing_excerpt('dsn', 'h', {'fact': 'q', 'subject': 's', '_domain': 'd'}, mode='text')
        self.assertEqual(modes, ['text'])


class VectorNeighbours(unittest.TestCase):
    def test_no_same_subject_filter(self):
        src = inspect.getsource(store_pg._vector_contradictions)
        self.assertNotIn('b.subject_id=a.subject_id', src)
        self.assertNotIn('allowed', src)


if __name__ == '__main__':
    unittest.main()
