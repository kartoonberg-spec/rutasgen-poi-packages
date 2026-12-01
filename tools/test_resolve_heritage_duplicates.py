import hashlib
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import resolve_heritage_duplicates as resolver


class ResolverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'stage.sqlite'
        self.rows = []
        self.aliases = {('gva:1', 'ign:1'): 'https://example.org/evidence'}
        self.add_pair('gva:1', 'ign:1', 40.0)
        self.add_pair('ign:2', 'ign:3', 41.0)
        self.rows.append(('ign:4', 'ign', 'Isolated castle', 42.0, 0, 'castillos'))

    def add_pair(self, a, b, lat):
        for i in (a, b):
            self.rows.append((i, i.split(':')[0], 'Castillo de prueba', lat, 0, 'castillos'))

    def build(self):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.executescript('CREATE TABLE metadata(key,value); CREATE TABLE candidates(id,source,name,latitude,longitude,category);')
            db.execute('INSERT INTO metadata VALUES (?,?)', ('format','rutasgen-heritage-staging-v1'))
            db.executemany('INSERT INTO candidates VALUES (?,?,?,?,?,?)', self.rows)
        return hashlib.sha256(self.path.read_bytes()).hexdigest()

    def resolve(self, digest):
        with patch.object(resolver,'VERIFIED_SHA',digest), patch.object(resolver,'ALIASES',self.aliases):
            return resolver.resolve(self.path)

    def test_isolated_alias_and_counts(self):
        digest = self.build()
        r = self.resolve(digest)
        self.assertEqual(r['source_records'],5)
        self.assertEqual(r['held_records'],2)
        self.assertEqual(r['eligible_identities_for_osm_audit'],2)
        self.assertEqual(len(r['pending_pairs']),1)
        self.assertEqual(len(r['proposed_aliases']),1)
        p = r['proposed_aliases'][0]
        self.assertEqual((p['a'],p['b'],p['canonical_id']),('gva:1','ign:1','ign:1'))
        self.assertEqual(p['evidence'],self.aliases[('gva:1','ign:1')])
        self.assertEqual(p['decision'],'alias_proposed')
        self.assertTrue(r['crs_verified'])
        self.assertFalse(p['provisional_coordinates'])
        self.assertFalse(r['publishable'])
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(),digest)

    def test_wrong_hash_never_runs_audit(self):
        self.build()
        with patch.object(resolver,'run') as audit:
            with self.assertRaisesRegex(ValueError,'Unverified staging snapshot'):
                self.resolve('0'*64)
            audit.assert_not_called()

    def test_changed_database_rejected(self):
        digest = self.build()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE candidates SET name='Changed' WHERE id='ign:1'")
        with self.assertRaisesRegex(ValueError,'Unverified staging snapshot'):
            self.resolve(digest)

    def test_missing_pair_rejected(self):
        self.rows = [r for r in self.rows if r[0]!='gva:1']
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            self.resolve(self.build())

    def test_multiple_matches_rejected(self):
        self.rows.append(('ign:5','ign','Castillo de prueba',40,0,'castillos'))
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            self.resolve(self.build())

    def test_different_categories_rejected(self):
        self.rows = [r[:-1]+('ermitas',) if r[0]=='ign:1' else r for r in self.rows]
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            self.resolve(self.build())

    def test_same_source_rejected(self):
        self.rows = [r[:1]+('ign',)+r[2:] if r[0]=='gva:1' else r for r in self.rows]
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            self.resolve(self.build())

    def test_unknown_pair_remains_pending(self):
        self.aliases = {}
        r = self.resolve(self.build())
        self.assertEqual(len(r['proposed_aliases']),0)
        self.assertEqual(len(r['pending_pairs']),2)
        self.assertEqual(r['held_records'],4)
        self.assertEqual(r['eligible_identities_for_osm_audit'],1)
        self.assertTrue(all(p['decision']=='review_only' for p in r['pending_pairs']))


if __name__ == '__main__':
    unittest.main()
