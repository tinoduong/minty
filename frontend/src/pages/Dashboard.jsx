import { useState, useEffect, useCallback } from 'react'
import { Doughnut, Line } from 'react-chartjs-2'
import { api } from '../api'
import { fmt, catColor, catDash, recentMonths, pivotOverTime } from '../utils'

const PERIODS = ['Monthly', 'Weekly', 'Quarterly', 'Yearly']
const SCALE_OPTS = {
  x: { grid: { color: 'rgba(0,0,0,0.05)' }, ticks: { color: '#999', font: { size: 11 } } },
  y: {
    grid: { color: 'rgba(0,0,0,0.05)' },
    ticks: { color: '#999', font: { size: 11 }, callback: v => '$' + v.toLocaleString() },
  },
}

export default function Dashboard() {
  const MONTHS = recentMonths(18)
  const [period, setPeriod] = useState('Monthly')
  const [month, setMonth] = useState(MONTHS[0].value)
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [visible, setVisible] = useState(new Set())

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = { period: period.toLowerCase() }
      if (period === 'Monthly') params.month = month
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
  }, [period, month])

  useEffect(() => { load() }, [load])

  const toggleCat = (cat) => {
    setVisible(prev => {
      const next = new Set(prev)
      if (next.has(cat)) {
        if (next.size === 1) return prev
        next.delete(cat)
      } else {
        next.add(cat)
      }
      return next
    })
  }

  const metrics = data?.metrics || {}
  const breakdown = (data?.category_breakdown || []).filter(c => visible.has(c.category))
  const allCats = data?.category_breakdown || []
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
        overTime.datasets
          .filter(ds => visible.has(ds.label))
          .reduce((sum, ds) => sum + (ds.data[i] || 0), 0)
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

  const pieTotal = breakdown.reduce((s, c) => s + c.total, 0)
  const txTotal = allCats.reduce((s, c) => s + c.count, 0)

  const pct = metrics.pct_change
  const pctLabel = pct != null
    ? `${pct > 0 ? '+' : ''}${pct}% vs last period`
    : 'no prior data'

  return (
    <>
      <div className="metrics">
        <div className="metric">
          <div className="metric-label">Total spent</div>
          <div className="metric-value">{fmt(metrics.total_spent)}</div>
          <div className={`metric-sub${pct > 0 ? ' up' : pct < 0 ? ' down' : ''}`}>{pctLabel}</div>
        </div>
        <div className="metric">
          <div className="metric-label">Largest category</div>
          <div className="metric-value">{metrics.largest_category?.name || '—'}</div>
          <div className="metric-sub">{metrics.largest_category ? fmt(metrics.largest_category.total) : ''}</div>
        </div>
        <div className="metric">
          <div className="metric-label">Transactions</div>
          <div className="metric-value">{txTotal.toLocaleString()}</div>
          <div className="metric-sub">this period</div>
        </div>
        <div className="metric">
          <div className="metric-label">Uncategorized</div>
          <div className="metric-value">{metrics.uncategorized_count ?? '—'}</div>
          {metrics.uncategorized_count > 0 && <div className="metric-sub up">needs review</div>}
        </div>
      </div>

      <div className="card">
        {error && <div className="error-msg">{error}</div>}

        <div className="filter-row">
          <span style={{ fontSize: 12, color: '#888' }}>Period:</span>
          {PERIODS.map(p => (
            <button key={p} className={`pill${period === p ? ' active' : ''}`} onClick={() => setPeriod(p)}>
              {p}
            </button>
          ))}
          {period === 'Monthly' && (
            <select value={month} onChange={e => setMonth(e.target.value)} style={{ marginLeft: 8 }}>
              {MONTHS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
            </select>
          )}
        </div>

        {loading ? (
          <div className="empty-state">Loading...</div>
        ) : (
          <>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
              {/* Left half — pie + legend */}
              <div>
                <div className="chart-label">Spending breakdown</div>
                <div style={{ display: 'flex', gap: '100px', alignItems: 'center', justifyContent: 'center' }}>
                  <div style={{ position: 'relative', flexShrink: 0, width: 180, height: 180, marginLeft: 50 }}>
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
                  <div style={{ flex: 1, minWidth: 0 }}>
                    {allCats.map(c => {
                      const isVisible = visible.has(c.category)
                      return (
                        <div
                          key={c.category}
                          className="pie-legend-item"
                          onClick={() => toggleCat(c.category)}
                          style={{ cursor: 'pointer', opacity: isVisible ? 1 : 0.35 }}
                        >
                          <span className="pie-swatch" style={{ background: catColor(c.category) }} />
                          <span style={{ flex: 1, minWidth: 0, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{c.category}</span>
                          <span style={{ fontSize: 11, fontWeight: 500, color: '#1a1a1a', marginLeft: 6, whiteSpace: 'nowrap' }}>{fmt(c.total)}</span>
                          <span className="pie-pct" style={{ marginLeft: 4, whiteSpace: 'nowrap' }}>{pieTotal ? Math.round(c.total / pieTotal * 100) : 0}%</span>
                        </div>
                      )
                    })}
                  </div>
                </div>
              </div>

              {/* Right half — reserved for future graph */}
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', background: '#f5f5f3', borderRadius: 8, minHeight: 140 }}>
                <span style={{ fontSize: 12, color: '#ccc' }}>Coming soon</span>
              </div>
            </div>

            <hr className="divider" />

            <div className="chart-label">Total spending</div>
            <div style={{ position: 'relative', width: '100%', height: 180, marginBottom: '1rem' }}>
              <Line
                data={totalData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: SCALE_OPTS,
                }}
              />
            </div>

            <hr className="divider" />

            <div className="chart-label">Spending by category</div>
            <div style={{ position: 'relative', width: '100%', height: 220 }}>
              <Line
                data={catChartData}
                options={{
                  responsive: true,
                  maintainAspectRatio: false,
                  plugins: { legend: { display: false } },
                  scales: SCALE_OPTS,
                }}
              />
            </div>
          </>
        )}
      </div>
    </>
  )
}
