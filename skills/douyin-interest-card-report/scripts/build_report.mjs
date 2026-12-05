#!/usr/bin/env node
/**
 * 兴趣卡数据分析报告生成器（零依赖）
 *
 * 用法：
 *   node build_report.mjs --project <工程目录> [--ranges 7d,30d,90d] [--out <输出 html>]
 *
 * 数据来源：interest-card-cli data metrics --range <r> --trend --json
 * 说明：报告是自包含 HTML（内联 CSS/JS/SVG），离线可看；区间切换在浏览器里完成，
 *       因此构建时把每个区间的数据一起内嵌。
 */
import { execFileSync } from 'node:child_process'
import { mkdirSync, writeFileSync, readFileSync } from 'node:fs'
import { dirname, join, resolve } from 'node:path'

const args = process.argv.slice(2)
const getArg = (name, fallback) => {
  const i = args.indexOf(name)
  return i >= 0 && args[i + 1] ? args[i + 1] : fallback
}

const project = resolve(getArg('--project', process.cwd()))
const ranges = getArg('--ranges', '7d,30d,180d').split(',').filter(Boolean)
const out = resolve(getArg('--out', join(project, 'reports', 'card-report.html')))

const PROJECT_NAME = getArg('--name', '我的兴趣卡')
const PROJECT_ID = getArg('--id', '')

function cliJSON(argv) {
  const stdout = execFileSync(`interest-card-cli ${argv.join(' ')}`, {
    cwd: project,
    encoding: 'utf8',
    shell: true,
    maxBuffer: 32 * 1024 * 1024,
  })
  const start = stdout.indexOf('{')
  if (start < 0) throw new Error(`CLI 未返回 JSON: ${stdout.slice(0, 200)}`)
  return JSON.parse(stdout.slice(start))
}

const rangeLabel = { '1d': '近 1 天', '7d': '近 7 天', '30d': '近 30 天', '90d': '近 90 天', '180d': '近 180 天' }

// ---------- 采集 ----------
const payloads = {}
for (const range of ranges) {
  const res = cliJSON(['data', 'metrics', '--range', range, '--trend', '--json'])
  const metrics = (res.data && res.data.metrics) || []
  payloads[range] = {
    range,
    label: rangeLabel[range] || range,
    empty: Boolean(res.data && res.data.empty) || metrics.every((m) => !m.hasData),
    metrics: metrics.map((m) => ({
      name: m.name,
      title: m.title,
      group: m.group,
      value: Number(m.actualValue) || 0,
      hasData: Boolean(m.hasData),
      trend: (m.trend || []).map((p) => ({ day: p.day, value: Number(p.value) || 0 })),
    })),
  }
}

let review = null
try {
  review = cliJSON(['review', 'status', '--json']).data
} catch (error) {
  review = { error: String(error.message || error).slice(0, 200) }
}

const generatedAt = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  dateStyle: 'medium',
  timeStyle: 'short',
}).format(new Date())

const html = render({ payloads, ranges, review, generatedAt, project, PROJECT_NAME, PROJECT_ID })
mkdirSync(dirname(out), { recursive: true })
writeFileSync(out, html, 'utf8')
console.log(JSON.stringify({ ok: true, out, ranges, empty: ranges.every((r) => payloads[r].empty) }))

// ---------- 渲染 ----------
function render(ctx) {
  const css = readFileSync(new URL('./report.css', import.meta.url), 'utf8')
  const js = readFileSync(new URL('./report.js', import.meta.url), 'utf8')
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>${esc(ctx.PROJECT_NAME)} · 投放数据报告</title>
<style>${css}</style>
</head>
<body>
<div id="app" data-payloads='${esc(JSON.stringify(ctx.payloads))}' data-review='${esc(JSON.stringify(ctx.review))}' data-project='${esc(ctx.PROJECT_ID)}' data-name='${esc(ctx.PROJECT_NAME)}' data-generated='${esc(ctx.generatedAt)}'></div>
<script>${js}</script>
</body>
</html>`
}

function esc(s) {
  return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/'/g, '&#39;').replace(/"/g, '&quot;')
}
