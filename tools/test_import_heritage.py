import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path
from import_heritage import classify, coordinates, run

class HeritageTests(unittest.TestCase):
    def test_categories(self):
        for kind,name,expected in [
            ("Fortaleza/castillo","Castillo de prueba","castillos"),
            ("Restos arqueológicos","Dolmen de prueba","megalitos"),
            ("Monumento","Torre de vigilancia","torres"),
            ("Monumento","Torre de oficinas",None),
            ("Conjunto histórico","Villa histórica",None),
            ("Campo de fútbol","Castillo",None),
            ("Acueducto","Acueducto de prueba","acueductos"),
            ("Monumento","Entorno de protección del castillo",None)]:
            with self.subTest(name=name):
                self.assertEqual(classify(kind,name,"ign"),expected)

    def test_invalid_coordinates(self):
        for lat in ["nan","inf","91"]:
            with self.assertRaises(ValueError):
                coordinates({"latitud":lat,"longitud":"0"},"ign")

    def test_gva_requires_crs(self):
        with self.assertRaises(ValueError):
            coordinates({"WKT":"POINT (726989 4372629)"},"gva")

    def test_import(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            src=root/"ign.csv"
            with src.open("w",encoding="utf-8-sig",newline="") as stream:
                writer=csv.writer(stream)
                writer.writerow(["id_ign","nombre","clase","latitud","longitud"])
                writer.writerows([
                    ["1","Castillo A","Fortaleza/castillo","40","-1"],
                    ["1","Castillo A","Fortaleza/castillo","40","-1"],
                    ["2","Campo","Campo de fútbol","40","-1"],
                    ["3","Castillo B","Fortaleza/castillo","nan","-1"]])
            output=root/"stage.sqlite"
            report=run([("ign",src)],output)["ign:ign.csv"]["counts"]
            self.assertEqual(report,{"total":4,"accepted":1,"duplicate_source_id":1,
                                     "excluded":1,"invalid_coordinates":1})
            with sqlite3.connect(output) as db:
                self.assertEqual(db.execute("SELECT id,status FROM candidates").fetchall(),
                                 [("ign:1","review")])
                self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='publishable'").fetchone()[0],"false")
            with self.assertRaises(FileExistsError):
                run([("ign",src)],output)

if __name__ == "__main__":
    unittest.main()
