#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""epub 结构质检：ZIP 完整性、mimetype、manifest/spine、页内断链、正文规模。

用法:
  python3 check_epub.py book.epub
  python3 check_epub.py --root book-library            # 递归检查目录下所有 epub
  python3 check_epub.py book.epub --min-chars 50000 --report out/质检报告.md
退出码 1 = 有不合格。
"""
import argparse, datetime, html, os, posixpath, re, sys, zipfile


def check(path, min_chars):
    r = dict(path=path, ok=True, issues=[], stats={})
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:
        return dict(path=path, ok=False, issues=['无法打开 ZIP：%s' % e], stats={})
    bad = z.testzip()
    if bad:
        r['ok'] = False
        r['issues'].append('ZIP 损坏条目：%s' % bad)
    names = set(z.namelist())
    if 'mimetype' not in names:
        r['ok'] = False
        r['issues'].append('缺少 mimetype')
    else:
        if z.read('mimetype').strip() != b'application/epub+zip':
            r['ok'] = False
            r['issues'].append('mimetype 内容不符')
        if z.getinfo('mimetype').compress_type != zipfile.ZIP_STORED:
            r['issues'].append('mimetype 被压缩（部分阅读器警告）')
    opfs = [n for n in names if n.endswith('.opf')]
    if not opfs:
        r['ok'] = False
        r['issues'].append('找不到 OPF')
        return r
    opf = opfs[0]
    base = posixpath.dirname(opf)
    t = z.read(opf).decode('utf-8', 'ignore')
    ids = dict(re.findall(r'<item\b[^>]*id="([^"]+)"[^>]*href="([^"]+)"', t))
    ids.update({k: v for v, k in re.findall(r'<item\b[^>]*href="([^"]+)"[^>]*id="([^"]+)"', t)})
    missing = [h for h in ids.values() if posixpath.normpath(posixpath.join(base, h)) not in names]
    if missing:
        r['ok'] = False
        r['issues'].append('manifest 缺文件 %d 个（例：%s）' % (len(missing), missing[0]))
    spine = re.findall(r'<itemref\b[^>]*idref="([^"]+)"', t)
    dangling = [s for s in spine if s not in ids]
    if dangling:
        r['ok'] = False
        r['issues'].append('spine 引用无效 %d 个（例：%s）' % (len(dangling), dangling[0]))
    r['stats']['spine'] = len(spine)
    r['stats']['manifest'] = len(ids)

    broken, chars = [], 0
    for n in names:
        if not n.lower().endswith(('.xhtml', '.html', '.htm')) or n.endswith('.ncx'):
            continue
        body = z.read(n).decode('utf-8', 'ignore')
        chars += len(html.unescape(re.sub(r'<[^>]+>', ' ', body)))
        for ref in re.findall(r'(?:src|href)="([^"]+)"', body):
            if ref.startswith(('http://', 'https://', '#', 'data:', 'mailto:')):
                continue
            tgt = posixpath.normpath(posixpath.join(posixpath.dirname(n), ref.split('#')[0]))
            if ref.split('#')[0] and tgt not in names:
                broken.append('%s → %s' % (n, ref))
    if broken:
        r['ok'] = False
        r['issues'].append('页内断链 %d 处（例：%s）' % (len(broken), broken[0]))
    imgs = sum(1 for n in names if n.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg')))
    r['stats'].update(chars=chars, images=imgs, bytes=os.path.getsize(path),
                      xhtml=sum(1 for n in names if n.lower().endswith(('.xhtml', '.html'))))
    if chars < min_chars:
        r['ok'] = False
        r['issues'].append('正文字符数偏低：%d < %d' % (chars, min_chars))
    m = re.search(r'<dc:title[^>]*>(.*?)</dc:title>', t, re.S)
    r['stats']['title'] = html.unescape(m.group(1)).strip() if m else ''
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target', nargs='?', help='epub 文件或目录')
    ap.add_argument('--root', help='目录（递归）')
    ap.add_argument('--min-chars', type=int, default=10000)
    ap.add_argument('--report', help='写 Markdown 报告')
    args = ap.parse_args()

    root = os.path.abspath(args.root or args.target or '.')
    if os.path.isfile(root):
        targets, rootdir = [root], os.path.dirname(root)
    else:
        targets, rootdir = [], root
        for dp, dn, fn in os.walk(root):
            dn[:] = [d for d in dn if not d.startswith('.') and d not in ('.meta', '00-索引', '99-工具')]
            targets += [os.path.join(dp, f) for f in sorted(fn) if f.lower().endswith('.epub')]
    if not targets:
        print('没有 epub 可检')
        sys.exit(2)

    results = [check(p, args.min_chars) for p in targets]
    for r in results:
        s = r['stats']
        print('%s %s | spine %s | manifest %s | xhtml %s | 正文 %s | 图 %s | %s' % (
            'PASS' if r['ok'] else 'FAIL', os.path.basename(r['path']),
            s.get('spine', '-'), s.get('manifest', '-'), s.get('xhtml', '-'),
            format(s.get('chars', 0), ','), s.get('images', '-'),
            '；'.join(r['issues']) or '—'))

    if args.report:
        L = ['# epub 质检报告\n',
             '> %s | 受检 %d 本 | 通过 %d 本\n' % (
                 datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), len(results),
                 sum(1 for r in results if r['ok'])),
             '| 文件 | 结果 | spine | manifest | xhtml | 正文(字符) | 插图 | 问题 |',
             '|---|---|---|---|---|---|---|---|']
        for r in results:
            s = r['stats']
            L.append('| %s | %s | %s | %s | %s | %s | %s | %s |' % (
                os.path.relpath(r['path'], rootdir).replace(os.sep, '/'),
                '✅' if r['ok'] else '❌', s.get('spine', '-'), s.get('manifest', '-'),
                s.get('xhtml', '-'), format(s.get('chars', 0), ','), s.get('images', '-'),
                '；'.join(r['issues']) or '—'))
        os.makedirs(os.path.dirname(os.path.abspath(args.report)) or '.', exist_ok=True)
        open(args.report, 'w', encoding='utf-8').write('\n'.join(L) + '\n')
        print('报告：%s' % args.report)

    sys.exit(0 if all(r['ok'] for r in results) else 1)


if __name__ == '__main__':
    main()
