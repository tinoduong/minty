import { useState, useEffect, useCallback } from 'react'
import { Doughnut, Line } from 'react-chartjs-2'
import { api } from '../api'
import { fmt, catColor, catDash, catPillStyle, pivotOverTime, getHashParams, setHashParams } from '../utils'
import { usePrivacy } from '../PrivacyContext'

const PERIODS = ['Weekly', 'Monthly', 'Quarterly', 'Yearly']
const PERIOD_WORD = { Weekly: 'week', Monthly: 'month', Quarterly: 'quarter', Yearly: 'year' }
const TREND_TAG  = { Weekly: 'WoW', Monthly: 'MoM', Quarterly: 'QoQ', Yearly: 'YoY' }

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
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [visible, setVisible] = useState(new Set())

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = { period: period.toLowerCase() }
      const res = await api.getDashboard(params)
      setData(res)
      if (visible.size === 0 && res.category_breakdown.length) {
        setVisible(new Set(res.category_breakdown.map(c => c.category)))
      }
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [period])

  useEffect(() => { load() }, [load])

  useEffect(() => { setHashParams({ period: period.toLowerCase() }) }, [period])

  const toggleCat = cat => setVisible(prev => {
    const next = new Set(prev)
    if (next.has(cat)) next.delete(cat)
    else next.add(cat)
    return next
  })

  const allCats = data?.category_breakdown || []
  const breakdown = allCats.filter(c => visible.has(c.category))

  const priorMap = {}
  ;(data?.prior_category_breakdown || []).forEach(c => { priorMap[c.category] = c.total })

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
    datasets: overTime.datasets.map(ds => ({
      ...ds,
      borderDash: catDash(ds.label),
      hidden: !visible.has(ds.label),
    })),
  }

  const fullTotal = allCats.reduce((s, c) => s + c.total, 0)
  const visibleTotal = breakdown.reduce((s, c) => s + c.total, 0)
  const priorVisibleTotal = breakdown.reduce((s, c) => s + (priorMap[c.category] || 0), 0)
  const totalPct = priorVisibleTotal ? Math.round((visibleTotal - priorVisibleTotal) / priorVisibleTotal * 100) : null

  const periodLabel = `this ${PERIOD_WORD[period]}`

  return (
    <>
      {error && <div className="error-msg" style={{ marginBottom: '1rem' }}>{error}</div>}

      <div className="period-row">
        <span className="period-label">Period:</span>
        {PERIODS.map(p => (
          <button key={p} className={`pill${period === p ? ' active' : ''}`} onClick={() => setPeriod(p)}>{p}</button>
        ))}
      </div>

      <div className="legend-row">
        <span className="legend-label">Categories:</span>
        <span
          className="cat-pill"
          style={{ borderColor: '#ccc', color: '#555', cursor: 'pointer' }}
          onClick={() => {
            const allOn = allCats.every(c => visible.has(c.category))
            setVisible(allOn ? new Set() : new Set(allCats.map(c => c.category)))
          }}
        >
          {allCats.every(c => visible.has(c.category)) ? 'None' : 'All'}
        </span>
        {allCats.map(c => {
          const s = catPillStyle(c.category)
          const on = visible.has(c.category)
          return (
            <span
              key={c.category}
              className={`cat-pill${on ? '' : ' dimmed'}`}
              style={on ? { background: s.bg, color: s.color, borderColor: s.border } : {}}
              onClick={() => toggleCat(c.category)}
            >
              {c.category}
            </span>
          )
        })}
      </div>

      {loading ? (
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
                  {allCats.map(c => (
                    <div key={c.category} className="pie-row-item" style={{ opacity: visible.has(c.category) ? 1 : 0.35 }}>
                      <span className="swatch" style={{ background: catColor(c.category) }} />
                      <span className="pie-cat">{c.category}</span>
                      <span className="pie-amt">{fmt(c.total)}</span>
                      <span className="pie-pct">{fullTotal ? Math.round(c.total / fullTotal * 100) : 0}%</span>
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
                    <th>This {PERIOD_WORD[period]}</th>
                    <th>Last {PERIOD_WORD[period]}</th>
                    <th>Change</th>
                  </tr>
                </thead>
                <tbody>
                  {breakdown.map(c => {
                    const prior = priorMap[c.category] || 0
                    const pct = prior ? Math.round((c.total - prior) / prior * 100) : null
                    const cls = pct == null ? 'flat' : pct > 2 ? 'up' : pct < -2 ? 'down' : 'flat'
                    const pctStr = pct == null ? (c.total > 0 ? 'new' : '—') : `${pct > 0 ? '+' : ''}${pct}%`
                    return (
                      <tr key={c.category}>
                        <td>{c.category}</td>
                        <td>{fmt(c.total)}</td>
                        <td className="prior">{prior ? fmt(prior) : '$0'}</td>
                        <td className={cls}>{pctStr}</td>
                      </tr>
                    )
                  })}
                  <tr>
                    <td>Total</td>
                    <td>{fmt(visibleTotal)}</td>
                    <td className="prior">{fmt(priorVisibleTotal)}</td>
                    <td className={totalPct == null ? 'flat' : totalPct > 2 ? 'up' : totalPct < -2 ? 'down' : 'flat'}>
                      {totalPct != null ? `${totalPct > 0 ? '+' : ''}${totalPct}%` : '—'}
                    </td>
                  </tr>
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
                  plugins: { legend: { display: false } },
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
                  plugins: { legend: { display: false } },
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
