"""2026-11-14 wording audit (user option A): a plain sentence hiding a condition gets one rewrite into IF/THEN, never a hold."""
import offline_guard  # noqa: F401
import shutil, tempfile, unittest
from pathlib import Path

import stagewise as sw
import writer_worker as ww
import test_place_write_offline as previous
import test_stagewise_offline as base
from test_unit_scope_rewrite_offline import chain


class Hidden(previous.Fake):
    def __init__(self, *a, fix=True, **k):
        super().__init__(*a, **k); self.fix = fix; self.rewrites = []
    def model(self, name, packet, task):
        out = super().model(name, packet, task)
        if name.startswith('rewrite-'):
            self.rewrites.append(packet.get('errors'))
            if self.fix:
                return out
        if isinstance(out.get('fact'), str):
            out['fact'] = '기본 화면에서는 ' + out['fact']
        return out


class HiddenCondition(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix='stagewise-test-', dir=Path(sw.__file__).parent)
        self.addCleanup(shutil.rmtree, self.home, True)

    def test_pattern(self):
        self.assertTrue(sw.HIDDEN_CONDITION.search('채팅방에서는 유지된다.'))
        self.assertTrue(sw.HIDDEN_CONDITION.search('게이트웨이가 실행 중이면 회전한다.'))
        self.assertIsNone(sw.HIDDEN_CONDITION.search('보관함은 4도를 유지한다.'))

    def test_hidden_condition_rewrites_once_and_never_holds(self):
        fake = Hidden(base.TEXT)
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False, unit_scope_check=False)
        self.assertTrue(any(r.get('rewritten') for r in ground['rows']))
        self.assertTrue(any(e.get('code') == 'E_HIDDEN_CONDITION' for errs in fake.rewrites for e in (errs or [])))

    def test_failed_rewrite_keeps_the_original(self):
        fake = Hidden(base.TEXT, fix=False)
        ports, extract, place, write = chain(fake)
        ground = sw.run_ground(ports, write, place, extract, home=self.home, imported_check=False, unit_scope_check=False)
        self.assertTrue(all(not r.get('held') for r in ground['rows'] if 'fact' in r and r.get('rewritten')))

    def test_writer_prompt_version(self):
        self.assertEqual(ww.PROMPT_VERSION, 'unit-writer-prompt/16')
        self.assertIn('표현 고정', ww.SYSTEM)


if __name__ == '__main__':
    unittest.main()
