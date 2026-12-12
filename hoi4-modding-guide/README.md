# 钢铁雄心 IV 模组开发指南

适用于 Windows 上的本地开发。初次制作可先读 01 和 02，用 03 串起一次事件，再按 09 准备隔离测试。已有脚本时，可以直接用下表查问题。

## 按问题找章节

| 章节 | 能解决什么 |
|---|---|
| [01 目录与文件规范](01-standards.md) | 分清安装目录、资料目录和模组根目录，检查两份描述符、编码与覆盖顺序 |
| [02 脚本接口](02-scripting-api.md) | 查一条命令对谁生效、在什么条件下执行，以及变量保存在哪里 |
| [03 入门练习](03-first-mod.md) | 阅读四段脚本和两种语言文本，检查事件如何防止重复奖励 |
| [04 专题路线](04-topic-guides.md) | 按事件、国策、决议、人物、国家、科技、地图、图像、声音和 AI 定位文件 |
| [05 调试与发布](05-debug-release.md) | 从实际症状查日志，缩小复现范围，复核版本和发布包 |
| [06 来源与适用范围](06-sources.md) | 区分已保存的资料、历史查阅记录和待复核的网页入口 |
| [07 交互界面](07-scripted-gui.md) | 追踪按钮、窗口开关、动态列表、点击和刷新 |
| [08 修正查询](08-modifiers.md) | 用中文反查脚本键，区分同名、对象、单位和来源 |
| [09 隔离测试与恢复](09-test-workflow.md) | 保护日常播放集和存档，排查加载、组合冲突与性能问题 |

## 离线查阅

| 要查的资料 | 本地文件 | 使用提示 |
|---|---|---|
| 制作与控制台 | [制作总览](references/wiki/Modding.txt) · [控制台命令](references/wiki/Console_commands.txt) | Wiki 修订 105601 和 105588。英文全文可直接搜索 |
| 效果与条件 | [Effects](references/api/effects.md) · [Triggers](references/api/triggers.md) | 553 条效果，598 条条件。搜索 `##` 后的命令名，看 `Scope` 允许的对象 |
| 修正 | [Modifiers](references/api/modifiers.md) · [原版中英修正表](references/vanilla-modifiers-1.19.3.0.csv) | 社区手册收录 764 条，原版 v1.19.3.0 表按具体键展开为 4,484 行 |
| 进阶语法 | [数学表达式、集合、动态变量与本地化](references/api/advanced.md) | 可按章节名查 `script_math_functions`、`script_collection_input`、`dynamic_variables` |
| 程序可读索引 | [接口索引](references/api/inventory.json) · [规则位置索引](references/api/cwt-alias-index.json) | 1,915 条文档记录，1,610 处效果或条件声明。位置以本目录为起点 |
| 编辑器规则 | [CWTools 说明](references/cwtools-hoi4-config/README.md) · [规则目录](references/cwtools-hoi4-config/Config/) | 查看字段、参数类型和允许的作用域。`.cwt` 是社区校验规则，不能放进模组当游戏脚本 |

**查一条效果的例子**　先在 [Effects](references/api/effects.md#add_political_power) 找到 `add_political_power`，再在 [effects.cwt](references/cwtools-hoi4-config/Config/effects.cwt) 搜索 `alias[effect:add_political_power]`。它的上一行标出作用对象是国家。最后对照[练习](03-first-mod.md)里这行命令放在什么位置。

## 版本与署名

- 本地整理日期为 2026-12-12。教程与社区资料的原始检索日期为 2026-10-24。所有示例都放在文档中，仅供学习。游戏更新后请以目标版本文档、原版用例和隔离实测为准。
- 两篇 Wiki 正文由 HOI4 Wiki 社区贡献者编写。文件头保留原文、修订、贡献历史与许可链接。正文由网页转为纯文本，描述符示例的数字工坊编号已改为占位符。Wiki 正文及对应中文改写沿用 [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/)。详见[两份快照记录](sources-wiki.json)。
- CWTools 配置与接口资料保留 [MIT 许可](references/cwtools-hoi4-config/LICENSE)。本地版筛除了专用扩展，修改记录见[上游版本及差异](references/github-snapshot.json)。社区规则与游戏版本的精确对应关系尚未确认。
- 教学代码保留[原示例的 MIT 许可](references/LICENSE-examples.txt)。原版修正表由历史引擎文档和本地化索引提取，名称来源与计数限制见 [08](08-modifiers.md)。公开分发前应单独核对各项资料的使用范围。
