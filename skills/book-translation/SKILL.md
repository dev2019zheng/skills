---
name: book-translation
version: 1.1.0
description: 整本书翻译流水线（取源 → 术语规范 → 样章 → 多人分工译校 → 合并成书 → 质检 → 入库备份）。当用户要求「把这本书翻译成中文 / 整本译完做成 epub / 翻译并校对 / 建中译本并入库备份」，或需要书稿级术语统一、公式与图注规范、epub 构建与结构质检、翻译团队编排时使用。
metadata:
  openclaw:
    emoji: "📖"
    requires:
      bins: ["python3", "pandoc"]
---

# 书稿整本翻译流水线

把一本外文书变成**可校验、可复现、可入库**的中文 epub。核心不是"翻得快"，是**术语全书一致 + 结构零断链 + 每条完成声明有证据**。

## 何时用

- 「把这本书翻译成中文」「整本译完做成 epub」「翻译 + 校对 + 入库」
- 已有零散译文，需要统一术语、合并成册、结构质检
- 需要多人/多 agent 分工译校，且要求可审计的验收

单章/单篇短文翻译不必上这套流水线，直接用 `references/translation-spec.md` 的规范即可。

## 第 0 步：版权门（不可跳过）

动笔前先判许可，决定交付形态（公开 / 私有 / 仅本地）：

| 原书状态 | 译文能不能公开 |
|---|---|
| 公有领域（作者逝世超保护期） | 可以，注明底本 |
| CC BY / BY-SA | 可以，署名 + 同协议 |
| **CC BY-NC-ND** | **不可以**：翻译属改编，ND 禁止公开发布改编作品 |
| 出版社独家中文版权 | 不可以公开，除非拿到书面许可 |
| 无许可（全版权保留） | 仅个人学习/私有备份 |

细则与判定话术见 [references/copyright.md](references/copyright.md)。**私有仓库不等于豁免许可**，只是未构成"向公众发布"。

## 流水线六阶段

```
0 版权门 → 1 取源与清洗 → 2 规范与样章 → 3 分工译校 → 4 合并成书 → 5 质检入库
```

### 1. 取源与清洗

- 官方 PDF/EPUB 优先；`pdftotext -layout` 后**检查文本层**：出现大量 `(cid:NN)`、乱码、断词 → 走 OCR 路线。
- 网页/维基类源站：批量渲染取正文，注意 429 退避；解析用**栈式跳过**而不是计数配对。
- 产出：`full.txt`（分页保留 `\f`）+ 章页边界表 + 章节目录。
- 详见 [references/sourcing.md](references/sourcing.md)。

### 2. 规范与样章（先定规则，再动手）

1. 从底本抽 **200–300 条术语**，建 `glossary.csv`（english,chinese,note）。
2. 写 `翻译规范.md`：术语、公式、图注、脚注、代码块、标点、数字、标题层级、缩写保留。
3. 译 1–2 章样章，跑 `scripts/check_zh.py`，据此把规范升到 v2（把踩过的坑写成条款）。
4. 模板见 [references/translation-spec.md](references/translation-spec.md)；术语流程见 [references/glossary-workflow.md](references/glossary-workflow.md)。

### 3. 分工译校（多 agent / 多人）

- 拓扑：1 主控 + N 译员 + N 勘误（本项目实测 5+5 最优，每员 2–5 章）。
- 每个译员任务卡必须含：**范围（章）/ 术语表 / 规范版本 / 验收命令 / 禁止事项**。
- 勘误只报不改；译员按 findings 修；主控复核。循环上限 2 轮，超限换方法而不是加压。
- 任务卡与门禁写法见 [references/team-orchestration.md](references/team-orchestration.md)。

### 4. 合并成书

```bash
python3 scripts/build_epub.py --dir . --out dist/book-zh.epub \
  --title "书名" --author "原作者" --index 00-译本说明.md \
  --chapter-glob 'zh-ch*.md' --toc-depth 2 --chapter-level 2
```

- 显式白名单，**不用通配吞文件**；构建期变换不动源文件（去 `\notag`、脚注加章前缀）。
- **断言基线**：公式块数、`<math>` 数、图注数、脚注改写数，不符即中止，不产出"看起来对"的包。
- 坑与参数见 [references/epub-build.md](references/epub-build.md)。

### 4b. 插图（译稿必须有图）

原文有图而译文没有「图 N.M 略」，是交付级缺陷。三条路线按优先级：

1. 作者提供每图单独文件（`fig-N.M.pdf/svg`）→ 直接转 PNG 并映射图号；
2. 只有交互图/主题命名资源 → 人工建索引表，逐张对应（数量核对不上就放弃这条路）；
3. 只有成书 PDF → 按图注锚点裁切：`scripts/extract_figures_from_pdf.py`。

裁切后**必做**：重复图检测（md5）、抽 3–5 张目视、体积量化（300 dpi → 调色板 PNG）、
每张图注前插 `![图 N.M](figures/fig-N.M.png)`、构建加 `--resource-path`、断言 `<img>` 数 == media 数 == 期望张数。
文字框/表格类"图"抽不到属正常，交付时点名说明。细则与坑见 [references/figures-from-pdf.md](references/figures-from-pdf.md)。

### 5. 质检与入库

```bash
python3 scripts/check_zh.py zh-ch*.md --min-cjk 8000 --banned banned.txt
python3 scripts/check_epub.py --root dist/book-zh.epub
```

- 章级：汉字数、标题层级、`$$` 配对、`U+FFFD`、裸 TeX、废止写法。
- 成书级：ZIP 完整、mimetype 首位且 STORED、manifest/spine 一致、页内链接断链 0、正文规模。
- 入库与备份（目录规范、索引、镜像验收口径）见 [references/library-backup.md](references/library-backup.md)。

## 质量门（硬性）

| 门 | 判据 | 不过怎么办 |
|---|---|---|
| 术语一致 | 同一英文词全书一种译法；废止写法 0 命中 | 全书 grep，列清单批量改，改后复跑 |
| 结构完整 | 章序、TOC、公式编号与底本对应 | 对底本逐章核 `\tag` |
| 零裸 TeX | epub 里 `$$`/`\command` 不得裸露 | 构建脚本兜底 + 成品扫描 |
| 零断链 | manifest/spine/页内 href 全命中 | 修 href，不改结构 |
| 可复现 | 同输入两次构建字节一致 | 固定时间戳、排序、去随机 |

**验收口径**：报告"完成"必须附命令输出；被测文件自身在镜像/备份集合内时，基线用「文件数不变 + 两端字节恒等」，绝对字节只作快照。

## 关键坑（省你几天）

1. `pandoc --split-level` 在 2.17 不存在 → 用 `--epub-chapter-level`。
2. `--css` 是**替换**默认样式而非叠加 → 要保留默认样式就先抽出来再追加。
3. `\notag` 在 texmath 里不支持 → 构建期去掉，编号由 `\tag{}` 提供。
4. MathML 断言用 `<math>` 与 `<annotation>` 1:1，别数 `$$`。
5. epub `data-number` 可能比印刷编号大 1（title_page 被计为第 1 文档）——不是 bug，别回退重打包。
6. 跨章脚注 `[^1]` 撞号 → 构建期加章前缀。
7. 逐页 `action=parse&page=` 慢且触发 429 → 一次批量 `action=parse&text=`。
8. MT 输出不能全信：术语、公式、图注必须人工过一遍；"看起来通顺"是最贵的错。

## 目录

```
references/copyright.md         版权判定与交付形态
references/sourcing.md          取源、文本层检测、OCR、网页批量抓取
references/translation-spec.md  翻译规范模板（可直接改名使用）
references/glossary-workflow.md 术语抽取、审查、一致性
references/team-orchestration.md 多 agent 任务卡、门禁、失败处理
references/epub-build.md        pandoc 构建、CSS、断言基线
references/library-backup.md    书库规范、索引、镜像与恢复演练
scripts/check_zh.py             章级质检
scripts/build_epub.py           合并构建
scripts/check_epub.py           epub 结构质检
examples/case-udl.md            实战案例（不含原文/译文正文）
```
