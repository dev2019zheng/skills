#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""epub 结构修复 + 去水印：无扩展名章节、假图片扩展名、断链、推广段、元数据。

用法:
  python3 epub_fix.py in.epub -o out.epub
  python3 epub_fix.py in.epub -o out.epub --drop-image 'watermark|tgchannel|qrcode' \
      --drop-text '扫码|关注公众号|加入频道' --drop-subject 'TG@|推广' \
      --set-title 书名 --set-author 作者 --set-language zh-CN
退出码 1 = 修完仍有结构错误。
"""
import argparse, io, json, os, posixpath, re, sys, zipfile

IMG_EXT = {b'\xff\xd8\xff': '.jpg', b'\x89PNG': '.png', b'GIF8': '.gif', b'RIFF': '.webp'}
TEXT_DIRS = ('xhtml', 'text', 'html', 'OEBPS', 'EPUB')


def magic_ext(data):
    for sig, ext in IMG_EXT.items():
        if data.startswith(sig):
            return ext
    return None


def norm(base, href):
    return posixpath.normpath(posixpath.join(base, href))


def fix(args):
    zin = zipfile.ZipFile(args.input)
    files = {n: zin.read(n) for n in zin.namelist()}
    order = zin.namelist()
    ctype = {n: zin.getinfo(n).compress_type for n in zin.namelist()}
    rep = dict(renamed=[], dropped_images=[], dropped_text=0, dropped_subjects=0, relinked=0)

    opfs = [n for n in order if n.endswith('.opf')]
    if not opfs:
        print('[ABORT] 找不到 OPF'); return 1
    opf = opfs[0]; base = posixpath.dirname(opf)
    opt = files[opf].decode('utf-8', 'ignore')

    # 1) 章节文件补扩展名
    rename = {}
    for n in order:
        if n.endswith('/'):          # 目录条目，绝不改名
            continue
        if n == 'mimetype' or n.endswith(('.opf', '.ncx', '.css', '.jpg', '.jpeg', '.png', '.gif', '.svg', '.webp', '.ttf', '.otf', '.js')):
            continue
        if os.path.splitext(n)[1]:
            continue
        if any(d in n.split('/')[:-1] for d in TEXT_DIRS):
            rename[n] = n + '.xhtml'
    # 2) 图片按 magic 改扩展名
    for n in order:
        low = n.lower()
        if low.endswith(('.jpg', '.jpeg', '.jfif', '.png', '.gif', '.webp')) and n in files:
            tgt = magic_ext(files[n])
            if tgt and tgt != os.path.splitext(low)[1]:
                rename[n] = os.path.splitext(n)[0] + tgt
    for old, new in rename.items():
        if new in files:
            continue
        files[new] = files.pop(old)
        order[order.index(old)] = new
        rep['renamed'].append([old, new])

    # 一次性替换（最长优先，单趟，避免 a→a.xhtml 再被 basename 规则二次命中）
    table = {}
    for old, new in rename.items():
        table[old] = new
    base_map = {}
    for old, new in rename.items():
        base_map.setdefault(posixpath.basename(old), set()).add(posixpath.basename(new))
    for ob, news in base_map.items():
        if ob and len(news) == 1:
            nb = next(iter(news))
            if ob != nb and ob not in table:
                table[ob] = nb
    remap_re = re.compile('|'.join(re.escape(k) for k in sorted(table, key=len, reverse=True))) if table else None

    def remap(text):
        if not remap_re:
            return text
        def sub(m):
            rep['relinked'] += 1
            return table[m.group(0)]
        return remap_re.sub(sub, text)

    # 3) 删图 + 删推广段
    img_re = re.compile(args.drop_image) if args.drop_image else None
    txt_re = re.compile(args.drop_text) if args.drop_text else None
    dropped = set()
    if img_re:
        for n in list(files):
            if n.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp', '.svg')) and img_re.search(n):
                dropped.add(posixpath.basename(n))
                del files[n]; order.remove(n); rep['dropped_images'].append(n)
    for n in [x for x in order if x.lower().endswith(('.xhtml', '.html', '.htm', '.ncx'))]:
        s = files[n].decode('utf-8', 'ignore')
        s = remap(s)
        for b in dropped:
            s = re.sub(r'<img\b[^>]*%s[^>]*>' % re.escape(b), '', s)
        if txt_re and n.lower().endswith(('.xhtml', '.html', '.htm')):
            def strip_tags(x):
                return re.sub(r'\s+', '', re.sub(r'<[^>]+>', '', x))
            def kill_blocks(src, tag):
                out, pos = [], 0
                pat = re.compile(r'<%s\b[^>]*>.*?</%s>' % (tag, tag), re.S)
                for m in pat.finditer(src):
                    if txt_re.search(strip_tags(m.group(0))):
                        out.append(src[pos:m.start()]); pos = m.end()
                        rep['dropped_text'] += 1
                out.append(src[pos:])
                return ''.join(out)
            s = kill_blocks(s, 'p')
            s = kill_blocks(s, 'div')
        files[n] = s.encode('utf-8')

    # 4) OPF：删推广 subject、改元数据、同步 href
    opt = remap(opt)
    for b in dropped:                     # 被删的图片，同步删掉 OPF 里的 item
        opt = re.sub(r'<item\b[^>]*href="[^"]*%s[^"]*"[^>]*/>\s*' % re.escape(b), '', opt)
    if args.drop_subject:
        sub = re.compile(args.drop_subject)
        def kill_sub(m):
            if sub.search(m.group(1)):
                rep['dropped_subjects'] += 1
                return ''
            return m.group(0)
        opt = re.sub(r'<dc:subject[^>]*>(.*?)</dc:subject>\s*', kill_sub, opt, flags=re.S)
    for tag, val in (('dc:title', args.set_title), ('dc:creator', args.set_author), ('dc:language', args.set_language)):
        if not val:
            continue
        pat = re.compile(r'<%s[^>]*>.*?</%s>' % (tag, tag), re.S)
        new = '<%s>%s</%s>' % (tag, val, tag)
        opt = pat.sub(new, opt) if pat.search(opt) else opt.replace('</metadata>', '  %s\n</metadata>' % new)
    files[opf] = opt.encode('utf-8')

    # 5) 重打包：mimetype 首条且不压缩
    out = args.output
    os.makedirs(os.path.dirname(os.path.abspath(out)) or '.', exist_ok=True)
    with zipfile.ZipFile(out, 'w') as z:
        z.writestr(zipfile.ZipInfo('mimetype'), b'application/epub+zip', zipfile.ZIP_STORED)
        for n in order:
            if n == 'mimetype':
                continue
            z.writestr(n, files[n], ctype.get(n, zipfile.ZIP_DEFLATED))

    # 6) 自检
    z2 = zipfile.ZipFile(out)
    names = set(z2.namelist())
    t = z2.read(opf).decode('utf-8', 'ignore')
    hrefs = re.findall(r'<item\b[^>]*href="([^"]+)"', t)
    missing = [h for h in hrefs if norm(base, h) not in names]
    spine = re.findall(r'<itemref\b[^>]*idref="([^"]+)"', t)
    ids = set(re.findall(r'<item\b[^>]*id="([^"]+)"', t))
    dangling = [s for s in spine if s not in ids]
    broken = 0
    for n in names:
        if not n.lower().endswith(('.xhtml', '.html', '.htm')):
            continue
        body = z2.read(n).decode('utf-8', 'ignore')
        for ref in re.findall(r'(?:src|href)="([^"]+)"', body):
            if ref.startswith(('http', '#', 'data:', 'mailto:')):
                continue
            if ref.split('#')[0] and norm(posixpath.dirname(n), ref.split('#')[0]) not in names:
                broken += 1
    rep.update(out=out, bytes=os.path.getsize(out), entries=len(names),
               missing_manifest=missing[:3], dangling_spine=dangling[:3], broken_links=broken)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    bad = missing or dangling or broken or z2.testzip()
    print('❌ 仍有结构问题' if bad else '✅ 结构自检通过')
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input'); ap.add_argument('-o', '--output', required=True)
    ap.add_argument('--drop-image', help='图片路径/文件名正则')
    ap.add_argument('--drop-text', help='段落文本正则（含匹配的 <p> 整段删除）')
    ap.add_argument('--drop-subject', help='OPF dc:subject 正则')
    ap.add_argument('--set-title'); ap.add_argument('--set-author'); ap.add_argument('--set-language')
    sys.exit(fix(ap.parse_args()))


if __name__ == '__main__':
    main()
