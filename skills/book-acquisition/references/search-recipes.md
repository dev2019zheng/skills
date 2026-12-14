# 检索式与反查

目标：从"我知道书名"到"我拿到唯一确定的文件"，尽量少试错。

## 1. 先钉元数据

```bash
# ISBN → 出版社/页数/年份
curl -s "https://openlibrary.org/api/books?bibkeys=ISBN:<ISBN>&format=json&jscmd=data"
curl -s "https://www.googleapis.com/books/v1/volumes?q=isbn:<ISBN>"

# 书名 + 作者（多语言、去副标题）
curl -s "https://www.googleapis.com/books/v1/volumes?q=intitle:<title>+inauthor:<author>"

# 学术书：DOI / Crossref
curl -s "https://api.crossref.org/works?query.bibliographic=<title>&rows=3"
```

拿到：原文名、中译名、译者、版次、页数、ISBN。**页数是后面判对版的尺子。**

## 2. 通用搜索引擎的四种写法

```
"<书名>" "<作者>" filetype:epub
"<书名>" epub 下载 -京东 -当当
"<ISBN>" epub
"<书名>" "<译者>" site:douban.com          # 先确认中译本存在与译者
```

- 加 `-商城域名` 过滤电商页；加 `site:` 锁社区/书单站。
- 中文书优先搜**繁体名**（港台版常在公有领域库/档案馆里）。

## 3. 影子库/索引站

- 列表页搜索**必须带类型过滤**，否则命中期刊论文（例：`&topics%5B%5D=l` 表示只搜书）。
- 列表页给 `md5`；详情页（如 `ads.php?md5=…`）里才有带 `key` 的直链；取直链要带详情页作 referer。
- 校验用 md5 与大小双匹配，不要只看标题。
- 多个 TLD 轮换时，先测根域是否 200，再决定要不要走代理。

```bash
# 通用套路（把 <HOST> 换成本次可用入口）
curl -sL "https://<HOST>/index.php?req=<query>&topics%5B%5D=l" | grep -oE 'md5=[0-9a-f]{32}' | sort -u
curl -sL "https://<HOST>/ads.php?md5=<MD5>" | grep -oE 'get\.php\?md5=<MD5>&key=[A-Za-z0-9]+'
curl -sL -e "https://<HOST>/ads.php?md5=<MD5>" -o out.epub "https://<HOST>/get.php?md5=<MD5>&key=<KEY>"
```

## 4. 网盘分享

```bash
# 夸克：分享链 → 看目录 → 转存 → 拿 fid → 下载
node scripts/quark-drive.cjs share-detail --share-url <URL>
node scripts/quark-drive.cjs saveas --share-url <URL> --to-pdir-fid <目标目录fid>
node scripts/quark-drive.cjs browse --parent-fid <转存后目录fid> --all
node scripts/quark-drive.cjs download --fid <文件fid> --output-dir ./books
```

要点：必须"转存到自己空间"才有直链；同名目录不会合并，会生成 `(1)` 副本；出口网络要能连到网盘 API。

## 5. 文件名与 hash 反查

- 已知 md5/sha1：直接在各索引站搜 hash，比搜书名准。
- 已知文件名（如 `Understanding Deep Learning.pdf`）：搜文件名 + `pdf`，常命中镜像目录列表。
- 已知页数/版次：在结果页用页数过滤，能排掉"精简版/机翻版"。

## 6. 判定是否同一版（30 秒版）

```bash
python3 scripts/verify_download.py cand.epub --json | head -20   # 页数/字符/结构
pdftotext -f 1 -l 1 cand.pdf - | head -5                          # 首页文本
pdftotext -f <末页> -l <末页> cand.pdf - | head -5                 # 末页文本
```

三项全对才算同一版：**页数一致、目录条目一致、抽页文本一致**。
