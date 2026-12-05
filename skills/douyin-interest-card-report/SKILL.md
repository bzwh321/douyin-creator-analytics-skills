---
name: douyin-interest-card-report
description: 用 interest-card-cli 的投放数据生成一份自包含、零依赖的动态 HTML 数据分析报告（曝光/点击/落地页/互动/停留/收藏漏斗 + 每日趋势 + 自动结论）。当创作者要「看看兴趣卡数据」「出一份投放报告」「复盘曝光转化」，或需要把 data metrics 变成可读图表时使用。只适用于抖音兴趣卡项目（目录里有 .dycard/project.json）。
---

# 抖音兴趣卡 · 投放数据报告

把 `interest-card-cli data metrics` 的原始数字变成一份能直接发给同事的单文件 HTML：区间可切换、指标可切换、结论按规则自动生成、无数据时如实说「还没有数据」而不是画一条 0 的线。

## 先确认能拿到什么

`interest-card-cli data metrics --range <r> --trend --json` 只有这些指标（没有用户画像、没有单题作答、没有渠道拆分）：

| 指标 | 含义 |
| --- | --- |
| `show_user_cnt` | 曝光用户数 |
| `click_cnt` / `click_rate` | 点击次数 / 点击率 |
| `landing_user_cnt` / `landing_visit_cnt` | 落地页用户数 / 次数 |
| `interact_user_cnt` / `interact_rate` | 互动用户数 / 互动率 |
| `stay_duration_avg` | 平均停留时长（秒） |
| `collect_user_cnt` / `share_cnt` / `dislike_user_cnt` | 收藏 / 分享 / 不感兴趣 |

区间只有 **1d / 7d / 30d / 180d**（没有 90d，传了会报 `--range is one of 1d, 7d, 30d, 180d.`）。

开工前先向创作者确认一句分析口径（默认给 7d/30d/180d 三档 + 漏斗 + 每日趋势即可），别自己加「渠道归因」「人群画像」这类拿不到的维度。

## 生成

在兴趣卡工程目录（含 `.dycard/project.json`）执行：

```bash
node <skill>/scripts/build_report.mjs --project . --out reports/card-report.html
```

脚本自己调 CLI 拉 `7d,30d,180d` 与 `review status`，把三份数据内嵌进 HTML（自包含，离线可开）。换路径/换区间：

```bash
node <skill>/scripts/build_report.mjs --project <工程目录> --ranges 7d,30d --out reports/x.html
```

生成后 `start reports/card-report.html` 或用浏览器打开，按下面的标准自查。

## 作图标准（照抄，别自由发挥）

- **纸感底色 + 墨色正文**：`#f4f0e9` 纸色、`#2a2622` 墨色、衬线大标题；只用一个强调色，不要彩虹色板。
- **KPI 六宫格**：曝光用户 / 点击率 / 落地页用户 / 互动率 / 平均停留 / 收藏用户，大数字 + 单位，环比写「后半段 vs 前半段」，样本不足就写「区间内无对比」。
- **漏斗三段**：曝光 → 落地页 → 互动，条形长度按绝对值，右侧标注绝对值与相对上一环的流转率。
- **趋势只画有数据的日期**：缺失不补零；总量为 0 时显示空状态文案，不画 0 线。
- **结论必须由数据触发**：无数据 → 只给「尚未投放 + 发布前自测」两条；有数据 → 指出最大流失环节、点击率是否异常、停留时长是否够走完流程、收藏是否强信号。禁止套话。
- **口径脚注**：写明数据来源、按自然日聚合、比例保留一位小数、生成命令，让读者能复跑。

## 改样式 / 改逻辑

- 样式在 `scripts/report.css`，渲染在 `scripts/report.js`（纯 IIFE，无依赖），取数与组装在 `scripts/build_report.mjs`。
- 改完先 `node --check scripts/report.js`，再重建。内置 HTML 是**拷贝**进去的，改了源文件必须重建，否则页面还是旧代码。
- 没有真实数据时验证图表：`node scripts/make_qa.mjs`（读 `reports/card-report.html`，换成合成数据写 `reports/_qa.html`），截图核对坐标轴、tooltip、区间切换，再删掉 `_qa.html`。
- 页面按 1240px 内容宽设计，窄屏靠 `grid` 自动落列，不做媒体查询。

## 坑

- CLI 返回的 `value` 可能是字符串，直接 `.toFixed()` 会 `TypeError: v.toFixed is not a function` —— 统一 `Number()` 后再算。
- 浏览器打开 `file://` 可能缓存旧页面，重建后地址加 `?v=n` 或强制刷新。
- 报告只是读数，不改卡；发布、改文案仍走 `interest-card-cli` 的 push/publish 流程。
