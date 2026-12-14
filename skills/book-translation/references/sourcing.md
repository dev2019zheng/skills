# 取源与清洗

## 一、优先级

1. 官方 EPUB（结构最好，直接拆）
2. 官方 PDF（文本层可用时最省事）
3. 网页/维基类源站（需批量渲染）
4. 扫描件（OCR，最贵）

## 二、PDF：先验文本层

```bash
pdftotext -layout book.pdf full.txt
grep -c '(cid:' full.txt          # >0 说明字体缺映射，文本层不可用
grep -c $'\ufffd' full.txt        # 替换字符同理
```

- 断词、连字符、页眉页脚混入：用页边界切章，再按 `\f` 分页核对。
- 中文/数学混排缺字：换 `pdftotext -raw`、`mutool draw -F txt`、`pdftohtml -xml` 各试一遍。
- 都不行 → OCR。

## 三、OCR 路线（扫描件/图片型 PDF）

```bash
# 1) 渲染高分辨率页面（300–400 dpi）
pdftoppm -r 350 -png book.pdf pages/p
# 2) 识别（中英混排用 chi_sim+eng）
tesseract pages/p-001.png out -l chi_sim+eng --psm 3
# 3) 合并、去页眉页脚、按页边界切章
```

- OCR 只保证"有字"，**公式与上下标必错**：公式区域单独裁图重识别或人工补。
- 识别后必做：`U+FFFD` 计数、常见误识表（rn→m、l→1、O→0）抽查。

## 四、网页/维基类源站

- **不要逐页取**：`action=parse&page=X` 一页一次请求，慢且 429。用一次批量：
  `action=parse&text=<div data-chap=N>{{:页面}}</div>`，渲染后按标记切块。
- 目录提取优先 `* [[页面|显示名]]`，取不到再退回子页/整页。
- 解析正文用**栈式跳过**：进入 `class=navbox/licensetpl/sup/style/script` 压栈，结束弹栈；不要用计数配对（嵌套会错位导致正文全丢）。
- 限速 0.5–1s/req，429 指数退避 8s×n，最多 5 次。
- 清洗：截首尾导航与版权页脚（"本作品收錄於…"、"Public domain"、"此版本取自…"）。
- 繁体→简体：`opencc`（`OpenCC('t2s')`），保留术语表指定词形。

## 五、EPUB 拆包与修复

```bash
unzip -o book.epub -d src/
xmllint --noout src/EPUB/content.opf      # 结构自检
```

常见加工本问题与处置：

| 问题 | 处置 |
|---|---|
| 文件名无扩展名（`chapter1`） | 补 `.xhtml`，同步改 manifest/toc/页内链接 |
| 图片扩展名错（`.jfif` 存 PNG/JPG） | 统一 `.jpg`，同步 manifest |
| 水印页/推广段 | 删节点 + 删对应图片 + 改 OPF `dc:subject` |
| 相对链接含片段（`x#footnote-8-56`） | 按当前文件目录重算相对路径 |
| zip 顺序错 | `mimetype` 用 STORED 放首位，其余 DEFLATED |

修完必跑：`testzip`、manifest 全命中、spine idref 有效、页内断链 0。
