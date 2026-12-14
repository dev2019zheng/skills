---
name: book-acquisition
version: 1.0.0
description: 找书、取书、验书、修书、入库的通用流水线（不限站点）。当用户要求「帮我搞到这本书的电子版 / 找某书的 epub / 下载某本书 / 把这本书转成 epub / 修复这个 epub / 把书入库备份」，或需要按 ISBN/书名判定版本、比对多个书源、校验下载完整性、修掉加工本水印与结构错误时使用。
metadata:
  openclaw:
    emoji: "🔎"
    requires:
      bins: ["python3"]
---

# 找书 / 取书 / 验书 / 修书

目标不是"下到文件"，是**下到对的那一版，并且能证明它是对的**。站点会换域名、镜像会挂，所以本 skill 按**源类型**组织，不按域名。

## 何时用

- 「帮我找 X 的电子版」「要 epub」「这本有没有中文版」
- 已有文件但怀疑不对版（页数不符、缺章、水印、乱码）
- 抓来的 epub 打不开/断链/文件名没扩展名
- 要把 txt/md/pdf 转成可读 epub 并入书库

## 五步流程

```
1 认书（ISBN/版次/页数） → 2 判许可与可得性 → 3 多源检索 → 4 下载与校验 → 5 归一/修复/入库
```

### 1. 认书：先把"哪一版"钉死

```bash
# ISBN / 书名 → 元数据（页数、出版社、年份、版次）
curl -s "https://openlibrary.org/api/books?bibkeys=ISBN:9780262048330&format=json&jscmd=data"
curl -s "https://www.googleapis.com/books/v1/volumes?q=isbn:9780262048330"
```

必须拿到：**书名（原文/中译）、作者、版次、出版社、年份、页数、ISBN**。
判定"对版"的三个硬信号：页数一致、目录（TOC）一致、首页/末页文本一致。

### 2. 判许可：决定能怎么用

| 状态 | 典型来源 | 交付形态 |
|---|---|---|
| 公有领域 | Gutenberg、Wikisource、Standard Ebooks、Internet Archive | 可自由使用 |
| 开放获取（CC） | 出版社官网、DOAB、OAPEN、arXiv | 按 CC 条款（ND 不许发译文） |
| 在版商业书 | 购买、图书馆、试读样章 | 个人使用，不公开分发 |
| 绝版/仅扫描 | 图书馆数字化、二手扫描 | 个人研究 |

**ND / 独家中文版权 → 译文或全文不得公开**（详见 `book-translation` skill 的 `references/copyright.md`）。

### 3. 多源检索：按类型打，不按域名打

完整清单与检索式见 [references/source-types.md](references/source-types.md) 与 [references/search-recipes.md](references/search-recipes.md)。

优先级：

1. **官方免费/开放获取**（作者站、出版社 OA、DOAB/OAPEN、arXiv）
2. **公有领域库**（Gutenberg、Standard Ebooks、Wikisource、Internet Archive）
3. **图书馆与机构**（Open Library 借阅、馆藏扫描）
4. **元数据/影子库索引**（用于确认版本存在与 md5，不盲信单一镜像）
5. **网盘分享**（中文书常见；需登录态与转存）
6. **商业渠道**（在版书的正解）

判定命中：文件名含 ISBN 或版次 → 页数与官方一致 → 抽 2 页文本比对 → md5 与索引记录一致（若有）。

### 4. 下载与校验

```bash
python3 scripts/verify_download.py book.epub book.pdf --expect-sha256 <hash>
```

查：magic 是否与扩展名相符、ZIP 是否完整、epub 是否有 `mimetype`+OPF、PDF 页数与文本层可用性、sha256/md5。
**文本层不可用**（大量 `(cid:`、U+FFFD）→ 走 OCR，见 `book-translation` 的 `references/sourcing.md`。

### 5. 归一 / 修复 / 入库

```bash
python3 scripts/epub_fix.py in.epub -o out.epub --drop-image 'watermark|tgchannel' --drop-text '扫码|频道|公众号'
python3 scripts/txt2epub.py book.txt -o book.epub --title 书名 --author 作者 --split '^第[一二三四五六七八九十百]+章'
```

修完跑结构质检（`book-translation/scripts/check_epub.py`），再按 [references/intake.md](references/intake.md) 入库：命名 `书名_作者_版本_来源_年份.epub`、边车 `.meta/<含扩展名>.json`、索引与备份。

## 质量门

| 门 | 判据 |
|---|---|
| 对版 | 页数 + TOC + 抽页文本三项一致 |
| 完整 | 无缺章、无截断、图片齐全、ZIP 无损坏 |
| 干净 | 无水印页/推广段、无 `(cid:`、无 U+FFFD |
| 可读 | epub 能打开、目录可跳、断链 0 |
| 可溯 | 来源、日期、hash 写进边车与入库日志 |

## 坑（都是踩过的）

1. **搜索参数决定命中**：很多影子库必须带类型过滤（如 `topics[]=l` 才是书），否则全是期刊论文。
2. **下载页与文件页分离**：列表页给 md5，详情页才给带 key 的直链，缺 referer 会 403。
3. **域名轮换**：同一库有多个 TLD，全挂时换索引站或换源类型，别在一个域名上死磕。
4. **网盘 ≠ 直链**：分享链要"转存到自己空间"才能拿下载直链，且必须走对网络出口。
5. **加工本通病**：文件名无扩展名、`.jfif` 假扩展、水印图 + 推广段、`mimetype` 被压缩。
6. **同名不同版**：`书名.epub` 可能是第 1 版、删节版或机翻版——先看页数与 TOC。
7. **不要只看大小**：8 MB 可能是高清扫描（无文本层），也可能是插图多的正常 epub。

## 目录

```
references/source-types.md    源类型清单：适用场景、入口形态、命中信号
references/search-recipes.md  检索式：ISBN/DOI/文件名/站内/多语言
references/download-verify.md 校验：hash、magic、ZIP、PDF 文本层、DRM 边界
references/format-repair.md   epub 修复、pdf→epub、txt→epub、元数据
references/intake.md          入库：命名、边车、索引、备份、溯源
scripts/verify_download.py    下载后校验
scripts/epub_fix.py           结构修复 + 去水印
scripts/txt2epub.py           txt/md → 分章 epub
examples/case-notes.md        实战案例（脱敏）
```
