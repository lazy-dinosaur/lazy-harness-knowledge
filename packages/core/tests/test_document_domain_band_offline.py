"""p2-s7-2 (user option A): in the coverage .3-.7 band a non-member unit goes to the document's majority domain when that
domain is a band candidate; otherwise it is held as before."""
import offline_guard  # noqa: F401
import dataclasses, unittest

import place_write as w
import stagewise as sw
from test_coverage_band_offline import CATALOG, UNIT, ports


class DocumentDomain(unittest.TestCase):
    def test_band_non_member_goes_to_the_document_domain(self):
        p, calls, asked = ports(['인터랙션'], coverage=.55, member=.3)
        p = dataclasses.replace(p, document_domain='디자인시스템')
        result = w.place_identity('domain', UNIT, None, CATALOG, p, 5, document=UNIT['content'])
        self.assertEqual(result['chosen']['name'], '디자인시스템'); self.assertFalse(result.get('new'))
        self.assertEqual(result['coverage_band_document_domain'], {'domain': '디자인시스템', 'coverage': .55})

    def test_document_domain_outside_the_band_still_holds(self):
        p, calls, asked = ports(['인터랙션'], coverage=.55, member=.3)
        p = dataclasses.replace(p, document_domain='물류')  # coverage .01: not a band candidate
        with self.assertRaisesRegex(w.PlacementHeld, 'coverage is not clearly no'):
            w.place_identity('domain', UNIT, None, CATALOG, p, 5, document=UNIT['content'])

    def test_majority_rule(self):
        def row(rid, name, held=None):
            return {'record_id': rid, 'domain': {'chosen': {'name': name}}, 'held': held}
        rows = [row('A', 'x'), row('A', 'x'), row('A', 'y'), row('B', 'y'), row('B', 'y'), row('A', 'y', held={'where': 'domain'})]
        self.assertEqual(sw.document_domain(rows, 'A'), 'x')
        self.assertIsNone(sw.document_domain(rows + [row('A', 'y')], 'A'))  # tie
        self.assertIsNone(sw.document_domain([row('A', 'x')], 'A'))  # one unit is not a majority
        self.assertEqual(sw.document_domain(rows, 'B'), 'y')
        # place rows as run_place builds them carry the chosen domain NAME (p2-s7-2 replay found the dict-only bug)
        named = [{'record_id': 'A', 'domain': {'chosen': 'x'}, 'held': None}] * 2
        self.assertEqual(sw.document_domain(named, 'A'), 'x')


    def test_a_second_document_domain_in_the_band_is_used(self):
        # S003 spans 디자인시스템 (majority) and 예약: a unit covered only by the document's other domain goes there
        p, calls, asked = ports(['인터랙션'], coverage=.55, member=.3)
        p = dataclasses.replace(p, document_domain='물류', document_domains=('물류', '디자인시스템'))
        result = w.place_identity('domain', UNIT, None, CATALOG, p, 5, document=UNIT['content'])
        self.assertEqual(result['chosen']['name'], '디자인시스템')

    def test_document_domains_rule(self):
        rows = [{'record_id': 'A', 'domain': {'chosen': n}, 'held': None} for n in ('x', 'x', 'x', 'y', 'y', 'z')]
        self.assertEqual(sw.document_domains(rows, 'A'), ('x', 'y'))


if __name__ == '__main__':
    unittest.main()
