#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从排版 PDF 按图注裁切插图 → <out>/fig-N.M.png + figures.json

场景：译稿要嵌原书插图，而作者只公开了交互图/无编号资源时，按图注定位裁切是唯一
能保证「图号 1:1 对应」的路线。以图注块的矩形为锚点，取版面内最接近的矢量绘图簇。

用法：
  python3 extract_figures_from_pdf.py book.pdf --out figures --dpi 300
  python3 extract_figures_from_pdf.py book.pdf --pattern '^图\\s*(\\d+)\\.(\\d+)(?!\\d)'   # 中文图注
  python3 extract_figures_from_pdf.py book.pdf --fig 2.1 --debug                # 单图排错

依赖：pip install --break-system-packages pymupdf
"""
import argparse, json, os, re, sys
import pymupdf

GAP_NEAR, GAP_GROW = 95, 18   # 同页近距 / 跨页兜底
PAD = 14                      # 裁切外扩（pt），防止细线被切掉


def graphics(pg, box):
    """页面矢量绘图项 → 矩形列表（剔除文本层、噪声点、版面线、整页底色）。"""
    out = []
    for _t, r in pg.get_bboxlog():
        if 'text' in _t:
            continue
        x0, y0, x1, y1 = r
        w, h = x1 - x0, y1 - y0
        if w < 1.2 and h < 1.2:
            continue
        if (w > 350 and h < 3) or (h > 300 and w < 3):        # 页眉页脚/栏线
            continue
        if w * h > 0.75 * box.width * box.height:              # 整页底色或外框
            continue
        if y1 < box.y0 or y0 > box.y1 or x1 < box.x0 or x0 > box.x1:
            continue
        out.append(pymupdf.Rect(x0, y0, x1, y1) & box)
    return out


def _dist(a, b):
    return max(0, a.x0 - b.x1, b.x0 - a.x1), max(0, a.y0 - b.y1, b.y0 - a.y1)


def components(rs, gap=GAP_GROW):
    """相距 < gap 的矩形合并成簇（pdfplumber 同款贪心）。"""
    rs = [pymupdf.Rect(r) for r in rs]
    merged = True
    while merged:
        merged = False
        out = []
        for r in rs:
            for i, c in enumerate(out):
                dx, dy = _dist(r, c)
                if dx < gap and dy < gap:
                    out[i] = c | r
                    merged = True
                    break
            else:
                out.append(r)
        rs = out
    return rs


def cluster_near(cap, rs, barrier_top, debug=False):
    """图注 → 插图簇：优先「图注上方 / 与图注同带」的组件，取距离最近者。"""
    rs = [r for r in rs if r.y1 > barrier_top and r.x1 >= cap.x0 - 80 and r.x0 <= cap.x1 + 80]
    if cap.width < 230:                    # 侧栏式：图注窄，图在左/右
        right = [r for r in rs if r.x0 >= cap.x1 - 8]
        left = [r for r in rs if r.x1 <= cap.x0 + 8]
        band = lambda rr: [r for r in rr if r.y1 > cap.y0 and r.y0 < cap.y1]
        if band(right):
            rs = right
        elif band(left):
            rs = left
    comps = [c for c in components(rs) if c.width > 15 and c.height > 10]
    if not comps:
        return None
    side_only = [c for c in comps if c.y1 > cap.y0 + 2 and c.y0 < cap.y1 - 2
                 and (c.x0 >= cap.x1 - 8 or c.x1 <= cap.x0 + 8)]
    if side_only:
        comps = side_only
    up = [c for c in comps if c.y1 <= cap.y0 + 6]
    side = [c for c in comps if not (c.y1 <= cap.y0 + 6) and c.y0 < cap.y1 and c.x0 < cap.x0 - 10]
    if up or side:
        comps = up + side
    best, bd = None, None
    for c in comps:
        dx, dy = _dist(c, cap)
        d = dx * dx + dy * dy
        if bd is None or d < bd:
            best, bd = c, d
    return best


def find_captions(doc, pattern):
    """全篇图注：返回 [(key, page_index, rect)]，同图号多候选取最长块。"""
    rx = re.compile(pattern)
    found = {}
    for i, pg in enumerate(doc):
        for b in pg.get_text('dict')['blocks']:
            if b.get('type') != 0:
                continue
            t = ''.join(s['text'] for l in b.get('lines', []) for s in l['spans']).strip()
            m = rx.match(t)
            if not m:
                continue
            key = '.'.join(g for g in m.groups() if g)
            if key not in found or len(t) > found[key][2]:
                found[key] = (i, t, len(t), pymupdf.Rect(b['bbox']))
    return [(k, v[0], v[3]) for k, v in sorted(found.items(), key=lambda kv: (
        [int(x) for x in kv[0].split('.') if x.isdigit()] or [0]))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('--out', default='figures')
    ap.add_argument('--dpi', type=int, default=300)
    ap.add_argument('--pattern', default=r'^Figure\s+(\d+)\.(\d+)(?!\d)')
    ap.add_argument('--fig', help='只抽某一张，用于排错')
    ap.add_argument('--debug', action='store_true')
    a = ap.parse_args()

    doc = pymupdf.open(a.pdf)
    box = doc[0].rect
    os.makedirs(a.out, exist_ok=True)
    caps = find_captions(doc, a.pattern)
    if a.fig:
        caps = [c for c in caps if c[0] == a.fig]
    by_page = {}
    for k, p, r in caps:
        by_page.setdefault(p, []).append((k, r))

    report, ok, miss = [], 0, []
    for key, page, cap in caps:
        pg = doc[page]
        rs = graphics(pg, box)
        same = sorted(by_page[page], key=lambda kr: kr[1].y0)
        barrier = 70.0
        for k2, r2 in same:
            if r2.y1 <= cap.y0 + 2:
                barrier = max(barrier, r2.y1)
        clip = cluster_near(cap, rs, barrier, a.debug)
        method = 'near'
        if clip is None and page > 0:            # 兜底：上一页下半部最大簇
            prev = doc[page - 1]
            cs = [c for c in components(graphics(prev, box)) if c.height > 40]
            clip, method = (max(cs, key=lambda c: c.width * c.height) if cs else None), 'prev'
        if clip is None:
            miss.append(key)
            report.append(dict(fig=key, page=page + 1, method=None, clip=None, bytes=0))
            continue
        clip = pymupdf.Rect(max(box.x0, clip.x0 - PAD), max(box.y0, clip.y0 - PAD),
                            min(box.x1, clip.x1 + PAD), min(box.y1, clip.y1 + PAD))
        path = os.path.join(a.out, f'fig-{key}.png')
        pg.get_pixmap(dpi=a.dpi, clip=clip).save(path)
        ok += 1
        report.append(dict(fig=key, page=page + 1, method=method,
                           clip=[round(v, 1) for v in clip], bytes=os.path.getsize(path)))
    json.dump(report, open(os.path.join(a.out, 'figures.json'), 'w'), ensure_ascii=False, indent=1)
    print(f'成功 {ok}，缺 {len(miss)}')
    for k in miss:
        print('  缺 Figure', k)
    return 0 if not miss else 1


if __name__ == '__main__':
    sys.exit(main())
