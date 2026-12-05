---
name: douyin-video-review-report
description: 把抖音创作者中心的真实数据（播放、涨粉、完播、评论）做成一份锁定「互联网报告模板」的单文件 HTML 视频复盘。当创作者要「看看我的视频数据」「哪条视频涨粉」「做一份账号复盘」「评论都在问什么」「下一条拍什么」时使用。只适用于自己的抖音账号（需要已登录创作者中心）。
---

# 抖音视频数据复盘报告

产出：一份自包含 HTML（零外部依赖、SVG 手绘图表），按 `wechat-dashboard-report-style` 的锁定模板排版，数据全部内嵌。

## 0. 先确认三件事

1. 账号已登录创作者中心（`creator.douyin.com`，浏览器里能看到数据页）。
2. 统计区间：至少 30 天，最好覆盖一次爆款前后。
3. 评论抓取范围：默认抓播放 TOP 8 的评论（每条约 20–40 条即可），全量不现实。

## 1. 取数（创作者中心，浏览器操作）

不要用 `douyin-open-cli`：开放 API 只有点赞/评论/分享/收藏计数，**没有播放量、没有涨粉、没有评论正文**。

| 数据 | 页面 | 说明 |
|---|---|---|
| 作品逐条指标 | `/creator-micro/data-center/content` → 投稿列表 | 15 列：作品名称/发布时间、审核状态、播放量、完播率、5s完播率、封面点击率、2s跳出率、平均播放时长、点赞量、分享量、评论量、收藏量、主页访问量、粉丝增量 |
| 账号概览/粉丝画像 | `/creator-micro/data-center/operation` | 统计周期、播放、互动率、完播率、粉丝净增、年龄/设备/地域/兴趣分布 |
| 评论正文 | `/creator-micro/interactive/comment` | 先点「选择作品」选一条，评论 DOM 为 `[class*=container-sXKyMs]`，滚到底出现「没有更多评论」 |

抓取要点：
- 列表是虚拟滚动，必须边滚边把行文本落盘，不能一次 innerHTML。
- 导出按钮走 blob，`ego_download` 只能拿到 `path: null`，别指望下载文件。
- 页面内写文件用 `await import('node:fs')`（ego runtime 没有 `require`）。

产出两个 JSON 到工作目录：`videos.json`（原始行）、`comments.json`（按作品分组）。

## 2. 清洗

```bash
python build_dataset.py   # videos.json → videos_clean.json（19 条左右有效）
python build_comments.py  # comments.json → comments_clean.json
```

`build_dataset.py` 负责万/亿换算、百分比与「N分N秒」解析。**日期正则必须允许「图文」**（`(20\d\d-\d\d-\d\d \d\d:\d\d)\s*(\S+)$`），否则会报 `ValueError: time data '' matches format`。

## 3. 出报告

```bash
python scripts/build_video_report_v2.py --data-dir <数据目录>           # → <数据目录>/report/douyin-video-report.html（桌面/投屏）
python scripts/build_video_report_v2.py --data-dir <数据目录> --mobile  # → <数据目录>/report/douyin-video-report-mobile.html（手机）
```

必须复用锁定模板 CSS：`assets/wechat_dashboard_v2.css`（随 Skill 打包）（原样内联，不改色值/字体/圆角/6:4 栏）。不要改动色值、字体、圆角与 6:4 栅格结构。

固定结构（顺序别改）：
1. hero：kicker + 一句话结论式标题 + 4 个 pill（账号/样本/区间/数据源）
2. 4 个指标卡：区间播放、区间涨粉、互动率、爆款集中度
3. section 01：播放帕累托（bar-row，含「尾部 N 条合计」）+ 结论先行 4 张 insight
4. section 02：播放-涨粉散点（对数 x 轴、气泡=播放、最凉的三条标短名）+ 内容类型 bar-row
5. section 03：全字段下钻表（19 行，第 1 行 hot 高亮，粉/千播为核心列）
6. section 04：留存四宫格（含「短梗反例」）+ 发布时间（时段 + 星期两组）
7. section 05：评论词云（flex 流式，词数 ≤34）+ 主题分布 + 3 条原声
8. section 06：下一步 4 张行动卡
9. footer：样本、口径、局限（必须写清评论只抓了多少条、画像只有 7 天）

## 3.1 手机版（同一套数据，另出一份）

`--mobile` 开关只改排版，不改数据与结论：

- `.page` 限宽 520px 居中，宽屏时 body 铺 `#efe6db` 底色；**所有手机规则不加 @media**，这样在 1280 宽的浏览器里也能直接截图验收。
- 指标卡 2×2、`.layer` / `.insight-grid` / `.figure-grid` 全部单列，`grid-template-columns` 必须写 `minmax(0,1fr)`，否则锁定模板里的 `white-space:nowrap`（`.bar-name`、`.summary-note`）会把列撑到内容宽度、整页横向溢出。
- 表格换成 `.mcard` 卡片列表（标题截 34 字 + 7 个指标格）；条形图改成「名称一行、条＋数值一行」，隐藏第 4 列 note。
- 散点缩小到 `430×310`、字号 `F=1.7`，点内画 ①②③ 编号，副标题用 `SCAT_SUB` 说明编号对应哪条；x 轴只留 4 个刻度。
- 词云字号上限从 35 降到 23，词数仍 ≤34。

验收同样看 `document.documentElement.scrollWidth > innerWidth` 必须为 false，并逐段截图确认长标题不撑破卡片。

## 4. 验收（缺一不可）

```bash
# 打开 HTML 后
document.documentElement.scrollWidth > innerWidth   # 必须 false
```

- 1280 宽下整页截图，逐段看：散点 y 刻度不能是 129/258 这种怪值；词云不能重叠；表格数字列右对齐。
- 每张图旁边的结论必须能和表里的数字对上（最容易写错的是「几条低于 1 万」「点击率高却播放低」）。
- 时长口径写明：`完播率`=创作者中心原始值，`5s 完播率` 即「过 5 秒」。

## 5. 常见坑

- 分类别硬凑：标题语义分类会有 40% 进「其他」，那就如实写「未匹配」，别为了让图好看强行归类。
- 散点气泡半径用 `3 + 9*sqrt(play/max)`，别用线性，否则 13 万那条会盖住整张图。
- bar 卡片是 160px 标签列，长标题会截断——加 `title` 属性，不要加宽列。
- 评论主题用关键词规则即可，但「专业化」会被「专业」误判进求职类，正则要写 `专业(?!化)`。
