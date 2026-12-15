# 插图：从原书 PDF 按图注裁切

译稿没有图是硬伤——文字再准，读者看到的仍是"图 3.2 略"。本文记录在**作者只公开交互图、
不带图号**的情况下，如何 1:1 地把原书插图装回译文。

## 先判资源，别急着裁

| 作者公开了什么 | 能否直接映射到图号 |
|---|---|
| LaTeX 源 / 每图单独导出的 `fig-N.M.pdf` | 能，直接转 PNG，优先级最高 |
| 交互图仓库（按主题命名，如 `SupervisedLinear.pdf`） | 不能，但内容可用——需要人工建索引表 |
| 只有成书 PDF | 能，按图注锚点裁切（本文主线） |

判断依据要落到证据：`curl` 仓库文件列表、看命名是否含章节/图号、比对数量（图注数 vs 资源数）。
本例：图注 275 个，`PDFFigures/UDLChap20PDF.zip` 里只有 2 个文件 → 映射不可行，改裁切。

## 裁切算法（PyMuPDF）

依赖：`pip install --break-system-packages pymupdf`。脚本：[../scripts/extract_figures_from_pdf.py](../scripts/extract_figures_from_pdf.py)。

1. **绘图项**：`page.get_bboxlog()` 里跳过含 `text` 的类型（文本层不是图），跳过 `<1.2pt` 的点状噪声、
   跨度 >350pt 的细线（页眉页脚/栏线）、面积 >75% 版面的矩形（整页底色/外框）、出血区外元素。
2. **图注锚点**：文本块以 `^Figure (\d+)\.(\d+)` 开头（中文版改 `^图 (\d+)\.(\d+)`）；同图号多候选取最长块。
3. **连通聚类**：相距 <18pt 的绘图项合并成簇。
4. **选簇**：先按「图注上方 / 与图注同一带」筛候选（避免抓到图注下方下一张图），再取距离最近者；
   图注宽 <230pt 视为侧栏版式，先按左右侧预过滤。
5. **跨图屏障**：只用「本页上一条图注底边以上」的绘图项，防止上下两图被合并成一张。
6. **兜底**：本页无候选 → 上一页下半部最大簇（跨页大图）。
7. 外扩 14pt 裁切，300 dpi 渲染。

## 已知坑

- **整页矩形**会把全页合成一簇，两张图变成同一张图（现象：两张 png 的 md5 相同）。先剔面积超限的矩形再做聚类。
- **侧栏版式**（图左注右）里，图注框窄；不按左右侧预过滤就容易抓成整行。
- **文字框/表格式图**（如带边框的引文框、参数表）没有绘图项，抽不到属正常——其文字已在正文，交付时说明即可，不要硬裁一段正文当图。
- **公式/表号也可能是 `Figure`**：核对图注数与译文 `**图 N.M**` 数，差 1–2 属正常（附录、重复编号），差得多说明正则或版式判断错了。

## 验收（缺一不可）

```bash
python3 scripts/extract_figures_from_pdf.py book.pdf --out figures --dpi 300
python3 - <<'PY'
import hashlib, glob, collections
h = collections.defaultdict(list)
for f in glob.glob('figures/*.png'):
    h[hashlib.md5(open(f,'rb').read()).hexdigest()].append(f)
print('重复图:', [v for v in h.values() if len(v) > 1])
PY
```

- 重复图必须为空；抽不到的图逐条列名。
- 随机抽 3–5 张目视（`read_image`）：四联图 a–d 完整、坐标轴/图例不被切、无相邻图混入。
- 体积控制：300 dpi 彩色图先 `Image.quantize(256, MEDIANCUT, FLOYDSTEINBERG)` 转调色板 PNG，
  实测 109.5 MB → 31.4 MB，文字与坐标轴无损。

## 装回译文

1. 每个 `> **图 N.M**` 图注块**前**插一行：`![图 N.M](figures/fig-N.M.png)` + 空行。
2. 构建脚本加 `--resource-path=<书稿根目录>`（图片按相对路径解析）。
3. CSS 补：`img { max-width: 100%; height: auto; display: block; margin: 0.8em auto; }`。
4. 构建断言从"图注数"升级为"图片数"：合并稿里 `](figures/fig-` 计数、成品 `<img>` 数、
   `EPUB/media/` 文件数三者必须相等且等于预期张数。
5. 成品再验：`EPUB/media/*` 的 md5 集合 == `figures/*.png` 的 md5 集合（证明没被重采样/丢图）。

## 许可提醒

图与原文同许可。CC BY-NC-ND 的原书：**图不能随译文公开发布**（ND 禁止改编与再分发），
只能本地/私有库；入库时 `.meta` 里写清来源与许可。
