(() => {
  const root = document.getElementById('app')
  const payloads = JSON.parse(root.dataset.payloads)
  Object.values(payloads).forEach((p) => {
    (p.metrics || []).forEach((m) => {
      m.value = m.value === '' || m.value === null ? 0 : Number(m.value)
      ;(m.trend || []).forEach((t) => {
        t.value = Number(t.value)
      })
    })
  })
  const review = JSON.parse(root.dataset.review)
  const projectId = root.dataset.project
  const projectName = root.dataset.name
  const generatedAt = root.dataset.generated
  const ranges = Object.keys(payloads)

  const KPI = [
    { name: 'show_user_cnt', label: '曝光用户数' },
    { name: 'click_rate', label: '点击率' },
    { name: 'landing_user_cnt', label: '落地页用户' },
    { name: 'interact_rate', label: '互动率' },
    { name: 'stay_duration_avg', label: '平均停留' },
    { name: 'collect_user_cnt', label: '收藏用户' },
  ]

  let range = ranges.includes('30d') ? '30d' : ranges[0]
  let metricName = 'show_user_cnt'

  const state = () => payloads[range]
  const metric = (name) => state().metrics.find((m) => m.name === name)

  // ---------- 格式化 ----------
  const isRate = (name) => /_rate$/.test(name)
  function fmt(name, v) {
    if (v === null || v === undefined || v === '' || Number.isNaN(Number(v))) return '—'
    v = Number(v)
    if (isRate(name)) {
      const pct = v <= 1 ? v * 100 : v
      return `${pct.toFixed(pct >= 10 ? 0 : 1)}%`
    }
    if (name === 'stay_duration_avg') {
      if (v >= 60) return `${Math.floor(v / 60)}<small>分</small>${Math.round(v % 60)}<small>秒</small>`
      return `${v.toFixed(1)}<small>秒</small>`
    }
    return Math.round(v).toLocaleString('zh-CN')
  }
  const plain = (name, v) => (isRate(name) ? `${(Number(v) <= 1 ? Number(v) * 100 : Number(v)).toFixed(1)}%` : Math.round(Number(v)).toLocaleString('zh-CN'))

  function halfDelta(m) {
    const pts = (m.trend || []).filter((p) => p.value !== undefined)
    if (pts.length < 4) return null
    const mid = Math.floor(pts.length / 2)
    const avg = (arr) => arr.reduce((s, p) => s + p.value, 0) / Math.max(1, arr.length)
    const prev = avg(pts.slice(0, mid))
    const curr = avg(pts.slice(mid))
    if (!prev) return curr > 0 ? { dir: 'new' } : null
    const pct = ((curr - prev) / prev) * 100
    return { dir: pct > 0.5 ? 'up' : pct < -0.5 ? 'down' : 'flat', pct: Math.abs(pct) }
  }

  // ---------- 组件 ----------
  function statusInfo() {
    if (review && review.onlineIssue) return { text: '线上版本异常', cls: 'review' }
    if (review && review.inFlight) return { text: '审核中', cls: 'review' }
    if (review && review.total > 0) return { text: '已上线', cls: 'live' }
    return { text: '尚未发布', cls: '' }
  }

  function kpiCards() {
    return KPI.map(({ name, label }) => {
      const m = metric(name)
      if (!m) return ''
      const d = halfDelta(m)
      let delta = m.hasData ? '<div class="delta">区间内无对比</div>' : '<div class="delta">—</div>'
      if (d && d.dir === 'new') delta = '<div class="delta up">后半段开始有数据</div>'
      else if (d) {
        const arrow = d.dir === 'up' ? '↑' : d.dir === 'down' ? '↓' : '→'
        const word = d.dir === 'up' ? '上升' : d.dir === 'down' ? '下降' : '持平'
        delta = `<div class="delta ${d.dir}">后半段${word} ${arrow} ${d.pct.toFixed(1)}%</div>`
      }
      return `<div class="kpi">
        <div class="label">${label}</div>
        <div class="value">${fmt(name, m.value)}</div>
        ${delta}
      </div>`
    }).join('')
  }

  function funnel() {
    const show = metric('show_user_cnt')
    const land = metric('landing_user_cnt')
    const inter = metric('interact_user_cnt')
    const rows = [
      ['曝光用户', show && show.value, 1],
      ['落地页用户', land && land.value, show && show.value],
      ['互动用户', inter && inter.value, land && land.value],
    ]
    const max = Math.max(1, ...rows.map((r) => r[1] || 0))
    return rows
      .map(([name, value, base], i) => {
        const rate = i === 0 ? '基准' : base ? `${((value / base) * 100).toFixed(1)}% 流转` : '—'
        return `<div class="funnel-row">
          <div class="name">${name}</div>
          <div class="funnel-bar"><span style="width:${Math.max(2, ((value || 0) / max) * 100)}%"></span></div>
          <div class="num">${Math.round(value || 0).toLocaleString('zh-CN')}<small>${rate}</small></div>
        </div>`
      })
      .join('')
  }

  function insights() {
    const s = state()
    const show = metric('show_user_cnt')?.value || 0
    const land = metric('landing_user_cnt')?.value || 0
    const inter = metric('interact_user_cnt')?.value || 0
    const clickRate = metric('click_rate')?.value || 0
    const stay = metric('stay_duration_avg')?.value || 0
    const collect = metric('collect_user_cnt')?.value || 0

    const out = []
    if (s.empty || show === 0) {
      out.push('<b>暂无投放数据。</b>卡片还没有产生线上曝光，接入数据后这里会自动给出漏斗与趋势判断。')
      out.push('发布前先自测：卡面 3 秒内能否看懂「这是什么、点开能得到什么」，落地页首屏是否直接进入题目。')
    } else {
      out.push(`区间曝光 <b>${Math.round(show).toLocaleString('zh-CN')}</b> 人${show < 1000 ? '，样本偏小，比例类指标只作方向参考' : ''}。`)
      const d1 = show ? ((land - show) / show) * 100 : 0
      const d2 = land ? ((inter - land) / land) * 100 : 0
      if (Math.abs(d2) > Math.abs(d1)) {
        out.push(`最大流失在<b>落地页 → 互动</b>：只有 ${d2.toFixed(1)}%，说明点进来的人没被题目留住，先改首屏和第一题。`)
      } else {
        out.push(`最大流失在<b>曝光 → 落地页</b>：${d1.toFixed(1)}%，说明卡面信息或按钮不够想点，先改卡面标题与主图。`)
      }
      out.push(`点击率 <b>${(clickRate <= 1 ? clickRate * 100 : clickRate).toFixed(1)}%</b>，平均停留 <b>${stay.toFixed(1)} 秒</b>${stay < 15 ? '，低于完成 10 题所需时间，题目数量或文案可能让人提前退出' : '，时长足够走完主要流程'}。`)
      if (inter > 0) {
        const cRate = (collect / inter) * 100
        out.push(`互动用户中 <b>${cRate.toFixed(1)}%</b> 收藏；收藏是最强的「想回来再看」信号，可作为后续版本的重点观察指标。`)
      }
    }
    return out
      .slice(0, 4)
      .map((t, i) => `<li><span class="idx">0${i + 1}</span><span>${t}</span></li>`)
      .join('')
  }

  function metricTabs() {
    const list = ['show_user_cnt', 'click_cnt', 'landing_user_cnt', 'interact_user_cnt', 'collect_user_cnt']
      .map((n) => metric(n))
      .filter(Boolean)
    return list
      .map(
        (m) =>
          `<button class="metric-tab" data-metric="${m.name}" aria-pressed="${m.name === metricName}">${m.title}</button>`,
      )
      .join('')
  }

  function lineChart() {
    const m = metric(metricName)
    if (!m) return '<div class="empty">该指标在当前区间没有数据。</div>'
    const pts = m.trend || []
    if (!pts.length) return '<div class="empty">该区间没有按天的趋势数据。</div>'
    if (pts.every((p) => p.value === 0)) {
      return '<div class="empty" style="padding:56px 28px"><b>还没有可画的数据。</b><br />卡片发布产生曝光后，这里会按天显示趋势；当前所有日期均为 0，不补零画线。</div>'
    }
    const W = 900
    const H = 300
    const pad = { l: 54, r: 18, t: 18, b: 34 }
    const max = Math.max(1, ...pts.map((p) => p.value))
    const niceMax = niceCeil(max)
    const x = (i) => pad.l + (i / Math.max(1, pts.length - 1)) * (W - pad.l - pad.r)
    const y = (v) => H - pad.b - (v / niceMax) * (H - pad.t - pad.b)
    const path = pts.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join(' ')
    const area = `${path} L${x(pts.length - 1).toFixed(1)},${H - pad.b} L${x(0).toFixed(1)},${H - pad.b} Z`
    const tickVals = (() => {
      if (isRate(metricName) || metricName === 'stay_duration_avg') {
        return [0, 0.25, 0.5, 0.75, 1].map((t) => niceMax * t)
      }
      const step = Math.max(1, Math.ceil(niceMax / 4))
      const vals = []
      for (let v = 0; v <= niceMax; v += step) vals.push(v)
      if (vals[vals.length - 1] !== niceMax) vals.push(niceMax)
      return vals
    })()
    const ticks = tickVals.map((v) => {
      return `<line class="gridline" x1="${pad.l}" y1="${y(v)}" x2="${W - pad.r}" y2="${y(v)}" />
        <text x="${pad.l - 10}" y="${y(v) + 4}" text-anchor="end">${axisLabel(v)}</text>`
    })
    const step = Math.max(1, Math.ceil(pts.length / 7))
    const xLabels = pts
      .map((p, i) =>
        i % step === 0 || i === pts.length - 1
          ? `<text x="${x(i)}" y="${H - pad.b + 18}" text-anchor="middle">${p.day.slice(5)}</text>`
          : '',
      )
      .join('')
    const dots = pts
      .map((p, i) => `<circle class="dot-hit" data-i="${i}" cx="${x(i)}" cy="${y(p.value)}" r="10" fill="transparent" />`)
      .join('')
    return `<div class="chart-host">
      <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" role="img" aria-label="${m.title}趋势">
        <defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#2a2622" stop-opacity="0.16" />
          <stop offset="100%" stop-color="#2a2622" stop-opacity="0" />
        </linearGradient></defs>
        ${ticks.join('')}
        <path d="${area}" fill="url(#fill)" />
        <path d="${path}" fill="none" stroke="#2a2622" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" />
        <g class="axis">${xLabels}</g>
        ${dots}
      </svg>
      <div class="tooltip" id="tip"></div>
    </div>`
  }

  function axisLabel(v) {
    if (isRate(metricName)) {
      const pct = v <= 1 ? v * 100 : v
      return `${pct.toFixed(pct >= 10 ? 0 : 1)}%`
    }
    if (metricName === 'stay_duration_avg') return `${Math.round(v)}s`
    return Math.round(v).toLocaleString('zh-CN')
  }

  function niceCeil(v) {
    const p = Math.pow(10, Math.floor(Math.log10(Math.max(1, v))))
    const n = v / p
    const m = n <= 1 ? 1 : n <= 2 ? 2 : n <= 5 ? 5 : 10
    return m * p
  }

  // ---------- 渲染 ----------
  function render() {
    const st = statusInfo()
    const s = state()
    root.innerHTML = `
      <div class="wrap">
        <div class="masthead">
          <div>
            <div class="kicker">Douyin Interest Card · Data Review</div>
            <h1>${esc(projectName)} · 投放数据报告</h1>
          </div>
          <div class="masthead-right">
            项目 <b>${esc(projectId)}</b><br />
            数据区间 <b>${esc(s.label)}</b><br />
            生成于 <b>${esc(generatedAt)}</b>
          </div>
        </div>

        <div class="statusbar">
          <span class="badge"><span class="dot ${st.cls}"></span>${st.text}</span>
          <span>版本数 ${review && typeof review.total === 'number' ? review.total : '—'}</span>
          <span>数据源 interest-card-cli data metrics</span>
          ${s.empty ? '<span>当前区间无投放数据</span>' : ''}
        </div>

        <div class="toolbar">
          <div class="tabs" role="tablist">
            ${ranges
              .map(
                (r) =>
                  `<button class="tab" role="tab" data-range="${r}" aria-selected="${r === range}">${payloads[r].label}</button>`,
              )
              .join('')}
          </div>
          <div class="hint">切换区间即时重算，不重新拉数</div>
        </div>

        <section>
          <div class="kpis">${kpiCards()}</div>
        </section>

        <section>
          <div class="sec-head"><h2>转化结构</h2><span class="note">曝光 → 落地页 → 互动</span></div>
          <div class="grid-2">
            <div class="panel">
              <h3>漏斗</h3>
              <div class="sub">百分比为相对上一环节的流转率</div>
              <div class="funnel">${funnel()}</div>
            </div>
            <div class="panel">
              <h3>读出来的结论</h3>
              <div class="sub">按当前区间自动生成，发布后可复跑</div>
              <ul class="insights">${insights()}</ul>
            </div>
          </div>
        </section>

        <section>
          <div class="sec-head"><h2>每日趋势</h2><span class="note">按天口径，缺失日期不补零</span></div>
          <div class="panel" style="margin-top:16px">
            <div class="chart-head">
              <div class="metric-tabs">${metricTabs()}</div>
            </div>
            <div id="chart">${lineChart()}</div>
          </div>
        </section>

        <div class="foot">
          <b>口径</b>：指标来自 <code>interest-card-cli data metrics</code>，按自然日聚合；比例类指标保留一位小数，人数四舍五入。<br />
          <b>趋势</b>：仅绘制实际有数据的日期，不补零；样本低于 1,000 曝光时，比例波动先当方向看。<br />
          <b>刷新</b>：<code>node tools/card-report/build_report.mjs --project .</code>，生成后直接打开本文件。
        </div>
      </div>`
    bind()
  }

  function bind() {
    root.querySelectorAll('.tab').forEach((el) =>
      el.addEventListener('click', () => {
        range = el.dataset.range
        if (!metric(metricName)) metricName = 'show_user_cnt'
        render()
      }),
    )
    root.querySelectorAll('.metric-tab').forEach((el) =>
      el.addEventListener('click', () => {
        metricName = el.dataset.metric
        render()
      }),
    )
    const svg = root.querySelector('#chart svg')
    const tip = root.querySelector('#tip')
    if (!svg || !tip) return
    const m = metric(metricName)
    const pts = m ? m.trend || [] : []
    svg.addEventListener('mousemove', (e) => {
      const hit = e.target.closest('.dot-hit')
      if (!hit) return tip.style.opacity = 0
      const i = Number(hit.dataset.i)
      const p = pts[i]
      if (!p) return
      const rect = svg.getBoundingClientRect()
      const cx = Number(hit.getAttribute('cx'))
      const cy = Number(hit.getAttribute('cy'))
      tip.style.left = `${(cx / 900) * rect.width}px`
      tip.style.top = `${(cy / 300) * rect.height}px`
      tip.textContent = `${p.day} · ${plain(metricName, p.value)}`
      tip.style.opacity = 1
    })
    svg.addEventListener('mouseleave', () => (tip.style.opacity = 0))
  }

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
  }

  render()
})()
