# 版权门：先判能不能发，再决定怎么译

## 一、四种常见状态

| 状态 | 判据 | 译文可否公开 |
|---|---|---|
| 公有领域 | 作者逝世满保护期（中国：作者终生 + 50 年，至第 50 年末）；或明确放弃 | 可以，注明底本与译者 |
| CC BY / BY-SA | 书内版权页/首页声明 | 可以；BY 署名，SA 同协议 |
| CC BY-NC | 非商业 | 可以非商业公开，不得售卖/付费墙 |
| **CC BY-NC-ND** | 常见于学术书免费版（页脚每页印 license 行） | **不可以公开**；翻译=改编，ND 只许原样转载 |
| 出版社独家授权 | 中文版已引进（版权页有 ISBN/出版社/译者） | 不可以公开，除非拿到书面许可 |

## 二、判定动作

1. 翻底本前 10 页与页脚，抓 `Creative Commons`、`CC BY`、`©`、`All rights reserved`。
2. 查中文版是否已出版（出版社/译者/ISBN）。
3. 若 ND 或独家授权：**交付形态改为私有**（本地 + 私有仓库 + 私有云盘），并在 README 第一段写明边界。
4. 想要公开：向作者/出版社申请书面许可；邮件模板见下。NC 条件通常仍保留。

## 三、申请授权模板

```
Subject: Request: permission to publish a Chinese translation (non-commercial)

Dear [Author / Publisher],

I have translated [Book] ([Author], [Publisher], [Year]) into [language]
([N] chapters, for personal study). May I publish the translation
non-commercially, e.g. on GitHub under CC BY-NC-SA, with full attribution
to you?

If the [language] rights are exclusively licensed to a publisher, I
understand and will keep the translation private. In that case, may I at
least publish the terminology glossary and the tooling derived from my
translation work?

Best regards,
[Name]
```

## 四、私有也不等于豁免

- 私有仓库只是"未向公众发布"，ND/独家授权义务仍在：不得转公开、不得商用、不得再分发。
- `.gitignore` 必须挡住原书 PDF/EPUB 与抓取中间产物；仓库里只放译文与工具。
- README 首段固定写：底本许可、翻译属改编、保持 private 的原因。

## 五、署名与引用

> Author, *Title*. Publisher, Year. License.

译文另起一行注明译者与底本版本（PDF/EPUB 版本号、日期、页数），便于对照勘误。
