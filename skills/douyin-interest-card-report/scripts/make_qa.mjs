import fs from 'node:fs'

const html = fs.readFileSync('reports/card-report.html', 'utf8')

const defs = [
  ['show_user_cnt', '曝光用户数', 12000, 0.15],
  ['click_rate', '点击率', 0.035, 0.2],
  ['click_cnt', '点击次数', 4200, 0.15],
  ['landing_user_cnt', '落地页用户数', 3900, 0.15],
  ['landing_visit_cnt', '落地页次数', 5100, 0.15],
  ['interact_user_cnt', '互动用户数', 1500, 0.18],
  ['interact_rate', '互动率', 0.38, 0.1],
  ['stay_duration_avg', '平均停留时长', 42, 0.12],
  ['collect_user_cnt', '收藏用户数', 380, 0.2],
  ['share_cnt', '分享次数', 120, 0.25],
  ['dislike_user_cnt', '不感兴趣用户数', 60, 0.2],
]

function makeRange(days, range, label) {
  const metrics = defs.map(([name, title, base, noise]) => {
    const trend = []
    const start = new Date('2026-11-06')
    for (let i = 0; i < days; i++) {
      const d = new Date(start)
      d.setDate(d.getDate() + i)
      const wave = 1 + Math.sin(i / 3.2) * noise * 0.35 + (i / days) * 0.25
      trend.push({ day: d.toISOString().slice(0, 10), value: String(Number((base * wave).toFixed(4))) })
    }
    return { name, title, group: '', value: trend[trend.length - 1].value, hasData: true, trend }
  })
  return { range, label, empty: false, metrics }
}

const payloads = {
  '7d': makeRange(7, '7d', '近 7 天'),
  '30d': makeRange(30, '30d', '近 30 天'),
  '180d': makeRange(180, '180d', '近 180 天'),
}
const review = { total: 2, inFlight: false, onlineIssue: null }
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/'/g, '&#39;').replace(/"/g, '&quot;')

let out = html.replace(/data-payloads='[^']*'/, `data-payloads='${esc(JSON.stringify(payloads))}'`)
out = out.replace(/data-review='[^']*'/, `data-review='${esc(JSON.stringify(review))}'`)
fs.writeFileSync('reports/_qa.html', out)
console.log('qa written')
