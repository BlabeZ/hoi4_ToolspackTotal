"""Read-only checks against the actual files distributed to players."""

import codecs
import re
import unittest
from pathlib import Path
from zipfile import ZipFile

from tools import army, build, presets


ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "mod" / "ToolpackArmy"
TOKENS = re.compile(r'"(?:\\.|[^"\\\n])*"|#[^\n]*|[{}"]')


def scope(text, key):
    """Extract a named clause without matching braces inside quoted strings."""
    start = re.search(r"(?<![\w.:])" + re.escape(key) + r"\s*=\s*\{", text)
    if not start:
        raise AssertionError(f"Missing block {key}")
    level = 1
    for match in TOKENS.finditer(text, start.end()):
        token = match.group()
        level += (token == "{") - (token == "}")
        if level == 0:
            return " ".join(text[start.end():match.start()].split())
    raise AssertionError(f"Unclosed block {key}")


def common(folder):
    return (MOD / "common" / folder / "tpa_army.txt").read_text(encoding="utf-8")


class ArmyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.effects = common("scripted_effects")
        cls.triggers = common("scripted_triggers")
        cls.gui = common("scripted_guis")
        cls.view = (MOD / "interface/tpa_army.gui").read_text(encoding="utf-8")
        cls.yml = (MOD / "localisation/simp_chinese/tpa_l_simp_chinese.yml").read_bytes()

    def test_package_matches_build_and_disk(self):
        files = build.compose()
        self.assertIn('path="mod/ToolpackArmy"', files["ToolpackArmy.mod"])
        self.assertNotIn("path=", files["ToolpackArmy/descriptor.mod"])
        actual = {p.relative_to(MOD.parent).as_posix() for p in MOD.rglob("*") if p.is_file()}
        self.assertEqual(actual | {"ToolpackArmy.mod"}, set(files))
        with ZipFile(ROOT / "dist/ToolpackArmy.zip") as archive:
            self.assertIsNone(archive.testzip())
            self.assertCountEqual(archive.namelist(), files.keys())
            for name, source in files.items():
                with self.subTest(name=name):
                    data = (MOD.parent / name).read_bytes()
                    self.assertTrue(data == source.encode("utf-8"), f"Stale generated file {name}")
                    self.assertTrue(data == archive.read(name), f"Stale ZIP member {name}")

    def test_balanced_game_files(self):
        for path in MOD.rglob("*"):
            if path.suffix not in {".txt", ".gui", ".mod"}:
                continue
            with self.subTest(path=path):
                level = 0
                for match in TOKENS.finditer(path.read_text(encoding="utf-8")):
                    token = match.group()
                    self.assertNotEqual(token, '"', f"Unclosed quote at {match.start()}")
                    level += (token == "{") - (token == "}")
                    self.assertGreaterEqual(level, 0)
                self.assertEqual(level, 0)

    def test_integrated_menu_is_separate(self):
        integrated = build.compose(integrated=True)
        with ZipFile(ROOT / "dist/ToolpackArmy-WithToolpack.zip") as archive:
            self.assertCountEqual(archive.namelist(), integrated)
            for name, content in integrated.items():
                self.assertTrue(archive.read(name) == content.encode("utf-8"), name)
        code = integrated["ToolpackArmy/common/scripted_guis/tpa_army.txt"]
        self.assertNotIn("toolpack_main_container", self.gui)
        menu = scope(code, "tpa_menu")
        self.assertIn('parent_scripted_gui = "toolpack_main_container"', menu)
        self.assertIn("NOT = { has_global_flag = tp_page_2 }", menu)
        self.assertIn("set_country_flag = tpa_open", scope(menu, "tpa_unified_click"))
        self.assertNotIn("divisiondesignerview.gui", "".join(integrated))

    def test_custom_template_names(self):
        names = army.slot_names("# comment\n近卫一师\nInfanterie-Division")
        self.assertEqual(names[:-2], army.DEFAULT_SLOTS)
        self.assertEqual(names[-2:], ("近卫一师", "Infanterie-Division"))
        for bad in ('tp-01', 'foo"bar', 'foo$bar', 'foo[ROOT]', 'bad{key}', '新' * 25, 'A\na'):
            with self.assertRaises(ValueError):
                army.slot_names(bad)

    def test_localisation_and_gui_bindings(self):
        self.assertTrue(self.yml.startswith(codecs.BOM_UTF8))
        header, *rows = self.yml.decode("utf-8-sig").splitlines()
        self.assertEqual(header, "l_simp_chinese:")
        labels = {}
        for line in rows:
            pair = re.fullmatch(r'\s+(\w+):\d*\s+"((?:\\.|[^"\\])+)"', line)
            self.assertIsNotNone(pair, line)
            key, value = pair.groups()
            self.assertNotIn(key, labels)
            labels[key] = value
        definitions = common("scripted_localisation")
        keys = re.findall(r'\b(?:text|buttonText|pdx_tooltip)\s*=\s*"(tpa_\w+)"', self.view)
        keys += re.findall(r"localization_key\s*=\s*(tpa_\w+)", definitions)
        self.assertFalse(set(keys) - labels.keys())
        self.assertFalse(set(re.findall(r"\[(Tpa\w+)\]", self.yml.decode("utf-8")))
                         - set(re.findall(r'name\s*=\s*"(Tpa\w+)"', definitions)))
        for name in re.findall(r'window_name\s*=\s*"(\w+)"', self.gui):
            self.assertIn(f'name = "{name}"', self.view)
        for direction in ("increase", "decrease"):
            tip = f"tpa_qty_{direction}_tt"
            self.assertIn(f'pdx_tooltip = "{tip}"', self.view)
            for shortcut in ("Shift", "Ctrl", "5", "10", "50"):
                self.assertIn(shortcut, labels[tip])

    def test_map_pins_owner_and_rechecks_control(self):
        pick = scope(self.gui, "tpa_pick")
        self.assertIn("context_type = selected_state_context", pick)
        pin = scope(pick, "tpa_pin_click")
        self.assertIn("tpa_target = PREV", scope(pin, "ROOT"))
        self.assertIn("tpa_recipient = PREV", scope(scope(pin, "owner"), "ROOT"))
        safe = scope(self.triggers, "tpa_safe")
        for variable in ("tpa_target", "tpa_recipient"):
            self.assertIn("has_variable = " + variable, safe)
        recipient = scope(safe, "var:tpa_recipient")
        self.assertIn("exists = yes", recipient)
        state = scope(recipient, "var:ROOT.tpa_target")
        self.assertIn("is_owned_by = PREV", state)
        self.assertIn("is_fully_controlled_by = PREV", state)
        self.assertNotRegex(self.gui + self.effects,
                            r"\b(transfer_state|set_state_owner|set_state_controller|set_technology|"
                            r"delete_unit_template|set_global_flag|set_global_variable)\s*=")

    def test_confirm_and_invalidate_on_changes(self):
        self.assertIn("set_country_flag = tpa_pending", scope(self.gui, "tpa_review_click"))
        self.assertIn("has_country_flag = tpa_pending", scope(self.gui, "tpa_confirm_visible"))
        self.assertIn("tpa_spawn = yes", scope(self.gui, "tpa_confirm_click"))
        self.assertEqual(self.gui.count("tpa_spawn = yes"), 1)
        for action in ("build", "review", "confirm"):
            enabled = scope(self.gui, f"tpa_{action}_click_enabled")
            self.assertIn("tpa_safe = yes", enabled)
            self.assertIn("NOT = { has_country_flag = tpa_choosing }", enabled)
        for key in re.findall(r"\b(tpa_(?:pin|change|close|confirm|(?:qty|level|slot|kit|tick|"
                              r"preset|battalions)_\w+)_click)\s*=", self.gui):
            self.assertIn("clr_country_flag = tpa_pending", scope(self.gui, key), key)

    def test_quantity_shortcuts_and_experience(self):
        for direction, sign in (("increase", 1), ("decrease", -1)):
            for mod, step in (("", 1), ("shift_", 5), ("control_", 10), ("control_shift_", 50)):
                click = scope(self.gui, f"tpa_qty_{direction}_{mod}click")
                self.assertEqual(scope(click, "add_to_variable"), f"tpa_count = {step * sign}")
                self.assertEqual(scope(click, "clamp_variable"), "var = tpa_count min = 1 max = 500")
            for mod, step in (("", 0.01), ("shift_", 0.1)):
                click = scope(self.gui, f"tpa_kit_{direction}_{mod}click")
                self.assertEqual(scope(click, "add_to_variable"), f"tpa_equipment = {step * sign:g}")
                self.assertEqual(scope(click, "clamp_variable"), "var = tpa_equipment min = 0 max = 1")
        for i, xp in enumerate(("0", "0.2", "0.5", "0.8", "1")):
            click = scope(self.gui, f"tpa_level_{i}_click")
            self.assertEqual(scope(click, "set_variable"), "tpa_experience = " + xp)
            self.assertIn(f"$UNIT_LEVEL_{i}$", self.yml.decode("utf-8"))

    def test_slot_matches_lookup_creation_and_spawn(self):
        lookup = scope(scope(self.triggers, "tpa_exists"), "var:tpa_recipient")
        create = scope(self.effects, "tpa_build")
        self.assertIn("tpa_safe = yes NOT = { tpa_exists = yes }", scope(create, "limit"))
        self.assertNotIn("create_unit", create)
        dispatch = scope(create, "var:tpa_recipient")
        spawn = scope(self.effects, "tpa_spawn")
        for guard in ("tpa_safe = yes", "tpa_exists = yes", "tpa_count > 0", "tpa_count < 501"):
            self.assertIn(guard, scope(spawn, "limit"))
        state = scope(scope(spawn, "var:tpa_recipient"), "var:ROOT.tpa_target")
        self.assertIn("tpa_amount = ROOT.tpa_count", state)
        self.assertNotIn("$NAME$", self.effects)
        self.assertEqual(len(set(army.SLOTS)), len(army.SLOTS))
        branches = re.split(r"ROOT\.tpa_slot = (\d+) \} \} meta_effect = ", state)
        self.assertEqual(branches[1::2], [str(i) for i in range(1, len(army.SLOTS) + 1)])
        self.assertEqual(self.effects.count("create_unit = {"), len(army.SLOTS))
        for i, name in enumerate(army.SLOTS, 1):
            with self.subTest(slot=name):
                self.assertIn(f'ROOT.tpa_slot = {i} }} has_template = "{name}"', lookup)
                self.assertIn(f"ROOT.tpa_slot = {i} }} }} tpa_create_{i} = yes", dispatch)
                templates = scope(self.effects, f"tpa_create_{i}")
                self.assertEqual(templates.count(f'name = "{name}"'), len(presets.PRESETS) * len(presets.SIZES))
                branch = branches[2 * i]
                unit = scope(branch, "create_unit")
                self.assertIn(f'division_template = \\"{name}\\"', unit)
                self.assertIn("owner = PREV", unit)
                self.assertIn("count = [AMOUNT]", unit)
                self.assertIn("start_experience_factor = [XP0].[XP1]", unit)
                self.assertIn("start_equipment_factor = [EQ0].[EQ1][EQ2][EQ3]", unit)
                for arg in re.findall(r"\[(\w+)\]", unit):
                    self.assertIn(f'{arg} = "[?tpa_{arg.lower()}|0]"', branch)

    def test_discount_is_local_and_temporary(self):
        for key in ("on", "off"):
            effect = scope(self.effects, "tpa_free_" + key)
            for condition in ("is_ai = no", "tag = ROOT"):
                self.assertIn(condition, scope(effect, "limit"))
            self.assertNotIn("var:tpa_recipient", effect)
        self.assertIn("modifier = tpa_free_edit days = 1", scope(self.effects, "tpa_free_on"))
        self.assertIn("remove_dynamic_modifier", scope(self.effects, "tpa_free_off"))
        self.assertIn("tpa_free_off = yes", scope(self.gui, "tpa_close_click"))
        discount = scope(common("dynamic_modifiers"), "tpa_free_edit")
        self.assertIn("is_ai = no", scope(discount, "enable"))
        self.assertIn("unit_infantry_design_cost_factor = -1", discount)
