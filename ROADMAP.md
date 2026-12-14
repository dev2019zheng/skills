# 进度

## 当前阶段

整理并维护可复用的协作技能。

## 已完成

- 仓库提供 `intent-first` 技能与安装说明。
- 收录 `practical-colleague` 通用正文与行为示例，并补充技能目录及调用说明。
- 建立已确认的最小仓库约定。
- 收录 `book-acquisition`（找书/取书/验书/修书/入库）：按源类型而非站点组织，5 份 references + 3 个脚本，已在真实文件上验证（水印 epub 修复后断链 0、718 图、6,733,968 B；txt→epub 39 章 PASS）。
- 收录 `book-translation`（书稿整本翻译流水线）：六阶段流程、7 份 references、3 个参数化脚本，已在 21 章实战项目上跑通（构建 467,142 B、`<math>` 3830/3830、裸 TeX 0、`check_epub` PASS）。

## 进行中

- 无。

## 待办与阻塞

- 真实仓库长任务中的行为改善尚待验证。

## 最近验证

- `book-translation` 三个脚本在真实书稿上验证：`check_zh.py` 21 章全 PASS；`build_epub.py --strict` 断言全过（pandoc stderr 0 行、MathML 1:1、裸 $$ 0）；`check_epub.py` spine 24 / manifest 26 / 断链 0。
- `book-acquisition` 三脚本实测：`verify_download.py` 正确报出「章节文件无扩展名 10 个」并算出正文 192,482 字符；`epub_fix.py` 修完 `missing_manifest=[] / dangling_spine=[] / broken_links=0`，`check_epub.py` PASS（spine 13 / manifest 734 / 图 718）；`txt2epub.py` 切 39 章、pandoc 警告 0。
- `practical-colleague` 已通过技能元数据、相对引用和公开内容检查；公开内容不含本地聊天摘录或内部项目链接。
- 本地草案的小样本新旧场景对照均通过行为检查，未证明稳定提升；本次同步仅整理通用发布内容，未重复模型评测。
