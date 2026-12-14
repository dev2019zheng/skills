# Skills

开发工作中积累、打磨的 Agent Skills。

Skills built and refined through everyday development.

## 技能目录

| Skill | 用途 |
| --- | --- |
| [intent-first](skills/intent-first/SKILL.md) | 面向 GPT-6 Astra 与 GPT-6.1 Sol，理解真实意图、减少无谓防御和确认、自然表达并负责完成任务。 |
| [practical-colleague](skills/practical-colleague/SKILL.md) | 复用已有工具保证与项目事实源，减少重复 hash 和几何后校验，保留实验原始结果并完成用户使用链路。 |
| [book-acquisition](skills/book-acquisition/SKILL.md) | 找书/取书/验书/修书/入库：按源类型检索（不限站点）、对版判定、hash 与结构校验、epub 修复与去水印、txt→epub、书库入库。 |
| [book-translation](skills/book-translation/SKILL.md) | 整本书翻译流水线：取源 → 术语规范 → 样章 → 多人分工译校 → 合并成书 → 质检 → 入库备份。 |

## 安装

需要已安装 Node.js，并能运行 `npx`。使用 [Skills CLI](https://skills.sh/docs) 安装，可交互选择技能和目标 Agent：

```bash
npx skills add dev2019zheng/skills
```

将 `intent-first` 全局安装到本机 Codex，供不同项目使用：

```bash
npx skills add dev2019zheng/skills --skill intent-first --agent codex --global --yes
```

如果只希望当前项目使用，在项目目录运行同一命令并去掉 `--global`。

查看仓库提供的技能和本机 Codex 已安装的技能：

```bash
npx skills add dev2019zheng/skills --list
npx skills list --global --agent codex
```

更新已安装的技能：

```bash
npx skills update intent-first --global --yes
```

## 使用

安装后，在 Codex 的下一轮会话中调用：

```text
$intent-first 帮我完成这个任务……
```

每个技能独立存放在 `skills/<skill-name>/` 下，以 `SKILL.md` 为入口，按需附带参考资料和脚本。

## 状态

`intent-first` 已通过技能结构校验，包含设计依据与行为评估场景；尚未完成 Astra 与 Sol 的前后对照评测。

`book-translation` 为书稿级流水线，脚本在 `skills/book-translation/scripts/`，依赖 `python3` 与 `pandoc`。

`practical-colleague` 可通过 `$practical-colleague` 显式调用；安装时将上述 `--skill intent-first` 替换为 `--skill practical-colleague`。技能结构与场景答复已检查，小样本新旧对照尚未证明稳定提升。
