import re
import unittest
from collections import Counter

from tools.presets import PRESETS, SIZES, effects, format_grid


class PresetTests(unittest.TestCase):
    def test_choices_and_composition(self):
        self.assertEqual(PRESETS, ("步兵", "骑兵", "摩托化", "轻装甲", "机械化", "装甲＋摩步", "装甲＋机步"))
        self.assertEqual(SIZES, (1, 2, 4, 5, 8, 10, 16, 20))
        units = ("infantry", "cavalry", "motorized", "light_armor", "mechanized",
                 "motorized", "mechanized")
        for kind, unit in enumerate(units):
            for size, mixed_count in zip(SIZES, (0, 1, 2, 3, 4, 6, 9, 12)):
                with self.subTest(kind=kind, size=size):
                    tanks = mixed_count if kind >= 5 else 0
                    expected = Counter([unit] * (size - tanks) + ["medium_armor"] * tanks)
                    grid = format_grid(kind, size)
                    self.assertTrue(1 <= len(grid) <= 5)
                    for column in grid:
                        self.assertTrue(1 <= len(column) <= 5)
                        self.assertEqual(len(set(column)), 1)
                    self.assertEqual(Counter(b for col in grid for b in col), expected)

    def test_regiment_layout(self):
        self.assertEqual([len(c) for c in format_grid(0, 8)], [4, 4])
        self.assertEqual(format_grid(5, 1), [["motorized"]])
        self.assertEqual(format_grid(6, 16), [
            ["medium_armor"] * 5, ["medium_armor"] * 4,
            ["mechanized"] * 4, ["mechanized"] * 3,
        ])
        self.assertEqual([len(c) for c in format_grid(5, 20)], [4, 4, 4, 4, 4])

    def test_unsupported_choices(self):
        for kind in (-1, 7, False, 2.0, "2", None):
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                format_grid(kind, 1)
        for size in (0, 3, 21, True, 1.0, "1", None):
            with self.subTest(size=size), self.assertRaises(ValueError):
                format_grid(0, size)

    def test_generated_templates(self):
        script = effects()
        self.assertEqual(script, effects())
        self.assertTrue(script.startswith("tpa_create_base = {"))
        self.assertEqual(script.count("{"), script.count("}"))
        self.assertEqual(script.count("division_template = {"), 56)
        self.assertEqual(script.count('name = "$NAME$"'), 56)
        self.assertNotRegex(script, r"\b(?:create_unit|set_technology|transfer_state|else)\b")
        kinds = re.split(r"check_variable = \{ tpa_kind = (\d+) \}", script)
        self.assertEqual(kinds[1::2], [str(i) for i in range(7)])
        for kind, body in enumerate(kinds[2::2]):
            sizes = re.split(r"check_variable = \{ tpa_size = (\d+) \}", body)
            self.assertEqual(sizes[1::2], list(map(str, SIZES)))
            for size, block in zip(SIZES, sizes[2::2]):
                with self.subTest(kind=kind, size=size):
                    self.assertEqual(block.count("regiments = {"), 1)
                    self.assertEqual(block.count('name = "$NAME$"'), 1)
                    entries = re.findall(r"(\w+) = \{ x = (\d+) y = (\d+) \}", block)
                    expected = [(unit, str(x), str(y))
                                for x, column in enumerate(format_grid(kind, size))
                                for y, unit in enumerate(column)]
                    self.assertEqual(entries, expected)
