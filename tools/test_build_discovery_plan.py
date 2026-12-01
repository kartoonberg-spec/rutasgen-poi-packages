import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from build_discovery_plan import build, run


def audit(pairs=()):
    return {'rows': dict.fromkeys('abcd'), 'pairs': list(pairs)}


def unit(key, members, kind='ensemble'):
    return {'id': 'heritage:' + key, 'members': members, 'kind': kind,
            'evidence': 'example documentary reference (fixture only)'}


def manifest(units=(), distinct=()):
    return {'units': list(units), 'distinct_pairs': list(distinct)}


class DiscoveryPlanTests(unittest.TestCase):
    def test_components_share_one_reward_key_even_without_pair(self):
        r = build(audit([['a','b',3]]), manifest([unit('site', ['a','b','c'])]))
        self.assertEqual(r['eligible_units_for_osm_audit'], 2)
        self.assertEqual(r['eligible_records'], 4)
        self.assertEqual({r['membership'][i]['unit_id'] for i in 'abc'}, {'heritage:site'})
        self.assertFalse(r['publishable'])

    def test_alias_preserves_both_ids(self):
        r = build(audit([['a','b',2]]), manifest([unit('site',['a','b'],'alias')]))
        self.assertEqual(r['source_records'],4)
        self.assertEqual(r['pair_counts'],{'shared_reward_alias':1})

    def test_cross_unit_conflict_holds_all_members(self):
        r = build(audit([['a','b',1],['b','c',2]]), manifest([unit('site',['a','b'])]))
        self.assertEqual(r['held_records'],3)
        self.assertEqual(r['eligible_units_for_osm_audit'],1)
        self.assertEqual(r['membership']['a']['status'],'held')

    def test_no_transitive_inference(self):
        r = build(audit([['a','b',1],['b','c',1]]), manifest())
        self.assertEqual(r['held_units'],3)
        self.assertEqual(len({r['membership'][i]['unit_id'] for i in 'abc'}),3)

    def test_explicit_distinct_pair(self):
        r = build(audit([['a','b',1]]), manifest(distinct=[{'members':['b','a'],'evidence':'separate catalogued structures'}]))
        self.assertEqual(r['pair_counts'],{'distinct':1})
        self.assertEqual(r['eligible_units_for_osm_audit'],4)

    def test_overlap_rejected(self):
        with self.assertRaises(ValueError):
            build(audit(),manifest([unit('one',['a','b']),unit('two',['b','c'])]))

    def test_unknown_member_rejected(self):
        with self.assertRaises(ValueError):
            build(audit(),manifest([unit('one',['a','z'])]))

    def test_duplicate_pair_rejected(self):
        with self.assertRaises(ValueError):
            build(audit([['a','b',1],['b','a',1]]),manifest())

    def test_conflicting_decision_rejected(self):
        with self.assertRaises(ValueError):
            build(audit([['a','b',1]]),manifest([unit('one',['a','b'])],[{'members':['a','b'],'evidence':'separate'}]))

    def test_snapshot_hash_and_input_immutability(self):
        with tempfile.TemporaryDirectory() as td:
            a,m=Path(td)/'a.json',Path(td)/'m.json'
            raw=json.dumps(audit()).encode(); a.write_bytes(raw)
            digest=hashlib.sha256(raw).hexdigest()
            m.write_text(json.dumps({**manifest(),'audit_sha256':digest}),encoding='utf-8')
            self.assertEqual(run(a,m)['audit_sha256'],digest)
            self.assertEqual(a.read_bytes(),raw)
            a.write_bytes(raw+b' ')
            with self.assertRaisesRegex(ValueError,'snapshot changed'):
                run(a,m)

    def test_stable_result_for_reordered_pairs(self):
        p=[['a','b',1],['b','c',2]]
        self.assertEqual(build(audit(p),manifest()),build(audit(reversed(p)),manifest()))
