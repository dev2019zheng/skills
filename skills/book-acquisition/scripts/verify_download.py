#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""下载后校验：hash、magic、ZIP 完整性、epub 结构、PDF 页数与文本层。

用法:
  python3 verify_download.py book.epub
  python3 verify_download.py book.pdf --expect-sha256 <hash>
  python3 verify_download.py *.epub *.pdf --json
退出码 1 = 有文件不合格。
"""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, zipfile

MAGIC = [
    (b'PK\x03\x04', 'zip/epub'), (b'%PDF-', 'pdf'), (b'BOOKMOBI', 'mobi'),
    (b'\x89PNG', 'png'), (b'\xff\xd8\xff', 'jpeg'), (b'GIF8', 'gif'),
    (b'<!DOCTYPE html', 'html'), (b'<html', 'html'), (b'Rar!', 'rar'),
    (b'7z\xbc\xaf', '7z'),
]
CJK = re.compile(r'[\u4e00-\u9fff]')


def sniff(path, n=512):
    with open(path, 'rb') as f:
        head = f.read(n)
    for sig, kind in MAGIC:
        if head.startswith(sig):
            return kind
    low = head[:64].lower()
    if b'<html' in low or b'<!doctype' in low:
        return 'html'
    return 'unknown'


def digest(path, algo):
    h = hashlib.new(algo)
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def check_epub(path, r):
    try:
        z = zipfile.ZipFile(path)
    except Exception as e:
        r['issues'].append('ZIP 打不开：%s' % e); return
    bad = z.testzip()
    if bad:
        r['issues'].append('ZIP 坏条目：%s' % bad)
    names = z.namelist()
    if 'mimetype' not in names:
        r['issues'].append('缺 mimetype')
    elif z.read('mimetype').strip() != b'application/epub+zip':
        r['issues'].append('mimetype 内容不符')
    elif z.getinfo('mimetype').compress_type != zipfile.ZIP_STORED:
        r['warns'].append('mimetype 被压缩（部分阅读器警告）')
    opfs = [n for n in names if n.endswith('.opf')]
    if not opfs:
        r['issues'].append('缺 OPF'); return
    t = z.read(opfs[0]).decode('utf-8', 'ignore')
    r['stats']['title'] = (re.search(r'<dc:title[^>]*>(.*?)</dc:title>', t, re.S) or [None, ''])[1].strip()
    # 正文文件按 OPF 的 media-type 认定，避免"章节文件没有扩展名"时漏算
    import posixpath
    base = posixpath.dirname(opfs[0])
    items = re.findall(r'<item\b[^>]*>', t)
    text_hrefs, noext = [], []
    for it in items:
        mt = re.search(r'media-type="([^"]+)"', it)
        hr = re.search(r'href="([^"]+)"', it)
        if not hr:
            continue
        href = hr.group(1)
        if mt and 'xhtml' in mt.group(1):
            text_hrefs.append(posixpath.normpath(posixpath.join(base, href)))
            if not os.path.splitext(href)[1]:
                noext.append(href)
    if not text_hrefs:
        text_hrefs = [n for n in names if n.lower().endswith(('.xhtml', '.html', '.htm'))]
    chars = 0
    for n in text_hrefs:
        if n in names:
            body = z.read(n).decode('utf-8', 'ignore')
            chars += len(re.sub(r'<[^>]+>', ' ', body))
    if noext:
        r['warns'].append('章节文件无扩展名 %d 个（例：%s）→ 用 epub_fix.py 修' % (len(noext), noext[0]))
    r['stats'].update(chars=chars, entries=len(names),
                      images=sum(1 for n in names if n.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp'))),
                      spine=len(re.findall(r'<itemref\b', t)))
    if chars < 5000:
        r['issues'].append('正文过少：%d 字符' % chars)


def check_pdf(path, r):
    txt = ''
    if shutil.which('pdftotext'):
        try:
            txt = subprocess.run(['pdftotext', path, '-'], capture_output=True, text=True, timeout=300).stdout
        except Exception as e:
            r['warns'].append('pdftotext 失败：%s' % e)
    if shutil.which('pdfinfo'):
        try:
            info = subprocess.run(['pdfinfo', path], capture_output=True, text=True, timeout=60).stdout
            m = re.search(r'^Pages:\s+(\d+)', info, re.M)
            if m:
                r['stats']['pages'] = int(m.group(1))
        except Exception:
            pass
    if txt:
        pages = r['stats'].get('pages') or 1
        cid = txt.count('(cid:')
        r['stats'].update(chars=len(txt), cid=cid,
                          chars_per_page=round(len(txt) / pages, 1),
                          cjk=len(CJK.findall(txt)))
        if r['stats']['chars_per_page'] < 200:
            r['issues'].append('文本层几乎为空（%.0f 字符/页），疑似扫描件，需 OCR' % r['stats']['chars_per_page'])
        if cid > max(50, len(txt) // 200):
            r['issues'].append('(cid:) 占位 %d 处，字体缺 ToUnicode，需 OCR' % cid)


def check(path, expect_sha):
    r = dict(path=path, ok=True, issues=[], warns=[], stats={})
    if not os.path.isfile(path):
        return dict(path=path, ok=False, issues=['文件不存在'], warns=[], stats={})
    size = os.path.getsize(path)
    kind = sniff(path)
    ext = os.path.splitext(path)[1].lower()
    r['stats'].update(bytes=size, magic=kind, ext=ext,
                      sha256=digest(path, 'sha256'), md5=digest(path, 'md5'))
    if size == 0:
        r['issues'].append('空文件')
    if kind == 'html':
        r['issues'].append('内容是 HTML（多半是登录/验证/错误页）')
    if ext == '.epub' and kind not in ('zip/epub', 'unknown'):
        r['issues'].append('扩展名 .epub 但 magic 是 %s' % kind)
    if ext == '.pdf' and kind != 'pdf':
        r['issues'].append('扩展名 .pdf 但 magic 是 %s' % kind)
    if kind == 'zip/epub' and ext in ('.epub', '.zip'):
        check_epub(path, r)
    if kind == 'pdf':
        check_pdf(path, r)
    if expect_sha and expect_sha.lower() not in (r['stats']['sha256'], r['stats']['md5']):
        r['issues'].append('hash 不符：期望 %s…，实得 sha256 %s…' % (expect_sha[:12], r['stats']['sha256'][:12]))
    r['ok'] = not r['issues']
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--expect-sha256', help='期望的 sha256 或 md5')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()
    results = [check(p, args.expect_sha256) for p in args.files]
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    else:
        for r in results:
            s = r['stats']
            print('%s %s | %s | %s B | %s | 正文 %s | %s' % (
                'PASS' if r['ok'] else 'FAIL', os.path.basename(r['path']), s.get('magic'),
                format(s.get('bytes', 0), ','), s.get('sha256', '')[:12],
                format(s.get('chars', 0), ','), '；'.join(r['issues']) or '—'))
            for w in r['warns']:
                print('   warn: %s' % w)
    sys.exit(0 if all(r['ok'] for r in results) else 1)


if __name__ == '__main__':
    main()
