# 下载后校验：先证明文件是完整的，再谈内容

## 一次性体检

```bash
python3 scripts/verify_download.py book.epub book.pdf --expect-sha256 <hash>
```

检查项与判定：

| 检查 | 通过标准 | 失败含义 |
|---|---|---|
| magic | `PK\x03\x04`（epub/zip）、`%PDF-`、`BOOKMOBI` | 下到的是 HTML 错误页或登录页 |
| ZIP 完整性 | `testzip()` 无坏条目 | 传输截断，重下 |
| epub 结构 | 有 `mimetype`（内容 `application/epub+zip`）+ `.opf` | 加工本缺件，需修 |
| PDF 页数 | 与官方/索引记录一致 | 缺页或删节版 |
| 文本层 | 每页平均字符数 > 200，`(cid:` 占比 < 5% | 纯扫描，需 OCR |
| hash | sha256/md5 与索引记录一致 | 不是同一文件 |

## PDF 文本层判读

```bash
pdftotext -f 1 -l 20 book.pdf - | wc -c      # 前 20 页字符数
pdftotext book.pdf - | grep -c '(cid:'       # 字体缺 ToUnicode 的典型症状
pdfinfo book.pdf | grep -E 'Pages|Page size|Producer'
```

- `(cid:` 多、字符极少 → 扫描或嵌入字体无映射：走 OCR（`ocrmypdf -l chi_sim+eng --redo-ocr`）。
- 字符够但乱序/断行错乱 → 双栏排版，OCR 时加 `--deskew --clean` 或用版面分析。

## DRM 的边界

- 有 DRM 的文件：只能确认"是否 DRM"（`grep -c 'encryption.xml'`），不绕。
- 需要正规渠道的书 → 买/借；需要引用的内容 → 摘录 + 引注。

## 压缩包与多文件

```bash
unzip -l pkg.zip | head        # 先看清单，别直接解压覆盖
7z l pkg.7z | head
```

成套书（如 30 册）先做清单核对：册数、命名、每册页数/字数是否齐全，再入库。

## 失败重试的姿势

1. 4xx（403/404）→ 换入口或补 referer，不要原样重试。
2. 5xx/超时 → 指数退避 3 次，仍失败换源类型。
3. 下到 200 但内容是 HTML → 检查是否被引导到登录/验证页（看前 200 字节）。
4. 429 → 降速 + 换 UA + 分批；连续触发说明在打同一个站，换源。
