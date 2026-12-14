# EPUB 构建（pandoc）

## 一、最小命令

```bash
pandoc 00-说明.md zh-ch1.md ... zh-ch21.md \
  -o out/book.epub --toc --toc-depth=2 \
  --epub-chapter-level=2 \
  -M title="书名" -M author="作者" -M lang=zh-CN
```

- `--epub-chapter-level=2` 让每个 `##` 成为独立 xhtml；`--split-level` 是老版本参数，2.17 已无。
- 显式列文件（白名单），不要 `*.md` 通配，避免把中间产物打进去。

## 二、CSS

- `--css` 是**替换**默认样式，不叠加：要保留默认样式，先无 `--css` 构建一次，从产物抽 `styles/stylesheet1.css`，追加字体规则后再传入。
- 中文字体：`body { font-family: "Noto Sans Symbols 2", "DejaVu Sans", sans-serif; }`

## 三、构建期变换（不动源文件）

| 变换 | 原因 | 做法 |
|---|---|---|
| 去 `\notag` | texmath 不支持 | 字符串替换，统计处数并断言 |
| 脚注加章前缀 | 跨章 `[^1]` 撞号 | `re.sub(r'\[\^(\w+)\]', f'[^{i}-\\1]')` |
| 图注块化 | 可独立阅读 | `> **图 X.Y** ...` |
| YAML 头 | 元数据 | 一次性拼在合并文本前 |

## 四、断言基线（防"看起来对"）

构建后立刻统计并与预期比对，不符 `exit 2`：

- `<math` 数 与 `<annotation` 数 1:1
- 图注数、表注数
- 脚注改写数
- 裸 TeX 命中数 = 0（扫 `$$`、`\command`）
- pandoc stderr 行数 = 0

## 五、成品质检

```bash
python3 scripts/check_epub.py --root out/book.epub
```

查：ZIP 完整、`mimetype` 首位且 STORED、manifest 全命中、spine 有效、页内 href 断链 0、正文规模。

## 六、已知现象（别当 bug）

- `data-number` 比印刷编号大 1：`title_page` 被计为第 1 个文档；CSS 不引用它，读者所见正确。
- 体积每次差几十字节：CSS 空白、日志行导致；固定时间戳可让构建字节级可复现。
- 目录项数 = 章数 + 前言/索引，按实际核对，不要硬编码。
