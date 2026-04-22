import { useState, useEffect, useCallback } from 'react'
import { Doughnut, Line } from 'react-chartjs-2'
import { api } from '../api'
import { fmt, catColor, catDash, catPillStyle, pivotOverTime, getHashParams, setHashParams, recentMonths, recentYears, recentQuarters, recentWeeks } from '../utils'
import { usePrivacy } from '../PrivacyContext'

const MONTHS   = recentMonths(24)
const YEARS    = recentYears(5)
const QUARTERS = recentQuarters(8)
const WEEKS    = recentWeeks(52)

const NON_SPENDING = new Set(['Investments', 'Money Transfers', 'Taxes', 'Mortgage'])

const PERIODS = ['Weekly', 'Monthly', 'Quarterly', 'Yearly']
const PERIOD_WORD = { Weekly: 'week', Monthly: 'month', Quarterly: 'quarter', Yearly: 'year' }
const TREND_TAG  = { Weekly: 'WoW', Monthly: 'MoM', Quarterly: 'QoQ', Yearly: 'YoY' }

function makeExternalTooltip(privacy) {
  return ({ chart, tooltip }) => {
    let el = chart.canvas.parentNode.querySelector('.chart-tooltip')
    if (!el) {
      el = document.createElement('div')
      el.className = 'chart-tooltip'
      chart.canvas.parentNode.appendChild(el)
    }
    if (tooltip.opacity === 0) { el.style.opacity = '0'; return }
    const lines = (tooltip.body || []).flatMap(b => b.lines)
    el.innerHTML = lines.join('<br>')
    el.style.filter = privacy ? 'blur(3px)' : 'none'
    el.style.opacity = '1'
    el.style.left = chart.canvas.offsetLeft + tooltip.caretX + 'px'
    el.style.top = chart.canvas.offsetTop + tooltip.caretY + 'px'
  }
}

function tooltipOpts(privacy) {
  return {
    enabled: false,
    external: makeExternalTooltip(privacy),
    callbacks: {
      label: ctx => ` ${ctx.dataset.label || ''}: $${ctx.parsed.y.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`,
    },
  }
}

function scaleOpts(privacy) {
  return {
    x: { grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#999', font: { size: 11 } } },
    y: {
      grid: { color: 'rgba(0,0,0,0.05)' },
      ticks: { color: '#999', font: { size: 11 }, callback: v => privacy ? '••••' : '$' + v.toLocaleString() },
    },
  }
}

export default function Dashboard() {
  const privacy = usePrivacy()
  const [period, setPeriod] = useState(() => {
    const p = getHashParams().get('period')
    return PERIODS.find(x => x.toLowerCase() === p?.toLowerCase()) || 'Monthly'
  })
  const [selectedMonth,   setSelectedMonth]   = useState(() => getHashParams().get('month')   || MONTHS[0].value)
  const [selectedYear,    setSelectedYear]    = useState(() => getHashParams().get('year')    || YEARS[0])
  const [selectedQuarter, setSelectedQuarter] = useState(() => getHashParams().get('quarter') || QUARTERS[0].value)
  const [selectedWeek,    setSelectedWeek]    = useState(() => getHashParams().get('week')    || WEEKS[0].value)
  const [allCategories, setAllCategories] = useState([])
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [visible, setVisible] = useState(new Set())

  useEffect(() => {
    api.getCategories().then(cats => {
      const top = cats.filter(c => c.parent_id == null)
      setAllCategories(top)
      setVisible(new Set(top.filter(c => !NON_SPENDING.has(c.name)).map(c => c.name)))
    })
  }, [])

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = { period: period.toLowerCase() }
      if (period === 'Monthly')    params.month   = selectedMonth
      if (period === 'Yearly')     params.year    = selectedYear
      if (period === 'Quarterly')  params.quarter = selectedQuarter
      if (period === 'Weekly')     params.week    = selectedWeek
      const res = await api.getDashboard(params)
      setData(res)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [period, selectedMonth, selectedYear, selectedQuarter, selectedWeek])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    const params = { period: period.toLowerCase() }
    if (period === 'Monthly')   params.month   = selectedMonth
    if (period === 'Yearly')    params.year    = selectedYear
    if (period === 'Quarterly') params.quarter = selectedQuarter
    if (period === 'Weekly')    params.week    = selectedWeek
    setHashParams(params)
  }, [period, selectedMonth, selectedYear, selectedQuarter, selectedWeek])

  const toggleCat = cat => setVisible(prev => {
    const next = new Set(prev)
    if (next.has(cat)) next.delete(cat)
    else next.add(cat)
    return next
  })

  const navigateToCat = (categoryId) => {
    const params = new URLSearchParams({ category_id: categoryId })
    if (period === 'Monthly') {
      params.set('time', 'month')
      params.set('month', selectedMonth)
    } else if (period === 'Yearly') {
      params.set('time', 'year')
      params.set('year', selectedYear)
    } else if (period === 'Weekly') {
      const [wy, wn] = selectedWeek.split('-')
      const jan1 = new Date(parseInt(wy), 0, 1)
      const jan1Weekday = (jan1.getDay() + 6) % 7
      const monday = new Date(jan1)
      monday.setDate(jan1.getDate() - jan1Weekday + parseInt(wn) * 7)
      params.set('time', 'week')
      params.set('week_start', monday.toISOString().slice(0, 10))
    } else if (period === 'Quarterly') {
      const [y, q] = selectedQuarter.split('-Q')
      const qNum = parseInt(q)
      const startMonth = (qNum - 1) * 3 + 1
      const endMonth = qNum * 3
      const endDay = new Date(parseInt(y), endMonth, 0).getDate()
      params.set('time', 'custom')
      params.set('date_from', `${y}-${String(startMonth).padStart(2, '0')}-01`)
      params.set('date_to', `${y}-${String(endMonth).padStart(2, '0')}-${endDay}`)
    } else {
      params.set('time', 'all')
    }
    history.pushState(null, '', '#transactions?' + params.toString())
    window.dispatchEvent(new HashChangeEvent('hashchange'))
  }

  const periodTotals = {}
  ;(data?.category_breakdown || []).forEach(c => { periodTotals[c.category] = c.total })

  const allCats = [
    ...allCategories.filter(c => !NON_SPENDING.has(c.name)),
    ...allCategories.filter(c =>  NON_SPENDING.has(c.name)),
  ].map(c => ({ category: c.name, category_id: c.id, total: periodTotals[c.name] || 0 }))

  const spendingCats    = allCats.filter(c => !NON_SPENDING.has(c.category))
  const nonSpendingCats = allCats.filter(c =>  NON_SPENDING.has(c.category))
  const breakdown = allCats.filter(c => visible.has(c.category)).sort((a, b) => b.total - a.total)

  const priorMap = {}
  ;(data?.prior_category_breakdown || []).forEach(c => { priorMap[c.category] = c.total })

  const rollingMap = {}
  ;(data?.rolling_avg_breakdown || []).forEach(c => { rollingMap[c.category] = c.avg_total })

  const overTime = pivotOverTime(data?.spending_over_time || [])

  const pieData = {
    labels: breakdown.map(c => c.category),
    datasets: [{
      data: breakdown.map(c => c.total),
      backgroundColor: breakdown.map(c => catColor(c.category)),
      borderWidth: 2,
      borderColor: '#fff',
    }],
  }

  const totalData = {
    labels: overTime.labels,
    datasets: [{
      label: 'Total',
      data: overTime.labels.map((_, i) =>
        overTime.datasets.filter(ds => visible.has(ds.label)).reduce((s, ds) => s + (ds.data[i] || 0), 0)
      ),
      borderColor: '#378ADD',
      borderWidth: 2.5,
      pointBackgroundColor: '#378ADD',
      pointRadius: 4,
      tension: 0.3,
    }],
  }

  const catChartData = {
    labels: overTime.labels,
    datasets: overTime.datasets
      .filter(ds => visible.has(ds.label))
      .map(ds => ({ ...ds, borderDash: catDash(ds.label) })),
  }

  const fraction = data?.period_fraction ?? 1
  const isPartial = fraction < 0.99

  const scalePrior = v => isPartial ? v * fraction : v

  const visibleTotal = breakdown.reduce((s, c) => s + c.total, 0)
  const priorVisibleTotal = breakdown.reduce((s, c) => s + (priorMap[c.category] || 0), 0)
  const priorVisibleBaseline = scalePrior(priorVisibleTotal)
  const totalPct = priorVisibleBaseline ? Math.round((visibleTotal - priorVisibleBaseline) / priorVisibleBaseline * 100) : null

  const periodLabel = period === 'Monthly'
    ? (MONTHS.find(m => m.value === selectedMonth)?.label || selectedMonth)
    : period === 'Yearly'
    ? selectedYear
    : period === 'Quarterly'
    ? (QUARTERS.find(q => q.value === selectedQuarter)?.label || selectedQuarter)
    : period === 'Weekly'
    ? (WEEKS.find(w => w.value === selectedWeek)?.label || selectedWeek)
    : `this ${PERIOD_WORD[period]}`

  return (
    <>
      {error && <div className="error-msg" style={{ marginBottom: '1rem' }}>{error}</div>}

      <div className="period-row">
        <span className="period-label">Period:</span>
        {PERIODS.map(p => (
          <button key={p} className={`pill${period === p ? ' active' : ''}`} onClick={() => setPeriod(p)}>{p}</button>
        ))}
        {period === 'Monthly' && (
          <select className="period-select" value={selectedMonth} onChange={e => setSelectedMonth(e.target.value)}>
            {MONTHS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
          </select>
        )}
        {period === 'Yearly' && (
          <select className="period-select" value={selectedYear} onChange={e => setSelectedYear(e.target.value)}>
            {YEARS.map(y => <option key={y} value={y}>{y}</option>)}
          </select>
        )}
        {period === 'Quarterly' && (
          <select className="period-select" value={selectedQuarter} onChange={e => setSelectedQuarter(e.target.value)}>
            {QUARTERS.map(q => <option key={q.value} value={q.value}>{q.label}</option>)}
          </select>
        )}
        {period === 'Weekly' && (
          <select className="period-select" value={selectedWeek} onChange={e => setSelectedWeek(e.target.value)}>
            {WEEKS.map(w => <option key={w.value} value={w.value}>{w.label}</option>)}
          </select>
        )}
      </div>

      <div className="legend-row">
        <span className="legend-label">Categories:</span>
        <span
          className="cat-pill"
          style={{ borderColor: '#ccc', color: '#555', cursor: 'pointer' }}
          onClick={() => {
            const allOn = spendingCats.every(c => visible.has(c.category))
            setVisible(prev => {
              const next = new Set(prev)
              if (allOn) spendingCats.forEach(c => next.delete(c.category))
              else spendingCats.forEach(c => next.add(c.category))
              return next
            })
          }}
        >
          {spendingCats.every(c => visible.has(c.category)) ? 'None' : 'All'}
        </span>
        {spendingCats.map(c => {
          const s = catPillStyle(c.category)
          const on = visible.has(c.category)
          return (
            <span key={c.category} className={`cat-pill${on ? '' : ' dimmed'}`}
              style={on ? { background: s.bg, color: s.color, borderColor: s.border } : {}}
              onClick={() => toggleCat(c.category)}
            >{c.category}</span>
          )
        })}
        {nonSpendingCats.length > 0 && (
          <>
            <span className="cat-pill-divider" />
            {nonSpendingCats.map(c => {
              const s = catPillStyle(c.category)
              const on = visible.has(c.category)
              return (
                <span key={c.category} className={`cat-pill${on ? '' : ' dimmed'}`}
                  style={on ? { background: s.bg, color: s.color, borderColor: s.border } : {}}
                  onClick={() => toggleCat(c.category)}
                >{c.category}</span>
              )
            })}
          </>
        )}
      </div>

      {loading && !data ? (
        <div className="empty-state">Loading...</div>
      ) : (
        <>
          <div className="grid-2">
            <div className="card" style={{ marginBottom: 0 }}>
              <div className="card-title">Spending breakdown — {periodLabel}</div>
              <div className="pie-layout" style={{ flex: 1 }}>
                <div style={{ position: 'relative', width: 130, height: 130, flexShrink: 0 }}>
                  <Doughnut
                    data={pieData}
                    options={{
                      responsive: true,
                      maintainAspectRatio: false,
                      plugins: {
                        legend: { display: false },
                        tooltip: {
                          enabled: false,
                          external: makeExternalTooltip(privacy),
                          callbacks: {
                            label: ctx => {
                              const t = ctx.dataset.data.reduce((a, b) => a + b, 0)
                              return ` ${ctx.label}: $${ctx.parsed.toLocaleString()} (${Math.round(ctx.parsed / t * 100)}%)`
                            },
                          },
                        },
                      },
                    }}
                  />
                </div>
                <div className="pie-legend">
                  {breakdown.map(c => (
                    <div key={c.category} className="pie-row-item">
                      <span className="swatch" style={{ background: catColor(c.category) }} />
                      <span className="pie-cat">{c.category}</span>
                      <span className="pie-amt">{fmt(c.total)}</span>
                      <span className="pie-pct">{visibleTotal ? Math.round(c.total / visibleTotal * 100) : 0}%</span>
                    </div>
                  ))}
                  {allCats.length > 0 && (
                    <div className="pie-row-item pie-total-row">
                      <span className="swatch" style={{ visibility: 'hidden' }} />
                      <span className="pie-cat" style={{ fontWeight: 500, color: '#1a1a1a' }}>Total</span>
                      <span className="pie-amt" style={{ fontWeight: 500 }}>{fmt(visibleTotal)}</span>
                      <span className="pie-pct" />
                    </div>
                  )}
                </div>
              </div>
            </div>

            <div className="card" style={{ marginBottom: 0 }}>
              <div className="card-title"><span style={{ textTransform: 'none' }}>{TREND_TAG[period]}</span> trend</div>
              <table className="trend-table">
                <thead>
                  <tr>
                    <th>Category</th>
                    <th>{periodLabel}</th>
                    <th>Prior {PERIOD_WORD[period]}</th>
                    <th>{isPartial ? 'Proj. delta' : 'Change'}</th>
                    <th>4-{PERIOD_WORD[period]} avg</th>
                    <th>{isPartial ? 'Proj. vs avg' : 'vs avg'}</th>
                  </tr>
                </thead>
                <tbody>
                  {breakdown.map(c => {
                    const prior = priorMap[c.category] || 0
                    const priorBaseline = scalePrior(prior)
                    const pct = priorBaseline ? Math.round((c.total - priorBaseline) / priorBaseline * 100) : null
                    const cls = pct == null ? 'flat' : pct > 0 ? 'up' : pct < 0 ? 'down' : 'flat'
                    const pctStr = pct == null ? (c.total > 0 ? 'new' : '—') : `${pct > 0 ? '+' : ''}${pct}%`
                    const avg = rollingMap[c.category] || 0
                    const avgBaseline = scalePrior(avg)
                    const vsAvgAmt = avgBaseline ? c.total - avgBaseline : null
                    const vsAvgPct = avgBaseline ? Math.round((c.total - avgBaseline) / avgBaseline * 100) : null
                    const vsAvgCls = vsAvgPct == null ? 'flat' : vsAvgPct > 0 ? 'up' : vsAvgPct < 0 ? 'down' : 'flat'
                    const vsAvgStr = vsAvgPct == null ? '—' : `${vsAvgAmt > 0 ? '+' : ''}${fmt(vsAvgAmt)} (${vsAvgPct > 0 ? '+' : ''}${vsAvgPct}%)`
                    return (
                      <tr key={c.category}>
                        <td><span className="cat-link" onClick={() => navigateToCat(c.category_id)}>{c.category}</span></td>
                        <td>{fmt(c.total)}</td>
                        <td className="prior">{prior ? fmt(prior) : '$0'}</td>
                        <td className={cls}>{pctStr}</td>
                        <td className="prior">{avg ? fmt(avg) : '—'}</td>
                        <td className={vsAvgCls}>{vsAvgStr}</td>
                      </tr>
                    )
                  })}
                  {(() => {
                    const visibleRollingTotal = breakdown.reduce((s, c) => s + (rollingMap[c.category] || 0), 0)
                    const rollingBaseline = scalePrior(visibleRollingTotal)
                    const vsAvgAmt = rollingBaseline ? visibleTotal - rollingBaseline : null
                    const vsAvgPct = rollingBaseline ? Math.round((visibleTotal - rollingBaseline) / rollingBaseline * 100) : null
                    const vsAvgCls = vsAvgPct == null ? 'flat' : vsAvgPct > 0 ? 'up' : vsAvgPct < 0 ? 'down' : 'flat'
                    const vsAvgStr = vsAvgPct == null ? '—' : `${vsAvgAmt > 0 ? '+' : ''}${fmt(vsAvgAmt)} (${vsAvgPct > 0 ? '+' : ''}${vsAvgPct}%)`
                    return (
                      <tr>
                        <td>Total</td>
                        <td>{fmt(visibleTotal)}</td>
                        <td className="prior">{fmt(priorVisibleTotal)}</td>
                        <td className={totalPct == null ? 'flat' : totalPct > 0 ? 'up' : totalPct < 0 ? 'down' : 'flat'}>
                          {totalPct != null ? `${totalPct > 0 ? '+' : ''}${totalPct}%` : '—'}
                        </td>
                        <td className="prior">{visibleRollingTotal ? fmt(visibleRollingTotal) : '—'}</td>
                        <td className={vsAvgCls}>{vsAvgStr}</td>
                      </tr>
                    )
                  })()}
                </tbody>
              </table>
            </div>
          </div>

          <div className="card">
            <div className="card-title">Total spending</div>
            <div style={{ position: 'relative', width: '100%', height: 100 }}>
              <Line
                data={totalData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false }, tooltip: tooltipOpts(privacy) },
                  scales: scaleOpts(privacy),
                }}
              />
            </div>
          </div>

          <div className="card">
            <div className="card-title">Spending by category</div>
            <div style={{ position: 'relative', width: '100%', height: 120 }}>
              <Line
                data={catChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false }, tooltip: tooltipOpts(privacy) },
                  scales: scaleOpts(privacy),
                }}
              />
            </div>
          </div>
        </>
      )}
    </>
  )
}
