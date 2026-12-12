# 08 修正查询 · 找键、看作用对象、核对显示

**先确定你要改变或读取谁的哪个数值。** 例如，事件立刻增加政治点数用的是效果 `add_political_power`，民族精神持续增加每日政治点数用的是修正 `political_power_gain`。找对字段后，还要确认它在哪种对象上生效。

## 1. 两份索引怎么选

| 目的 | 查阅入口 | 数据范围 |
|---|---|---|
| 查名称、类型和动态分组 | [社区修正手册](references/api/modifiers.md) · [原始条目索引](references/api/inventory.json) | 764 条修正文档，含动态组，匹配的游戏版本未确定 |
| 用中文名、英文名或完整键反查原版记录 | [原版修正表 CSV](references/vanilla-modifiers-1.19.3.0.csv) | 原版 v1.19.3.0，整理于 2026-10-24。722 个固定键加上 42 组模板展开的 3,762 个键，共 4,484 个 |
| 查某个对象能读什么值 | [进阶手册的动态变量](references/api/advanced.md#dynamic_variables) | 按对象查说明，再与目标游戏的 `documentation/dynamic_variables_documentation.md` 对照 |

两份索引的版本和计数方式各自独立。不能把文档条数和展开后的键数相减来判断缺漏。

### 用中文反查

在本指南目录打开 PowerShell，可以按中文名列出所有候选。也可用表格工具按 UTF-8、逗号分隔打开 CSV，列类型选文本以免自动改写键名。

```powershell
$rows = Import-Csv -Encoding UTF8 -LiteralPath './references/vanilla-modifiers-1.19.3.0.csv'
$rows | Where-Object { $_.name_zh -like '*政治点数*' } |
    Select-Object key, name_zh, engine_categories, doc_line
```

例如 `political_power_gain` 在这份历史表里对应“每日政治点数获取”，`doc_line` 为 4418。到其他版本请重新搜索键名，行号会变。

### 读懂每一列

| 列 | 含义和限制 |
|---|---|
| `key` | 脚本中的具体键。按原始大小写核对，中文重名时分别保留 |
| `name_zh`、`name_en` | 中英文参考名。79 项没有可靠中文名，空值保留 |
| `localisation_key_zh`、`localisation_key_en` | 对应语言的文本键。缺失时先查原版语言文件 |
| `localisation_method` | 名称匹配方法。`template_derived` 表示按模板组合的参考名，共 2,973 项。`unmatched` 表示未匹配 |
| `registry_kind`、`template`、`parameter` | 固定键或模板展开键、模板及其参数。搜不到完整键时回查模板与允许的参数 |
| `engine_categories` | 原版文档给的分类，多个分类用竖线分隔。使用前另查允许的作用域 |
| `doc_display`、`doc_line` | 原版文档的显示类型、精度与 `documentation/modifiers_documentation.md` 中的行号 |
| `definition_count`、`file_count` | 原版静态扫描中归为修正定义的赋值次数、涉及的文件数。只用于寻找用例 |

历史统计扫描了 `common/`、`events/`、`history/` 下的 4,404 份规则文件。扫描时按父块区分定义、条件、变量操作和同名引用，共有 888 个键出现过定义赋值。零次命中只说明该扫描范围没有发现赋值。出现频率不能用来判断运行时生效次数或强度。

## 2. 确定数值存在哪里

1. 从脚本的完整父块往外读。区分普通 `modifier`、针对特定对象的 `targeted_modifier` 和 `equipment_bonus` 等嵌套块。即使它们出现在同一个文件里，读数对象也可能不同。
2. 区分国家持有、仅在某种条件下应用的值，以及州、将领或其他对象自己持有的值。在已确认 `ROOT` 是国家的上下文，`[?ROOT.modifier@political_power_gain]` 可以作为国家读数的测试表达式。州、将领和所辖单位另查 `modifier@`、`leader_modifier@`、`unit_modifier@` 等相应入口。
3. 对指定目标的效果保留目标信息。对人物沿“已拥有 → 当前职位 → 有效特质 → 修正”核对。对动态修正追踪添加、条件、变量变化和移除。文件中存在定义只表示它可能生效。
4. 把引擎读到的合计、能追溯到的来源和最终结算结果分开标注。无法解释的差值保留为待核对项。不要把已经包含在合计里的来源再次相加。

## 3. 同名、单位和精度

- 同名时先核对内部键、归属对象、固定增量与比例系数。一个文本键可能服务多个脚本键。需要区分时给显示名补上“固定值”“比例”或具体对象。
- 查目标版本原版的精确格式串。既有模板中，`%` 会把小数放大 100 倍再显示百分号，`%%` 只附加百分号。例如原值 `0.05` 用前者和原值 `5` 用后者都可能显示 `5%`。保留原始值，避免重复换算，另查正负号、颜色和小数位。
- `Boolean` 按开关检查。`Number` 和显示精度不足以决定单位，`_factor` 后缀也不足以决定叠加公式。小变化被舍入为零时，先提高测试显示精度。

## 4. 做一次可重复的核对

用同一存档副本、同一个对象，依次记录“无来源 → 添加一个已知来源 → 改变条件或数值 → 移除”。每一步记下原始读数、界面显示、原版提示和刷新时机。再换一个不满足条件的对象做反向检查，最后存读档复查。对照结果只适用于已测的版本、对象和条件。

[返回开发指南](README.md) · [脚本作用域](02-scripting-api.md) · [界面刷新](07-scripted-gui.md)
