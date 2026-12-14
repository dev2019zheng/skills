#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并多章 Markdown → epub（pandoc），带构建期变换与断言基线。

用法:
  python3 build_epub.py --dir . --out dist/书.epub --title 书名 --author 作者 \
      --index 00-说明.md --chapter-glob 'zh-ch*.md' --toc-depth 2 --chapter-level 2

构建期变换（不改源文件）:
  --strip-notag        去掉 \\notag（texmath 不支持）
  --footnote-prefix    脚注标签加章号前缀，防跨章撞号
断言（--strict 时任一不过即 exit 2）:
  - pandoc stderr 行数 = 0
  - <math> 与 <annotation> 数量 1:1
  - 成品中裸 $$ 命中 0
  - --min-math 下限（可选）
"""
import argparse, glob, os, re, shutil, subprocess, sys, tempfile, zipfile

FONT_CSS = 'body { font-family: "Noto Sans Symbol 2", "DejaVu Sans", "Noto Sans CJK SC", sans-serif; }\n'


def natural(p):
    return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', p)]


def die(msg):
    print('[ABORT] ' + msg)
    sys.exit(2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default='.')
    ap.add_argument('--out', required=True)
    ap.add_argument('--title', required=True)
    ap.add_argument('--author', default='')
    ap.add_argument('--lang', default='zh-CN')
    ap.add_argument('--date', default='1970-01-01')
    ap.add_argument('--index', default='')
    ap.add_argument('--chapter-glob', default='zh-ch*.md')
    ap.add_argument('--toc-depth', type=int, default=2)
    ap.add_argument('--chapter-level', type=int, default=1)
    ap.add_argument('--css', default='')
    ap.add_argument('--strip-notag', action='store_true')
    ap.add_argument('--footnote-prefix', action='store_true')
    ap.add_argument('--min-math', type=int, default=0)
    ap.add_argument('--strict', action='store_true')
    ap.add_argument('--ignore-warn', default='translations,has no translation defined')
    args = ap.parse_args()

    root = os.path.abspath(args.dir)
    chs = sorted(glob.glob(os.path.join(root, args.chapter_glob)), key=natural)
    if not chs:
        die('未匹配到章节文件：%s' % args.chapter_glob)
    if args.index:
        chs = [os.path.join(root, args.index)] + chs
    print('章节文件 %d 个' % len(chs))

    yaml = '---\ntitle: %s\nauthor: %s\nlang: %s\ndate: %s\n---\n\n' % (
        args.title, args.author, args.lang, args.date)

    parts, notag, foots = [], 0, 0
    for i, p in enumerate(chs, 1):
        t = open(p, encoding='utf-8').read()
        if args.strip_notag:
            n = t.count('\\notag')
            notag += n
            t = t.replace('\\notag', '')
        if args.footnote_prefix:
            t, n = re.subn(r'\[\^([0-9A-Za-z]+)\]', lambda m, i=i: '[^%d-%s]' % (i, m.group(1)), t)
            foots += n
        parts.append(t)
    merged = yaml + '\n\n'.join(parts)
    if args.strip_notag:
        print('去 \\notag：%d 处' % notag)
    if args.footnote_prefix:
        print('脚注加前缀：%d 处' % foots)

    out = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(td, 'book.md')
        open(src, 'w', encoding='utf-8').write(merged)

        css = args.css
        if not css:
            # 先构建一次拿到默认样式表，追加字体规则后再构建，避免 --css 覆盖默认样式
            tmpout = os.path.join(td, 'probe.epub')
            subprocess.run(['pandoc', src, '-o', tmpout, '--toc',
                            '--toc-depth=%d' % args.toc_depth,
                            '--epub-chapter-level=%d' % args.chapter_level],
                           check=True, capture_output=True)
            with zipfile.ZipFile(tmpout) as z:
                default_css = [n for n in z.namelist() if n.endswith('stylesheet1.css')]
                base = z.read(default_css[0]).decode('utf-8') if default_css else ''
            css = os.path.join(td, 'epub.css')
            open(css, 'w', encoding='utf-8').write(base + '\n' + FONT_CSS)

        cmd = ['pandoc', src, '-o', out, '--toc',
               '--toc-depth=%d' % args.toc_depth,
               '--epub-chapter-level=%d' % args.chapter_level,
               '-M', 'title=%s' % args.title,
               '-M', 'author=%s' % args.author,
               '-M', 'lang=%s' % args.lang,
               '-M', 'date=%s' % args.date,
               '--css', css]
        env = dict(os.environ, SOURCE_DATE_EPOCH='0', LANG='C.UTF-8', LC_ALL='C.UTF-8')
        r = subprocess.run(cmd, capture_output=True, text=True, env=env)
        if r.returncode != 0:
            die('pandoc 失败：%s' % r.stderr[-800:])
        raw_lines = [l for l in r.stderr.splitlines() if l.strip()]
        pats = [x.strip() for x in (args.ignore_warn or '').split(',') if x.strip()]
        stderr_lines = [l for l in raw_lines if not any(x in l for x in pats)]
        print('pandoc stderr：%d 行（已忽略 %d 行本地化提示）' % (len(stderr_lines), len(raw_lines) - len(stderr_lines)))
        if stderr_lines and args.strict:
            die('pandoc 有警告：%s' % stderr_lines[0])

    # ---- 断言 ----
    with zipfile.ZipFile(out) as z:
        names = z.namelist()
        texts = [z.read(n).decode('utf-8', 'ignore') for n in names
                 if n.endswith(('.xhtml', '.html', '.htm'))]
    body = '\n'.join(texts)
    n_math = body.count('<math')
    n_anno = body.count('<annotation')
    stray = len(re.findall(r'\$\$', body))
    names_ok = 'mimetype' in names
    print('断言：<math> %d / <annotation> %d / 裸 $$ %d / mimetype %s'
          % (n_math, n_anno, stray, '有' if names_ok else '缺'))
    problems = []
    if n_math != n_anno:
        problems.append('<math> 与 <annotation> 不等（%d vs %d）' % (n_math, n_anno))
    if stray:
        problems.append('成品含裸 $$ %d 处' % stray)
    if not names_ok:
        problems.append('缺 mimetype')
    if args.min_math and n_math < args.min_math:
        problems.append('<math> %d < 下限 %d' % (n_math, args.min_math))
    if problems:
        print('❌ ' + '；'.join(problems))
        if args.strict:
            die('断言未通过')
    else:
        print('✅ 断言通过')
    print('成品 %s %.0f B' % (out, os.path.getsize(out)))


if __name__ == '__main__':
    main()
