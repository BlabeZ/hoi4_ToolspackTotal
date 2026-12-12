"""Build the self-contained HOI4 Army panel. Run with python -m tools.build."""
from pathlib import Path
from textwrap import indent
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from tools import army, free_edit, presets

ROOT = Path(__file__).resolve().parents[1]
MOD = "ToolpackArmy"
DESC = '''name="Toolpack Army | 陆军生成"
version="0.1.0"
tags={
    "Utilities"
    "Gameplay"
}
supported_version="1.20.*"
'''
XP = ("0", "0.2", "0.5", "0.8", "1")
STEPS = (("", 1), ("shift_", 5), ("control_", 10), ("control_shift_", 50))
RESET = "clr_country_flag = tpa_pending\nclr_country_flag = tpa_result"
PENDING = "has_country_flag = tpa_pending"
CHOOSING = "has_country_flag = tpa_choosing"
OPEN = "has_country_flag = tpa_open"
FREE = "has_dynamic_modifier = tpa_free_edit"
INIT = """tpa_init = {
    if = {
        limit = { NOT = { has_variable = tpa_slot } }
        set_variable = { tpa_slot = 1 }
        set_variable = { tpa_preset = 0 }
        set_variable = { tpa_battalions = 10 }
        set_variable = { tpa_count = 1 }
        set_variable = { tpa_experience = 0.5 }
        set_variable = { tpa_equipment = 1 }
        tpa_update_marker = yes
    }
    clamp_variable = { var = tpa_slot min = 1 max = @SLOTS@ }
}

tpa_update_marker = {
    set_variable = { tpa_marker = tpa_equipment }
    multiply_variable = { tpa_marker = 140 }
    add_to_variable = { tpa_marker = 57 }
}
""".replace("@SLOTS@", str(len(army.SLOTS)))
OPEN_ACTION = """tpa_init = yes
set_country_flag = tpa_open
clr_country_flag = tpa_pending
clr_country_flag = tpa_result
if = {
    limit = { NOT = { has_variable = tpa_target } }
    set_country_flag = tpa_choosing
}"""
CLOSE_ACTION = """tpa_free_off = yes
clr_country_flag = tpa_open
clr_country_flag = tpa_choosing
clr_country_flag = tpa_pending"""
PIN = """ROOT = {
    set_variable = { tpa_target = PREV }
    clr_country_flag = tpa_choosing
    clr_country_flag = tpa_pending
    clr_country_flag = tpa_result
}
owner = { ROOT = { set_variable = { tpa_recipient = PREV } } }"""
DEPLOY = """var:tpa_recipient = { set_variable = { ROOT.tpa_before = num_divisions } }
tpa_spawn = yes
var:tpa_recipient = { set_variable = { ROOT.tpa_added = num_divisions } }
subtract_from_variable = { tpa_added = tpa_before }
clr_country_flag = tpa_pending
set_country_flag = tpa_result"""


def check(variable, value):
    return f"check_variable = {{ tpa_{variable} = {value} }}"


def cycle(variable, items, direction):
    """Generate exclusive branches, so a single click cannot cascade."""
    return "\n".join(
        ("if" if i == 0 else "else_if") + " = { limit = { " + check(variable, value)
        + f" }} set_variable = {{ tpa_{variable} = {items[(i+direction) % len(items)]} }} }}"
        for i, value in enumerate(items)
    )


def block(label, lines):
    return label + " = {\n" + indent("\n".join(lines), "    ") + "\n}"


class Panel:
    def __init__(self, name, x, y, width, height, orientation="CENTER_RIGHT",
                 context="player_context", visible=OPEN, paper=False, parent=""):
        self.name = "tpa_" + name
        self.gui = [f'name = "{self.name}"', f"position = {{ x = {x} y = {y} }}",
                    f"size = {{ width = {width} height = {height} }}", f"orientation = {orientation}"]
        if paper:
            self.gui += ["moveable = yes", 'background = { name = "Background" spriteType = "GFX_tiled_window" }']
        self.visible = visible
        self.script = [f"context_type = {context}", f'window_name = "{self.name}"']
        if parent:
            self.script.append(f'parent_window_name = "{parent}"')
        self.effects, self.triggers, self.props = [], [], []
        self.loc = {}

    def render(self):
        fields = [block(k, v) for k, v in (("effects", self.effects), ("triggers", self.triggers),
                                         ("properties", self.props)) if v]
        visible = "visible = { ROOT = { is_ai = no " + self.visible + " } }"
        return block("containerWindowType", self.gui), block(self.name, self.script + [visible] + fields)

    def display(self, name, cond):
        if cond:
            self.triggers.append(f"tpa_{name}_visible = {{ {cond} }}")

    def text(self, name, text, x, y, width, font="hoi_18mbs", cond="", align="center"):
        self.loc["tpa_" + name] = text
        self.gui.append(f'''instantTextBoxType = {{
    name = "tpa_{name}" position = {{ x = {x} y = {y} }}
    text = "tpa_{name}" font = "{font}" format = {align}
    maxWidth = {width} maxHeight = 26 fixedsize = yes alwaystransparent = yes
}}''')
        self.display(name, cond)

    def icon(self, name, sprite, x, y, size=None, frame=None, cond=""):
        if size:
            self.gui.append(f'''containerWindowType = {{
    name = "tpa_{name}" position = {{ x = {x} y = {y} }}
    size = {{ width = {size[0]} height = {size[1]} }}
    background = {{ name = "Background" spriteType = "GFX_{sprite}" }}
}}''')
            return
        more = ""
        if frame:
            more += f" frame = {frame}"
        self.gui.append(f'''iconType = {{
    name = "tpa_{name}" position = {{ x = {x} y = {y} }}
    spriteType = "GFX_{sprite}" {more} alwaystransparent = yes
}}''')
        self.display(name, cond)

    def button(self, name, x, y, text, effect, tip="", sprite="button_221x34",
               cond="", enable="", shortcut="", font="hoi_18mbs", size=None):
        key = "tpa_" + name
        data = [f'name = "{key}" position = {{ x = {x} y = {y} }}',
                f'quadTextureSprite = "GFX_{sprite}" clicksound = click_default']
        if text:
            self.loc[key] = text
            data += [f'buttonText = "{key}" buttonFont = "{font}"']
        if tip:
            self.loc[key + "_tt"] = tip
            data += [f'pdx_tooltip = "{key}_tt"']
        if shortcut:
            data += [f'shortcut = "{shortcut}"']
        if size:
            data += [f"size = {{ x = {size[0]} y = {size[1]} }}"]
        self.gui.append(block("buttonType", data))
        if isinstance(effect, str):
            effect = {"": effect}
        for mod, value in effect.items():
            self.effects.append(block(key + "_" + mod + "click", [value]))
        self.display(name, cond)
        if enable:
            self.triggers.append(f"{key}_click_enabled = {{ {enable} }}")


def panels(integrated=False):
    result = []
    if integrated:
        menu = Panel("menu", 17, 189, 221, 34, "UPPER_LEFT",
                     visible="""has_global_flag = toolpack_enabled
            NOT = { has_global_flag = tp_page_2 }""")
        menu.script.append('parent_scripted_gui = "toolpack_main_container"')
        menu.button("unified", 0, 0, "陆军生成", OPEN_ACTION + """
clr_global_flag = dst_A_enabled
clr_global_flag = dst_B_enabled
clr_global_flag = toolpack_enabled""", "打开统一的陆军生成面板。")
        result.append(menu)
    start = Panel("entry", -162, 99, 123, 34, "UPPER_RIGHT", visible=f"NOT = {{ {OPEN} }}")
    start.button("open_button", 0, 0, "陆军生成", OPEN_ACTION,
                 r"打开陆军生成设置\n§YCtrl + Shift + G§!  开关面板", "button_123x34",
                 shortcut="ctrl+shift+G")
    result.append(start)
    pick = Panel("pick", -127, -206, 254, 64, "CENTER_DOWN", "selected_state_context",
                 OPEN + " " + CHOOSING)
    pick.gui += ['background = { name = "Background" spriteType = "GFX_tiled_window_small" }']
    pick.button("pin", 16, 15, "选用  [This.GetName]", PIN,
                r"锁定地图所选州及其所有国。\n确认前不会生成部队。")
    result.append(pick)
    p = Panel("army", -364, -361, 270, 722, paper=True)
    p.text("title", "陆军生成", 16, 12, 228, "hoi_24header")
    p.button("close", 225, 8, "", CLOSE_ACTION, "关闭并取消本国编制费用减免", "closebutton",
             shortcut="ctrl+shift+G")
    p.icon("paper", "tiled_paper_flat_bg", 12, 43, (246, 136))
    linked = "has_variable = tpa_target"
    p.text("place", "[?tpa_target.GetName]", 18, 52, 234, "hoi4_typewriter22", linked)
    p.text("owner", "接收国   [?tpa_recipient.GetName]", 18, 76, 234, "hoi4_typewriter16", linked)
    p.text("where", "部署目标", 18, 52, 234, "hoi4_typewriter22", "NOT = { has_variable = tpa_target }")
    p.text("where_hint", "在地图上点本国或外国的州", 18, 76, 234, "hoi4_typewriter16",
           "NOT = { has_variable = tpa_target }")
    p.text("control", "接收国完全控制该州", 18, 99, 234, "hoi4_typewriter16",
           "tpa_safe = yes NOT = { " + CHOOSING + " }")
    p.text("disputed", "归属或控制不符，已暂停部署", 18, 99, 234, "hoi4_typewriter16",
           linked + " tpa_safe = no NOT = { " + CHOOSING + " }")
    p.text("select_hint", "点地图下方的「选用」锁定", 18, 99, 234, "hoi4_typewriter16", CHOOSING)
    p.button("change", 24, 128, "从地图重新选州", RESET + "\nset_country_flag = tpa_choosing",
             "点击目标州，再在地图下方锁定接收国。", cond=f"NOT = {{ {CHOOSING} }}")
    p.button("cancel", 24, 128, "取消选州", "clr_country_flag = tpa_choosing",
             "保留之前锁定的州和接收国。", cond=CHOOSING, enable=linked)

    p.icon("template_bg", "tiled_window_small", 12, 178, (246, 152))
    p.text("template", "§Y接收国编制§!", 18, 186, 234)
    for name, y, string, items, tip in (
        ("slot", 207, "[TpaSlot]", range(1, len(army.SLOTS)+1), "切换接收国编制名"),
        ("preset", 242, "[TpaPreset]", range(len(presets.PRESETS)), "选择新建编制的兵种"),
        ("battalions", 277, "[?tpa_battalions|0] 营", presets.SIZES, "选择新建编制的营数"),
    ):
        cond = "" if name == "slot" else "tpa_exists = no"
        p.text(name + "_value", string, 54, y+7, 162, "hoi_16mbs", cond)
        for d, label in ((-1, "decrease"), (1, "increase")):
            p.button(name + "_" + label, 26 if d < 0 else 211, y, "", RESET + "\n" + cycle(name, items, d),
                     tip, "naval_" + label + "_amount", cond)
    p.text("saved", "§G使用该国已保存的编制§!", 18, 247, 234, cond="tpa_exists = yes")
    p.text("edit_hint", "本国编制    U  →  编辑  →  保存", 15, 280, 240, "hoi_16mbs",
           "tpa_exists = yes var:tpa_recipient = { tag = ROOT }")
    p.text("foreign_hint", "§Y外国编制不会同步本国修改§!", 15, 280, 240, "hoi_16mbs",
           "tpa_exists = yes var:tpa_recipient = { NOT = { tag = ROOT } }")
    p.button("free_on", 24, 320, "减免本国编制费用", "tpa_free_on = yes",
             r"仅影响玩家本国，持续一个游戏日。\n请暂停游戏再编辑，保存前检查经验消耗。", cond=f"NOT = {{ {FREE} }}")
    p.button("free_off", 24, 320, "取消本国费用减免", "tpa_free_off = yes",
             "关闭面板也会立即取消减免。", cond=FREE)
    p.icon("xp_bg", "tiled_window_small", 12, 356, (246, 179))
    p.text("xp_title", "§Y初始经验§!", 20, 363, 230)
    for i, value in enumerate(XP):
        y = 386 + 27 * i
        name = "level_" + str(i)
        expr = check("experience", value)
        p.button(name, 34, y-3, f"$UNIT_LEVEL_{i}$", RESET + f"\nset_variable = {{ tpa_experience = {value} }}",
                 "选定新生成部队的经验等级，不改变国家陆军经验。", "sort_button_202x29", font="hoi_16mbs")
        p.icon(name + "_badge", "unit_level", 45, y-2, frame=i+1)
        p.icon(name + "_on", "generic_checkbox3_orange", 199, y, frame=2, cond=expr)
        p.icon(name + "_off", "generic_checkbox3_orange", 199, y, frame=1, cond=f"NOT = {{ {expr} }}")
    p.text("kit", "初始装备   §Y[?tpa_equipment|%0]§!", 22, 538, 226, cond="check_variable = { tpa_equipment > 0 }")
    p.text("kit_min", "初始装备   §Y约 0%§!", 22, 538, 226, cond=check("equipment", 0))
    p.icon("track", "scroll_track_horisontal", 59, 569, (152, 12))
    for i in range(11):
        p.button("tick_" + str(i), 57+i*14, 565, "",
                 f"{RESET}\nset_variable = {{ tpa_equipment = {i/10:g} }}\ntpa_update_marker = yes",
                 f"初始装备  {i*10}%" if i else "最低档按 0.1% 配发", "tiled_window_transparent", size=(14, 20))
    p.icon("knob", "scroll_drager", 57, 567)
    p.props.append("tpa_knob = { x = tpa_marker }")
    p.icon("qty_bg", "tiled_window_small_small", 17, 591, (236, 43))
    p.text("quantity", "§Y[?tpa_count|0]§!  师", 60, 602, 150)
    for sign, label, verb in ((-1, "decrease", "减少"), (1, "increase", "增加")):
        x = 24 if sign < 0 else 213
        sprite = "naval_" + label + "_amount"
        p.button("kit_" + label, x, 558, "", {
            mod: f"{RESET}\nadd_to_variable = {{ tpa_equipment = {sign*step/100:g} }}\n"
                 "clamp_variable = { var = tpa_equipment min = 0 max = 1 }\ntpa_update_marker = yes"
            for mod, step in (("", 1), ("shift_", 10))},
            f"{verb}装备 1%\\nShift + 点击   {verb} 10%\\n零档按 0.1% 配发。", sprite)
        p.button("qty_" + label, x, 596, "", {
            mod: f"{RESET}\nadd_to_variable = {{ tpa_count = {sign*step} }}\n"
                 "clamp_variable = { var = tpa_count min = 1 max = 500 }"
            for mod, step in STEPS},
            f"点击   {verb} 1 师\\nShift + 点击   {verb} 5 师\\nCtrl + 点击   {verb} 10 师"
            f"\\nCtrl + Shift + 点击   {verb} 50 师\\n每批 1 至 500 师", sprite)
    ready = "NOT = { " + CHOOSING + " }"
    p.text("status", "[TpaStatus]", 14, 640, 242, "hoi_16mbs")
    p.button("build", 24, 669, "在接收国建立编制", "tpa_build = yes",
             r"按预设新建国家编制，不会立即出兵。\n本国可按 U 后点击「编辑」。\n§Y接收国缺少可用型号时，部队可能缺装。§!",
             cond="tpa_exists = no", enable="tpa_safe = yes " + ready)
    p.button("review", 24, 669, "生成部队", "set_country_flag = tpa_pending",
             r"请核对接收国、编制名称和师数。\n§Y缺少可用型号时，装备可能不足。§!", cond=f"tpa_exists = yes NOT = {{ {PENDING} }}",
             enable="tpa_safe = yes " + ready)
    p.button("confirm", 24, 669, "确认生成  [?tpa_count|0] 师", DEPLOY,
             r"为 [?tpa_recipient.GetName] 生成 [TpaSlot]。\n使用对方已保存的同名编制，未保存的修改不生效。",
             cond="tpa_exists = yes " + PENDING, enable="tpa_safe = yes " + ready)
    result.append(p)
    if integrated:
        for panel in result:
            panel.visible += " NOT = { has_global_flag = tp_is_multiplayer }"
    return result


def compose(integrated=False):
    ui, scripts, loc_scripts = [], [], []
    strings = {"tpa_free_edit": "陆军生成 · 本国编制费用减免",
               "tpa_free_edit_desc": "本国编制费用限时减免，关闭陆军生成后撤销。"}
    for panel in panels(integrated):
        view, script = panel.render()
        ui.append(view)
        scripts.append(script)
        strings.update(panel.loc)

    def dynamic(key, options):
        choices = [f'name = "Tpa{key}"']
        for i, (condition, text) in enumerate(options):
            name = f"tpa_{key}_{i}"
            strings[name] = text
            choices.append(f'text = {{ trigger = {{ {condition} }} localization_key = {name} }}')
        loc_scripts.append(block("defined_text", choices))

    dynamic("Slot", [(check("slot", i), v) for i, v in enumerate(army.SLOTS, 1)])
    dynamic("Preset", [(check("preset", i), v) for i, v in enumerate(presets.PRESETS)])
    dynamic("Status", [(CHOOSING, "请在地图上选州"),
                       ("tpa_safe = no", "§R归属或控制已变，请重新选州§!"),
                       ("tpa_exists = no", "接收国没有此编制"),
                       (PENDING, "§Y[?tpa_recipient.GetName]  ·  [TpaSlot]§!"),
                       ("has_country_flag = tpa_result check_variable = { tpa_added > 0 }",
                        "§G上批已增加 [?tpa_added|0] 师§!"),
                       ("has_country_flag = tpa_result", "§R未检测到新增部队§!"),
                       ("always = yes", "§G[TpaSlot]§!    [TpaRank]")])
    dynamic("Rank", [(check("experience", xp), f"$UNIT_LEVEL_{i}$") for i, xp in enumerate(XP)])
    yml = "\ufeffl_simp_chinese:\n" + "".join(f' {k}:0 "{v}"\n' for k, v in strings.items())
    desc = DESC + ('dependencies={ "Toolpack without the Errors" }\n' if integrated else "")
    return {
        f"{MOD}.mod": desc + f'path="mod/{MOD}"\n',
        f"{MOD}/descriptor.mod": desc,
        f"{MOD}/common/scripted_guis/tpa_army.txt": block("scripted_gui", scripts) + "\n",
        f"{MOD}/common/scripted_effects/tpa_army.txt": "\n".join(
            (INIT, army.bases(presets.effects()), free_edit.effects(), army.effects())),
        f"{MOD}/common/scripted_triggers/tpa_army.txt": army.triggers(),
        f"{MOD}/common/scripted_localisation/tpa_army.txt": "\n\n".join(loc_scripts) + "\n",
        f"{MOD}/common/dynamic_modifiers/tpa_army.txt": free_edit.modifiers(),
        f"{MOD}/interface/tpa_army.gui": block("guiTypes", ui) + "\n",
        f"{MOD}/localisation/simp_chinese/tpa_l_simp_chinese.yml": yml,
    }


def package(integrated):
    output = ROOT / "dist" / ("ToolpackArmy-WithToolpack.zip" if integrated else "ToolpackArmy.zip")
    output.parent.mkdir(exist_ok=True)
    with ZipFile(output, "w") as archive:
        for name, content in compose(integrated).items():
            data = content.encode("utf-8")
            if not integrated:
                file = ROOT / "mod" / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(data)
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)


if __name__ == "__main__":
    package(False)
    package(True)
