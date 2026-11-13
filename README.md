# Skills

开发工作中积累、打磨的 Agent Skills。

Skills built and refined through everyday development.

## 技能目录

| Skill | 用途 |
| --- | --- |
| [intent-first](skills/intent-first/SKILL.md) | 面向 GPT-6 Astra 与 GPT-6.1 Sol，理解真实意图、减少无谓防御和确认、自然表达并负责完成任务。 |

## 使用

将需要的技能目录复制到你的 Agent 支持的 skills 目录。例如，Codex 用户可以将 `skills/intent-first` 复制到 `~/.codex/skills/intent-first`，然后在会话中使用：

```text
$intent-first 帮我完成这个任务……
```

每个技能独立存放在 `skills/<skill-name>/` 下，以 `SKILL.md` 为入口，按需附带参考资料和脚本。

## 状态

`intent-first` 已通过技能结构校验，包含设计依据与行为评估场景；尚未完成 Astra 与 Sol 的前后对照评测。
