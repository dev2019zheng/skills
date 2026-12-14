#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""章级质检：汉字量、标题层级、$ 配对、编码损坏、裸 TeX、废止写法。

用法:
  python3 check_zh.py zh-ch1.md zh-ch2.md
  python3 check_zh.py 'zh-ch*.md' --min-cjk 8000 --banned banned.txt
  python3 check_zh.py zh-ch3.md --source full.txt --pages "15,31" --ratio-min 1.0 --ratio-max 1.6

退出码 1 = 有 FAIL。WARN 不影响退出码。
"""
import argparse, glob, os, re, sys

CJK = re.compile(r'[\u4e00-\u9fff]')
BARE_TEX = re.compile(r'\\(?:tag|frac|mathbf|mathrm|begin|end|left|right|cdot|sum|int|theta|phi)\b')
STRAY_DISPLAY = re.compile(r'\$\$')


def cjk_count(s):
    return len(CJK.findall(s))


def check_one(path, args):
    fails, warns, stats = [], [], {}
    try:
        raw = open(path, encoding='utf-8').read()
    except UnicodeDecodeError as e:
        return ['UTF-8 解码失败：%s' % e], [], {}

    zh = cjk_count(raw)
    stats['cjk'] = zh
    stats['bytes'] = os.path.getsize(path)
    stats['lines'] = raw.count('\n') + 1

    if '\ufffd' in raw:
        fails.append('含替换字符 U+FFFD（编码损坏）')
    if raw.count('$$') % 2:
        fails.append('$$ 块数为奇数（%d）' % raw.count('$$'))

    heads = re.findall(r'^(#{1,6}) ', raw, re.M)
    stats['h1'] = sum(1 for h in heads if len(h) == 1)
    stats['h2'] = sum(1 for h in heads if len(h) == 2)
    stats['h3'] = sum(1 for h in heads if len(h) == 3)
    if stats['h1'] > 1:
        warns.append('H1 多于 1 个（%d）' % stats['h1'])
    if stats['h2'] < 1 and stats['h3'] < 1:
        fails.append('没有二级及以下标题')

    if args.min_cjk and zh < args.min_cjk:
        fails.append('汉字 %d < 下限 %d' % (zh, args.min_cjk))

    # 裸 TeX：先去掉 fenced code，再剥掉数学区间，剩下的命令/$$ 即裸奔
    body = re.sub(r'```[\s\S]*?```', '', raw)
    nomath = re.sub(r'\$\$[\s\S]*?\$\$', '', body)
    nomath = re.sub(r'(?<!\$)\$(?!\$)[^\n$]*\$', '', nomath)
    n_cmd = len(BARE_TEX.findall(nomath))
    n_disp = len(STRAY_DISPLAY.findall(nomath))
    if n_cmd:
        fails.append('疑似裸 TeX 命令：%d 处' % n_cmd)
    if n_disp:
        fails.append('数学区间外的 $$：%d 处' % n_disp)

    if args.banned and os.path.exists(args.banned):
        for lineno, line in enumerate(open(args.banned, encoding='utf-8'), 1):
            rule = line.strip()
            if not rule or rule.startswith('#'):
                continue
            m = re.findall(rule, raw)
            if m:
                fails.append('废止写法命中 /%s/（banned.txt:%d）：%d 处' % (rule, lineno, len(m)))

    if args.source and args.pages:
        try:
            a, b = [int(x) for x in args.pages.split(',')]
            pages = open(args.source, encoding='utf-8', errors='ignore').read().split('\f')
            en = len(re.findall(r"[A-Za-z][A-Za-z'\-]*", '\n'.join(pages[a-1:b-1])))
            stats['en_words'] = en
            if en:
                ratio = zh / en
                stats['ratio'] = round(ratio, 2)
                if ratio < args.ratio_min or ratio > args.ratio_max:
                    warns.append('汉字/英文词比 %.2f 超出 [%.1f, %.1f]，人工确认是否漏译/扩写'
                                 % (ratio, args.ratio_min, args.ratio_max))
        except Exception as e:  # noqa
            warns.append('对照底本失败：%s' % e)

    return fails, warns, stats


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('files', nargs='+')
    ap.add_argument('--min-cjk', type=int, default=0)
    ap.add_argument('--banned', help='每行一个正则，命中即 FAIL')
    ap.add_argument('--source', help='底本 txt（分页用 \\f）')
    ap.add_argument('--pages', help='本章在底本中的页范围，如 "15,31"')
    ap.add_argument('--ratio-min', type=float, default=0.9)
    ap.add_argument('--ratio-max', type=float, default=1.8)
    args = ap.parse_args()

    paths = []
    for p in args.files:
        paths.extend(sorted(glob.glob(p)) or [p])
    if not paths:
        print('没有匹配的文件'); sys.exit(2)

    bad = 0
    print('| 文件 | 汉字 | 英文词 | 比 | H2/H3 | 结果 | 说明 |')
    print('|---|---|---|---|---|---|---|')
    for p in paths:
        fails, warns, st = check_one(p, args)
        bad += 1 if fails else 0
        print('| {} | {} | {} | {} | {}/{} | {} | {} |'.format(
            os.path.basename(p), st.get('cjk', '-'), st.get('en_words', '-'),
            st.get('ratio', '-'), st.get('h2', '-'), st.get('h3', '-'),
            'FAIL' if fails else ('WARN' if warns else 'PASS'),
            '；'.join(fails + warns) or '—'))
    print('\n合计 %d 个文件，失败 %d 个' % (len(paths), bad))
    sys.exit(0 if bad == 0 else 1)


if __name__ == '__main__':
    main()
