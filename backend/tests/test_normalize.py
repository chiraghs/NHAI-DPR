import unittest

from app.normalize.chainage import format_chainage, parse_chainage_to_metres
from app.normalize.names import normalize_structure_type
from app.normalize.units import normalize_unit, parse_indian_number


class TestNormalization(unittest.TestCase):
    def test_chainage_parsing_and_formatting(self) -> None:
        self.assertEqual(parse_chainage_to_metres("Km 12+450"), 12450.0)
        self.assertEqual(parse_chainage_to_metres("12/450"), 12450.0)
        self.assertEqual(parse_chainage_to_metres("12450 m"), 12450.0)
        self.assertEqual(format_chainage(12450.0), "12+450")

    def test_units_and_indian_numbers(self) -> None:
        self.assertEqual(normalize_unit("cum"), "m3")
        self.assertEqual(normalize_unit("m³"), "m3")
        self.assertEqual(normalize_unit("MT"), "MT")
        self.assertEqual(parse_indian_number("12,34,567.50"), 1234567.50)

    def test_structure_names(self) -> None:
        self.assertEqual(normalize_structure_type("MNB"), "Minor Bridge")
        self.assertEqual(normalize_structure_type("Minor Br."), "Minor Bridge")
        self.assertEqual(normalize_structure_type("VUP"), "Vehicular Underpass")
