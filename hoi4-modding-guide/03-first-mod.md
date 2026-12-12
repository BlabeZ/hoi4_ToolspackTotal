# 03 从零做一个小模组

用控制台打开事件，点击选项后，当前国家应获得 25 点政治点数和一个民族精神。第二次点击时，国家标记（flag）会让脚本跳过已经发过的奖励。通过这两次操作，可以同时检查加载、本地化、事件、条件、效果和修正。

本章只提供教学片段，`demo` 是示例前缀。开始实践前，先按[隔离测试清单](09-test-workflow.md)准备独立资料目录、单独播放集和新存档。示例尚未经过游戏实测。

## 1. 准备编辑环境

推荐 VS Code + [CWTools](https://github.com/cwtools/cwtools-vscode)。用 [HOI4 Mod Utilities](https://github.com/herbix/hoi4modutilities) 辅助预览国策、事件图、科技、地图、GUI、GFX，预览不能替代引擎验证。配置它们时分别选择真实的 HOI4 安装目录。

使用编辑器时，打开实际模组根目录。先确认工具识别的游戏和安装路径。游戏更新后重新生成原版缓存（vanilla cache）。手动规则的设置见 [CWTools 说明](references/cwtools-hoi4-config/README.md)。本资料中的规则经过筛选，适合查阅，未用编辑器验证。

## 2. 创建并定位模组

在隔离环境中使用启动器的创建入口。旧版菜单为 “All installed mods → Upload mod → Create a mod”，以实际界面为准。只需创建本地项目，无需上传。核对[两份描述符的分工](01-standards.md)，确认外部 `.mod` 的 `path` 指向下图的 `my_mod/`，不要指向资料目录。

下面是练习所需的相对路径。把第 3 节的四段脚本和第 4 节的两段文本分别保存到对应位置。

```text
my_mod/
├── descriptor.mod
├── events/demo_events.txt
├── common/ideas/demo_ideas.txt
├── common/scripted_effects/demo_effects.txt
├── common/scripted_triggers/demo_triggers.txt
└── localisation/
    ├── english/demo_l_english.yml
    └── simp_chinese/demo_l_simp_chinese.yml
```

本例无需 `replace_path`，也不需要改原版文件。在隔离播放集中只启用本练习，避免同名订阅版参与测试。[加载和描述符依据](https://hoi4.paradoxwikis.com/Modding)

## 3. 先看四个脚本文件如何配合

第一段写入 `events/demo_events.txt`。

```text
add_namespace = demo

country_event = {
    id = demo.1
    title = demo.1.t
    desc = demo.1.d
    is_triggered_only = yes

    option = {
        name = demo.1.a
        if = {
            limit = { demo_can_receive_reward = yes }
            demo_grant_reward = yes
        }
    }
}
```

`is_triggered_only = yes` 表示此教学事件通过其他调用入口触发，本例使用控制台。显示的标题、说明和按钮都引用本地化 key。第二、三段分别写入注释标注的文件。

```text
# common/scripted_triggers/demo_triggers.txt
# Requires country scope.
demo_can_receive_reward = {
    NOT = { has_country_flag = demo_reward_received }
}
```

```text
# common/scripted_effects/demo_effects.txt
# Requires country scope.
demo_grant_reward = {
    add_political_power = 25
    add_ideas = demo_training_spirit
    set_country_flag = demo_reward_received
    log = "DEMO: reward granted"
}
```

第四段写入 `common/ideas/demo_ideas.txt`。

```text
ideas = {
    country = {
        demo_training_spirit = {
            allowed = { always = yes }
            removal_cost = -1
            modifier = {
                political_power_gain = 0.10
            }
        }
    }
}
```

`add_political_power` 是一次性效果，`political_power_gain` 是民族精神持续提供的日增益修正。为减少资源依赖，示例没有指定自定义图片，完成基本验证后再参照目标版本原版配置图片与 sprite。

对应结构已经对照 [events.cwt](references/cwtools-hoi4-config/Config/events.cwt)、[ideas.cwt](references/cwtools-hoi4-config/Config/common/ideas.cwt)、[scripted 规则](references/cwtools-hoi4-config/Config/common/scripted_effects_locs_and_triggers.cwt) 与 [effects.cwt](references/cwtools-hoi4-config/Config/effects.cwt)。这是结构核对，不等同于运行证明。

## 4. 本地化必须单独检查

简中内容写入 `localisation/simp_chinese/demo_l_simp_chinese.yml`。

```yaml
l_simp_chinese:
 demo.1.t:0 "模组加载测试"
 demo.1.d:0 "这是一个用于验证事件、条件与民族精神的教学事件。"
 demo.1.a:0 "领取一次性奖励"
 demo_training_spirit:0 "训练计划"
 demo_training_spirit_desc:0 "教学民族精神会增加每日政治点数。"
```

英文内容写入 `localisation/english/demo_l_english.yml`。

```yaml
l_english:
 demo.1.t:0 "Mod Loading Test"
 demo.1.d:0 "A tutorial event for checking events, conditions, and national spirits."
 demo.1.a:0 "Claim the one-time reward"
 demo_training_spirit:0 "Training Programme"
 demo_training_spirit_desc:0 "Tutorial national spirit: increases daily political power gain."
```

两份 `.yml` 都要另存为 **UTF-8 带 BOM**，四份脚本使用 **UTF-8 无 BOM**。名称、描述和选项对应的五个键应当一一匹配。[Wiki 本地化概述](https://hoi4.paradoxwikis.com/Modding#Localisation)

## 5. 在游戏中验收

1. 只给隔离测试加 `-debug` 启动参数，启用练习用的播放集。
2. 查看主菜单和日志，确认模组确实加载，开始非铁人模式新游戏，暂停时间。
3. 选择政治点数离上限至少还有 25 点的国家，记录当前数值，然后打开控制台输入 `event demo.1`，使用当前玩家国家作为目标。
4. 检查标题、正文和按钮是否显示文字，点击后政治点数应增加 25，并出现教学民族精神。
5. 悬停查看政治点数日增益提示中的民族精神贡献，不只看最终总值，因为它还受其他修正影响。
6. 再次执行同一事件并点击选项，应因 flag 条件不再增加政治点数，也不应重复执行奖励日志。
7. 在 `logs/game.log` 中搜索 `DEMO`，在 `logs/error.log` 中检查本例相关新增报错。
8. 保存、退出、读档，再验证 flag 与民族精神是否符合预期。最后不带 `-debug` 正常启动检查一次，再按隔离测试清单收尾。

`event` 和 `reload loc` 等命令的说明见 [离线控制台指南](references/wiki/Console_commands.txt)。控制台强制触发可以验证效果，但不能证明自然触发、AI 选择或完整游戏流程正确。

## 6. 下一步练习

| 练习 | 改动 | 应验收 |
|---|---|---|
| 给事件加使用条件 | 修改 scripted trigger | 满足和不满足条件的国家都测试 |
| 用决议触发事件 | 增加 category 与 decision，在 `complete_effect` 调用事件 | 可见性、可用性、成本、重复点击 |
| 用国策调用奖励 | 在国策 `completion_reward` 调用同一 scripted effect，并按需要加防重条件 | 奖励对象、前置关系、已完成状态 |
| 添加图标 | `gfx/` 纹理与 `interface/*.gfx` sprite | 图片路径、大小写、透明度和 sprite 名一致 |
| 改为定时或历史事件 | 使用有明确作用域的入口 | 发生频率、日期、存读档后行为、AI 情况 |

决定扩大范围前，先完成本章的验证记录，再阅读 [专题路线](04-topic-guides.md) 和 [调试发布清单](05-debug-release.md)。

[返回开发指南](README.md)
