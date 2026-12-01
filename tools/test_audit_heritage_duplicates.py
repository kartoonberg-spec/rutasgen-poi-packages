import unittest
from audit_heritage_duplicates import audit

def row(i,name,meters=0,category="castillos",source="ign"):
    return (i,source,name,40+meters/111195,0,category)

class DuplicateTests(unittest.TestCase):
    def test_strong(self):
        r=audit([row("a","Castillo de X"),row("b","CASTÍLLO DE X",5,source="gva")])
        p=r["pairs"][0]
        self.assertEqual(p["level"],"strong")
        self.assertTrue(p["provisional_coordinates"])
        self.assertTrue(p["cross_source"])
        self.assertEqual(p["decision"],"review_only")
    def test_probable(self):
        self.assertEqual(audit([row("a","Castillo X"),row("b","Castillo X",20)])["pair_counts"],{"probable":1})
    def test_far(self):
        self.assertFalse(audit([row("a","Castillo X"),row("b","Castillo X",110)])["pairs"])
    def test_categories(self):
        self.assertFalse(audit([row("a","Castillo X"),row("b","Ermita X",2,"ermitas")])["pairs"])
    def test_generic(self):
        self.assertEqual(audit([row("a","Castillo"),row("b","Castillo",2)])["pair_counts"],{"review":1})
    def test_chain(self):
        r=audit([row("a","Castillo X"),row("b","Castillo X",20),row("c","Castillo X",40)])
        self.assertEqual(len(r["pairs"]),3)
        self.assertTrue(all(p["multiple_matches"] for p in r["pairs"]))
    def test_arch_subtype(self):
        self.assertEqual(audit([row("a","Dolmen X",0,"yacimientos"),row("b","Dolmen X",2,"megalitos")])["pair_counts"],{"review":1})
    def test_invalid(self):
        with self.assertRaises(ValueError):
            audit([("a","ign","X",float("nan"),0,"castillos")])
    def test_review_distance(self):
        self.assertEqual(audit([row("a","Castillo X"),row("b","Castillo X",70)])["pair_counts"],{"review":1})
    def test_different_names(self):
        self.assertEqual(audit([row("a","Castillo X"),row("b","Castillo Y",4)])["pair_counts"],{"review":1})
