# 格式归一与修复

## epub 常见病与处方

| 症状 | 处方 |
|---|---|
| 阅读器打不开 / 目录空 | `mimetype` 缺失或被压缩 → 重建 ZIP，`mimetype` 用 STORED 放第一条 |
| 图片全裂 | 扩展名与实际不符（`.jfif`/`.jpg` 里是 PNG 字节）→ 按 magic 改扩展名并重写引用 |
| 章节文件无扩展名（`EPUB/xhtml/chapter1`） | 补 `.xhtml`，同步改 OPF manifest / toc.ncx / 页内链接 |
| 断链 | 相对路径错（缺目录前缀、带 `#footnote` 的自引用）→ 统一 normpath 后重写 |
| 水印页/推广段 | 删图 + 删段落 + 删 OPF 里的推广 `dc:subject` |
| 元数据乱 | 重写 `dc:title/creator/language/identifier/date` |

```bash
python3 scripts/epub_fix.py in.epub -o out.epub \
  --drop-image 'watermark|tgchannel|qrcode' \
  --drop-text '扫码|关注公众号|加入频道|Telegram' \
  --set-title 书名 --set-author 作者 --set-language zh-CN
```

修完必跑结构质检：

```bash
python3 <book-translation>/scripts/check_epub.py out.epub --min-chars 10000
```

## txt / md → epub

```bash
python3 scripts/txt2epub.py book.txt -o book.epub --title 书名 --author 作者 \
  --split '^第[一二三四五六七八九十百]+[章回]' --toc-depth 1
```

- 章节正则按书定：`^Chapter \d+`、`^第.+章`、`^## ` 都可以。
- 中文书务必 `--language zh-CN`；否则 pandoc 用英文断词规则。
- 生成后抽查 3 章：标题是否成节、正文是否被误切、脚注是否落到文末。

## PDF → epub

只有当 PDF **有可用文本层**时才值得转：

```bash
pdftotext -layout book.pdf book.txt        # -layout 保双栏/表格布局
# 清洗页眉页脚、断行、页码后，再走 txt2epub.py
```

纯扫描件不要硬转：先 OCR，再人工/规则清洗，否则得到的是"能翻页的乱码"。

## 元数据规范

```yaml
title: 书名
creator: 作者
language: zh-CN
identifier: ISBN 或 来源URL
date: 出版年
publisher: 出版社
```

epub 里写进 OPF；本地边车写进 `.meta/<文件名含扩展名>.json`（见 intake.md）。
