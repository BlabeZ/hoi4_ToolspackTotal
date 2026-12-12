"""Generate player-scoped template and deployment scripts for HOI4 1.20.2."""

import re
from pathlib import Path

DEFAULT_SLOTS = tuple(f"TP-{index:02d}" for index in range(1, 9)) + (
    "Crack Unit", "Crack Unit Type 2", "Crack Unit Type 3",
)


def slot_names(extra):
    """Append exact names without changing the indices of the original slots."""
    names = list(DEFAULT_SLOTS)
    for line in extra.splitlines():
        name = line.strip()
        if not name or name.startswith("#"):
            continue
        if not re.fullmatch(r"[\w .()（）·'、-]{1,24}", name) or len(name.encode("utf-8")) > 48:
            raise ValueError(f"编制名过长或含有脚本保留字符：{name!r}")
        if name.casefold() in {item.casefold() for item in names}:
            raise ValueError(f"重复的编制名：{name!r}")
        names.append(name)
    return tuple(names)


SLOTS = slot_names(Path(__file__).with_name("names.txt").read_text(encoding="utf-8-sig"))


def bases(source: str) -> str:
    # 1.20.2 treats the quoted template name literally in a scripted effect.
    # Resolve it before the engine parses the file, including names with spaces.
    return "\n".join(source.replace("tpa_create_base =", f"tpa_create_{i} =", 1)
                     .replace("$NAME$", name) for i, name in enumerate(SLOTS, 1))


def triggers() -> str:
    lines = [
        "tpa_safe = {",
        "\thas_variable = tpa_target",
        "\thas_variable = tpa_recipient",
        "\tvar:tpa_recipient = {",
        "\t\texists = yes",
        "\t\tvar:ROOT.tpa_target = {",
        "\t\t\tis_owned_by = PREV",
        "\t\t\tis_fully_controlled_by = PREV",
        "\t\t}",
        "\t}",
        "}", "",
        "tpa_exists = {",
        "\thas_variable = tpa_recipient",
        "\tvar:tpa_recipient = {",
        "\t\tOR = {",
    ]
    for index, name in enumerate(SLOTS, 1):
        lines.extend([
            "\t\t\tAND = {",
            f"\t\t\t\tcheck_variable = {{ ROOT.tpa_slot = {index} }}",
            f'\t\t\t\thas_template = "{name}"',
            "\t\t\t}",
        ])
    lines.extend(["\t\t}", "\t}", "}"])
    return "\n".join(lines) + "\n"


def _digits(key: str, source: str, places: int) -> list[str]:
    """Pass only integers through localisation. Supply the decimal point literally."""
    whole = f"tpa_{key}0"
    lines = [
        f"set_temp_variable = {{ {whole} = ROOT.{source} }}",
        f"multiply_temp_variable = {{ {whole} = {10 ** places} }}",
        f"round_temp_variable = {whole}",
    ]
    if source == "tpa_equipment":
        # An exact zero asks the engine for its default. Use 0.001 instead.
        lines.extend([
            "if = {",
            f"\tlimit = {{ check_variable = {{ {whole} = 0 }} }}",
            f"\tset_temp_variable = {{ {whole} = 1 }}",
            "}",
        ])
    for place in range(places, 0, -1):
        digit = f"tpa_{key}{place}"
        lines.extend([
            f"set_temp_variable = {{ {digit} = {whole} }}",
            f"modulo_temp_variable = {{ {digit} = 10 }}",
            f"subtract_from_temp_variable = {{ {whole} = {digit} }}",
            f"divide_temp_variable = {{ {whole} = 10 }}",
        ])
    return lines


def effects() -> str:
    lines = [
        "tpa_build = {",
        "\tif = {",
        "\t\tlimit = { tpa_safe = yes NOT = { tpa_exists = yes } }",
        "\t\tvar:tpa_recipient = {",
        "\t\t\tset_temp_variable = { tpa_kind = ROOT.tpa_preset }",
        "\t\t\tset_temp_variable = { tpa_size = ROOT.tpa_battalions }",
    ]
    for index, name in enumerate(SLOTS, 1):
        lines.extend([
            "\t\t\tif = {" if index == 1 else "\t\t\telse_if = {",
            f"\t\t\t\tlimit = {{ check_variable = {{ ROOT.tpa_slot = {index} }} }}",
            f"\t\t\t\ttpa_create_{index} = yes",
            "\t\t\t}",
        ])
    lines.extend([
        "\t\t}", "\t}", "}", "",
        "tpa_spawn = {",
        "\tif = {",
        "\t\tlimit = {",
        "\t\t\ttpa_safe = yes",
        "\t\t\ttpa_exists = yes",
        "\t\t\tcheck_variable = { tpa_count > 0 }",
        "\t\t\tcheck_variable = { tpa_count < 501 }",
        "\t\t}",
        "\t\tvar:tpa_recipient = {",
        "\t\t\tvar:ROOT.tpa_target = {",
        "\t\t\t\tset_temp_variable = { tpa_amount = ROOT.tpa_count }",
    ])
    for step in _digits("xp", "tpa_experience", 1) + _digits("eq", "tpa_equipment", 3):
        lines.append("\t\t\t\t" + step)
    # Keep the selected state as THIS and its verified recipient as PREV.
    for index, name in enumerate(SLOTS, 1):
        lines.extend([
            "\t\t\t\tif = {" if index == 1 else "\t\t\t\telse_if = {",
            f"\t\t\t\t\tlimit = {{ check_variable = {{ ROOT.tpa_slot = {index} }} }}",
            "\t\t\t\t\tmeta_effect = {",
            "\t\t\t\t\t\ttext = {",
            "\t\t\t\t\t\t\tcreate_unit = {",
            f'\t\t\t\t\t\t\t\tdivision = "division_template = \\"{name}\\" '
            'start_experience_factor = [XP0].[XP1] '
            'start_equipment_factor = [EQ0].[EQ1][EQ2][EQ3]"',
            "\t\t\t\t\t\t\t\towner = PREV",
            "\t\t\t\t\t\t\t\tcount = [AMOUNT]",
            "\t\t\t\t\t\t\t}",
            "\t\t\t\t\t\t}",
        ])
        for arg in ("AMOUNT", "XP0", "XP1", "EQ0", "EQ1", "EQ2", "EQ3"):
            lines.append(f'\t\t\t\t\t\t{arg} = "[?tpa_{arg.lower()}|0]"')
        lines.extend(["\t\t\t\t\t}", "\t\t\t\t}"])
    lines.extend(["\t\t\t}", "\t\t}", "\t}", "}"])
    return "\n".join(lines) + "\n"
