"""Generate ordinary HOI4 division templates in the recipient country's scope."""

PRESETS = ("步兵", "骑兵", "摩托化", "轻装甲", "机械化", "装甲＋摩步", "装甲＋机步")
SIZES = (1, 2, 4, 5, 8, 10, 16, 20)

_BATTALIONS = ("infantry", "cavalry", "motorized", "light_armor", "mechanized")
_ESCORTS = ("motorized", "mechanized")
_MEDIUM_TANKS = {1: 0, 2: 1, 4: 2, 5: 3, 8: 4, 10: 6, 16: 9, 20: 12}
_MAX_ROWS = 5


def _columns(unit: str, count: int) -> list[list[str]]:
    """Balance battalions across the fewest legal single-type regiments."""
    if not count:
        return []
    width = (count + _MAX_ROWS - 1) // _MAX_ROWS
    rows, extra = divmod(count, width)
    return [[unit] * (rows + (x < extra)) for x in range(width)]


def format_grid(kind: int, size: int) -> list[list[str]]:
    """Return columns indexed by x then y, using the actual battalion count."""
    if type(kind) is not int or not 0 <= kind < len(PRESETS):
        raise ValueError(f"Invalid preset index {kind!r}")
    if type(size) is not int or size not in SIZES:
        raise ValueError(f"Invalid battalion count {size!r}")
    if kind < len(_BATTALIONS):
        return _columns(_BATTALIONS[kind], size)
    tanks = _MEDIUM_TANKS[size]
    escort = _ESCORTS[kind - len(_BATTALIONS)]
    return _columns("medium_armor", tanks) + _columns(escort, size - tanks)


def effects() -> str:
    """The caller checks name availability and sets tpa_kind and tpa_size."""
    lines = ["tpa_create_base = {"]
    for kind in range(len(PRESETS)):
        lines.append("\tif = {" if kind == 0 else "\telse_if = {")
        lines.append(f"\t\tlimit = {{ check_variable = {{ tpa_kind = {kind} }} }}")
        for size in SIZES:
            lines.append("\t\tif = {" if size == SIZES[0] else "\t\telse_if = {")
            lines.extend([
                f"\t\t\tlimit = {{ check_variable = {{ tpa_size = {size} }} }}",
                "\t\t\tdivision_template = {",
                '\t\t\t\tname = "$NAME$"',
                "\t\t\t\tregiments = {",
            ])
            for x, column in enumerate(format_grid(kind, size)):
                for y, unit in enumerate(column):
                    lines.append(f"\t\t\t\t\t{unit} = {{ x = {x} y = {y} }}")
            lines.extend(["\t\t\t\t}", "\t\t\t}", "\t\t}"])
        lines.append("\t}")
    lines.append("}")
    return "\n".join(lines) + "\n"
