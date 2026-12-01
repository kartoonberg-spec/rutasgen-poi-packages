import unittest
from heritage_classifier import classify


class ClassifierTests(unittest.TestCase):
    def test_examples(self):
        cases = [
            ("ign", "Monumento", "Monument a l'Alcalde Salvador Castell", None),
            ("ign", "Monumento", "Cruz de La Atalaya", None),
            ("ign", "Monumento", "Monumento al Molino", None),
            ("ign", "Monumento", "Torre de oficinas", None),
            ("ign", "Monumento", "Atalaya", None),
            ("ign", "Monumento", "Torre de vigilancia", "torres"),
            ("ign", "Monumento", "El Castillo de prueba", "castillos"),
            ("ign", "Monumento", "Molino antiguo", "molinos"),
            ("ign", "Restos arqueológicos", "Dolmen de prueba", "megalitos"),
            ("ign", "Restos arqueológicos", "Castro de prueba", "yacimientos"),
            ("ign", "Restos arqueológicos", "Castillo de prueba", "yacimientos"),
            ("ign", "Fortaleza/castillo", "Dolmen de prueba", "castillos"),
            ("ign", "Acueducto", "Puentes del Moro", "acueductos"),
            ("ign", "Fortaleza/castillo", "Entorno de protección del castillo", None),
            ("ign", "Muralla", "Muralla del Castillo", None),
            ("ign", "Campo de fútbol", "Castillo", None),
            ("ign", "Conjunto histórico", "Villa histórica", None),
            ("gva", "Edificios - Edificios militares - Torres defensivas", "Sin nombre específico", "torres"),
            ("gva", "Edificios - Edificios militares - Fortificaciones", "Fortificación genérica", None),
            ("gva", "Edificios - Edificios militares - Fortificaciones", "Castell de prova", "castillos"),
            ("gva", "Edificios - Edificios militares - Fortificaciones - Trincheras", "Castillo", None),
            ("gva", "Edificios - Edificios industriales - Molinos - Almazaras", "Molino de aceite", None),
            ("gva", "Edificios - Edificios religiosos - Iglesias - Ermitas", "Sant Roc", "ermitas"),
            ("gva", "Paneles cerámicos - Paneles cerámicos rituales", "Castillo de prueba", None),
            ("gva", "Infraestructuras - Infraestructuras hidráulicas - Acueductos", "Pont de prova", "acueductos"),
            ("gva", "Yacimientos arqueológicos", "Pinturas rupestres de prueba", "arte_rupestre"),
            ("gva", "", "L’Ermita de prova", "ermitas"),
            ("ign", "Monumento", "UNESCO", None),
        ]
        for source, kind, name, expected in cases:
            with self.subTest(source=source, kind=kind, name=name):
                self.assertEqual(classify(kind, name, source), expected)

    def test_unknown_source(self):
        with self.assertRaises(ValueError):
            classify("Monumento", "Castillo", "unknown")


if __name__ == "__main__":
    unittest.main()
