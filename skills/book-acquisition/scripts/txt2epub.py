#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""txt/md → 分章 epub（pandoc）。

用法:
  python3 txt2epub.py book.txt -o book.epub --title 书名 --author 作者
  python3 txt2epub.py book.txt -o book.epub --split '^第[一二三四五六七八九十百]+[章回]' --toc-depth 1
不写 --split 时按 `^Chapter N` / `^第N章` / `^## ` 依次尝试。
"""
import argparse, os, re, shutil, subprocess, sys, tempfile

SPLITS = [r'^第[一二三四五六七八九十百千零〇]+[章回节卷]', r'^Chapter\s+\d+', r'^##\s+']


def build_md(text, pattern, title, author, language):
    lines = text.replace('\r\n', '\n').split('\n')
    if pattern:
        rx = re.compile(pattern)
        out, buf = [], []
        for ln in lines:
            if rx.match(ln.strip()):
                if buf and ''.join(buf).strip():
                    out.append('\n'.join(buf).strip())
                buf = ['# ' + ln.strip().lstrip('#').strip()]
            else:
                buf.append(ln)
        if buf:
            out.append('\n'.join(buf).strip())
        chapters = out
    else:
        chapters = ['\n'.join(lines).strip()]
    head = '---\ntitle: %s\nauthor: %s\nlang: %s\n---\n\n' % (title, author, language)
    return head + '\n\n'.join(chapters) + '\n', len(chapters)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input'); ap.add_argument('-o', '--output', required=True)
    ap.add_argument('--title', required=True); ap.add_argument('--author', default='')
    ap.add_argument('--language', default='zh-CN')
    ap.add_argument('--split', help='章节起始行正则（不含章节号内容匹配则整本一章）')
    ap.add_argument('--toc-depth', type=int, default=1)
    args = ap.parse_args()

    if not shutil.which('pandoc'):
        print('[ABORT] 需要 pandoc'); return 2
    text = open(args.input, encoding='utf-8', errors='ignore').read()
    pat = args.split
    if not pat:
        for cand in SPLITS:
            if len(re.findall(cand, text, re.M)) >= 3:
                pat = cand; break
    md, n = build_md(text, pat, args.title, args.author, args.language)
    if n < 2:
        print('[WARN] 只切出 %d 章，检查 --split 正则' % n)

    with tempfile.TemporaryDirectory() as td:
        mdp = os.path.join(td, 'book.md')
        open(mdp, 'w', encoding='utf-8').write(md)
        cmd = ['pandoc', mdp, '-o', args.output, '--toc',
               '--toc-depth=%d' % args.toc_depth, '--epub-chapter-level=1',
               '--metadata', 'title=%s' % args.title,
               '--metadata', 'author=%s' % args.author,
               '--metadata', 'lang=%s' % args.language]
        r = subprocess.run(cmd, capture_output=True, text=True)
        warn = [l for l in r.stderr.splitlines() if l.strip() and 'translation' not in l]
        if r.returncode != 0:
            print('[ABORT] pandoc 失败：\n%s' % r.stderr[-800:]); return 1
        print('章节 %d 个；pandoc 警告 %d 行' % (n, len(warn)))
        for w in warn[:5]:
            print('  ' + w)
    print('成品 %s (%s B)' % (args.output, format(os.path.getsize(args.output), ',')))
    return 0


if __name__ == '__main__':
    sys.exit(main())
