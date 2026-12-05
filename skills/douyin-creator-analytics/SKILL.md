---
name: douyin-creator-analytics
description: 从零配置抖音环境（安装 douyin-open-cli、扫码关联账号、确认创作者中心登录态），并按目标自动路由到「个人账号视频复盘报告（桌面+手机版单文件 HTML）」或「兴趣卡投放数据报告（动态 HTML）」的端到端工作流 Skill。
---

# 抖音账号配置与数据分析全流程（端到端入口）

把「环境安装 → 账号授权关联 → 数据采集 → 清洗建模 → HTML 可视化报告」串成一个标准模块，开箱即用。

## 全流程总览

1. **环境检查与 CLI 安装**：安装 `douyin-open-cli`（若需兴趣卡数据则补装 `@open-dy/interest-card-cli`）与 Python `jieba`。
2. **账号授权关联**：
   - `douyin-open-cli auth login` 完成开放平台扫码授权（详情见 `../douyin-open-cli/SKILL.md`）。
   - 浏览器打开创作者中心 `https://creator.douyin.com` 并确认登录态（**播放量、涨粉、完播率、评论正文**仅创作者中心提供，开放 API 不返回）。
3. **选择分析场景**：
   - **场景 A：个人抖音视频数据分析与复盘** → 执行 `../douyin-video-review-report/SKILL.md`
   - **场景 B：抖音兴趣卡投放数据报告** → 执行 `../douyin-interest-card-report/SKILL.md`

---

## 第一步：环境安装与验证

### 1.1 安装 `douyin-open-cli`

- **macOS / Linux**：
  ```bash
  curl -fsSL https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.sh | sh
  douyin-open-cli --version
  ```
- **Windows（PowerShell）**：
  ```powershell
  $installer = Join-Path $env:TEMP "douyin-open-cli-install.ps1"
  Invoke-WebRequest -Uri "https://lf-aihub.douyinpic.com/obj/developer/douyin-open-cli/install.ps1" -OutFile $installer
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File $installer -AddToPath
  douyin-open-cli --version
  ```

### 1.2 安装报告依赖（仅视频复盘需要）

```bash
pip install jieba
```

### 1.3 如需兴趣卡投放报告（可选）

```bash
npx -y --registry https://registry.npmjs.org/ --@open-dy:registry=https://registry.npmjs.org/ @open-dy/interest-card-cli@beta install --skip-login --json
```

---

## 第二步：账号授权与数据边界说明

1. 检查开放平台登录态：
   ```bash
   douyin-open-cli auth status
   ```
   未登录时执行 `douyin-open-cli auth login --begin`，将生成的二维码展示给用户用手机抖音「扫一扫」确认，再执行 `douyin-open-cli auth login --complete`。
2. **能力边界（重要）**：
   - `douyin-open-cli video list` 仅返回作品基础信息与点赞/评论/分享/收藏计数，**不含播放量、粉丝增量、完播率、评论正文**。
   - 因此完整视频复盘必须在已登录 `creator.douyin.com` 的浏览器中抓取投稿分析、数据总览与评论管理页，再交给脚本清洗出图。

---

## 第三步：按场景出报告

### 场景 A：个人账号视频复盘（桌面版 + 手机版）

1. 在工作目录准备 `videos.json` 与 `comments.json`（按 `../douyin-video-review-report/SKILL.md` 抓取）。
2. 清洗数据：
   ```bash
   python ../douyin-video-review-report/scripts/build_dataset.py
   python ../douyin-video-review-report/scripts/build_comments.py
   ```
3. 生成单文件 HTML 报告：
   ```bash
   python ../douyin-video-review-report/scripts/build_video_report_v2.py --data-dir .
   python ../douyin-video-review-report/scripts/build_video_report_v2.py --data-dir . --mobile
   ```
   产物：`report/douyin-video-report.html`（桌面版）与 `report/douyin-video-report-mobile.html`（手机版）。

### 场景 B：兴趣卡投放数据报告

在含 `.dycard/project.json` 的兴趣卡工程目录执行：

```bash
node ../douyin-interest-card-report/scripts/build_report.mjs --project . --out reports/card-report.html
```
