# Douyin Creator Analytics Skills

一套面向 AI Coding Agent（Claude Code / Codex / DeepSeek Harness / Cursor / Trae）的**抖音 CLI 配置、账号关联与数据分析报告**完整 Skill 套件。

打通从 **CLI 安装 → 扫码登录授权 → 数据采集边界识别 → 清洗建模 → 单文件 HTML 可视化报告（桌面 + 手机双端）** 的全流程。

---

## 包含的 Skills

| Skill 目录 | 职责 | 适用场景 |
| :--- | :--- | :--- |
| [`skills/douyin-creator-analytics`](skills/douyin-creator-analytics/SKILL.md) | **端到端总入口 Skill** | 从零配置环境、引导登录授权，并自动路由到视频复盘或兴趣卡报告 |
| [`skills/douyin-open-cli`](skills/douyin-open-cli/SKILL.md) | **抖音开放平台 CLI Skill** | `douyin-open-cli` 扫码授权（`auth login`）、状态检查、作品与收藏查询、跨平台执行规范 |
| [`skills/douyin-video-review-report`](skills/douyin-video-review-report/SKILL.md) | **个人视频数据复盘 Skill** | 抓取创作者中心播放/涨粉/完播/评论数据，生成「互联网报告模板」单文件 HTML（桌面版 + 手机版） |
| [`skills/douyin-interest-card-report`](skills/douyin-interest-card-report/SKILL.md) | **兴趣卡投放数据报告 Skill** | 调用 `interest-card-cli data metrics` 生成曝光→点击→落地页→互动漏斗与趋势分析 HTML |

---

## 快速安装

### 方式 1：复制全部 Skill 到本地 Agent Skills 目录

将本仓库 `skills/` 下的 4 个目录复制到你的 Agent Skills 目录（以 `~/.agents/skills/` 为例）：

- **macOS / Linux**:
  ```bash
  git clone https://github.com/bzwh321/douyin-creator-analytics-skills.git
  mkdir -p ~/.agents/skills
  cp -r douyin-creator-analytics-skills/skills/* ~/.agents/skills/
  ```
- **Windows (PowerShell)**:
  ```powershell
  git clone https://github.com/bzwh321/douyin-creator-analytics-skills.git
  New-Item -ItemType Directory -Force -Path "$env:USERPROFILE\.agents\skills" | Out-Null
  Copy-Item -Recurse -Force "douyin-creator-analytics-skills\skills\*" "$env:USERPROFILE\.agents\skills\"
  ```

> 若使用 Codex，可把目标路径换为 `$env:USERPROFILE\.codex\skills`；Claude Code 可放到 `~/.claude/skills/`。

### 方式 2：安装 Python 分词依赖（视频复盘词云需要）

```bash
pip install jieba
```

---

## 完整工作流（从配置到出报告）

```
[1. 安装 douyin-open-cli]
        │
        ▼
[2. auth login 扫码授权 + 确认创作者中心登录态]
        │
        ├──▶ [3A. 个人视频复盘]
        │       ├── 浏览器采集投稿分析 / 数据总览 / 评论管理 (videos.json + comments.json)
        │       ├── build_dataset.py + build_comments.py 清洗
        │       └── build_video_report_v2.py [--mobile] → 桌面版 & 手机版单文件 HTML
        │
        └──▶ [3B. 兴趣卡投放分析]
                └── build_report.mjs → 7d/30d/180d 漏斗 + 趋势动态 HTML
```

### 为什么视频复盘要结合创作者中心？

实测 `douyin-open-cli` 开放平台接口（`video list`）仅返回点赞、评论、分享、收藏计数，**不提供播放量、粉丝增量、5s 完播率、2s 跳出率及评论正文**。因此套件在 `douyin-video-review-report` 中明确了分工：

1. `douyin-open-cli` 负责开放平台登录鉴权、基础作品与收藏查询；
2. 创作者中心（`creator.douyin.com`）负责播放、涨粉、留存台阶与评论区原声采集；
3. Python 脚本离线完成清洗、分词词云、主题聚类与 SVG 图表渲染，输出零外部依赖的单文件 HTML。

---

## 报告产出示例与特性

### 个人视频数据复盘（`douyin-video-review-report`）
- **零外部依赖单文件 HTML**（内置锁定样式 `assets/wechat_dashboard_v2.css` 与手绘 SVG 图表）
- **核心模块**：
  - 区间播放 / 区间涨粉 / 互动率 / 爆款集中度四卡概览
  - 播放帕累托分布 + 结论先行卡片
  - 播放量（对数轴）× 涨粉量散点图 + 内容类型拆解
  - 全字段视频下钻表（核心列：**每千播放涨粉**）
  - 头部视频留存台阶（2s 留存 → 5s 完播 → 完播率）+ 发布时段/星期分布
  - `jieba` 评论词云 + 评论主题分布 + 高赞真实原声
  - **桌面版 & 手机版（520px 卡片流布局）**双模式：`--mobile` 一键切换

### 兴趣卡投放报告（`douyin-interest-card-report`）
- 零依赖 Node 脚本调用 `interest-card-cli data metrics`，自动拉取 `7d / 30d / 180d` 趋势与审核状态
- 支持区间切换、指标切换、SVG 折线悬停提示与空数据安全占位

---

## 目录结构

```text
douyin-creator-analytics-skills/
├── README.md
└── skills/
    ├── douyin-creator-analytics/
    │   └── SKILL.md
    ├── douyin-open-cli/
    │   ├── SKILL.md
    │   └── references/
    │       ├── auth.md
    │       ├── cli.md
    │       ├── user.md
    │       └── video/read.md
    ├── douyin-video-review-report/
    │   ├── SKILL.md
    │   ├── assets/
    │   │   └── wechat_dashboard_v2.css
    │   └── scripts/
    │       ├── build_dataset.py
    │       ├── build_comments.py
    │       └── build_video_report_v2.py
    └── douyin-interest-card-report/
        ├── SKILL.md
        └── scripts/
            ├── build_report.mjs
            ├── make_qa.mjs
            ├── report.css
            └── report.js
```

---

## License

MIT
