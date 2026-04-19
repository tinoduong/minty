import { useState, useEffect } from 'react'
import { api } from '../api'
import { recentMonths } from '../utils'

const MONTHS = recentMonths(18)

const BADGE_CLASS = {
  trend_up:     'b-up',
  trend_down:   'b-down',
  anomaly:      'b-warn',
  subscription: 'b-warn',
  data_quality: 'b-info',
}

const SECTION_ORDER = ['trend_up', 'trend_down', 'anomaly', 'subscription', 'data_quality']
const SECTION_LABELS = {
  trend_up:     'Trends',
  trend_down:   'Trends',
  anomaly:      'Anomalies',
  subscription: 'Subscriptions & renewals',
  data_quality: 'Data quality',
}

export default function Insights() {
  const [month, setMonth]         = useState(MONTHS[0].value)
  const [record, setRecord]       = useState(null)
  const [dismissed, setDismissed] = useState(new Set())
  const [loading, setLoading]     = useState(true)
  const [generating, setGenerating] = useState(false)
  const [error, setError]         = useState(null)

  const load = async (m) => {
    setLoading(true)
    setError(null)
    setDismissed(new Set())
    try {
      const res = await api.getInsights({ month: m })
      setRecord(res.length ? res[0] : null)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load(month) }, [month])

  const generate = async () => {
    setGenerating(true)
    setError(null)
    try {
      await api.generateInsights(month)
      await load(month)
    } catch (e) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const dismiss = async (insightIdx) => {
    setDismissed(prev => new Set([...prev, insightIdx]))
    if (record) {
      try { await api.dismissInsight(record.id) } catch {}
    }
  }

  const insight = record?.insight_json
  const insights = insight?.insights || []

  // Group by type for section headers, preserving order
  const sections = []
  const seen = new Set()
  SECTION_ORDER.forEach(type => {
    const group = insights.filter((ins, i) => ins.type === type && !dismissed.has(i))
    if (group.length && !seen.has(SECTION_LABELS[type])) {
      sections.push({ label: SECTION_LABELS[type], items: group, indices: insights.reduce((acc, ins, i) => ins.type === type ? [...acc, i] : acc, []) })
      seen.add(SECTION_LABELS[type])
    }
  })

  const genAt = record?.generated_at
    ? new Date(record.generated_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
    : null

  return (
    <>
      <div className="header-row">
        <div className="page-title">
          Insights — {MONTHS.find(m2 => m2.value === month)?.label || month}
        </div>
        <select value={month} onChange={e => setMonth(e.target.value)}>
          {MONTHS.map(m2 => <option key={m2.value} value={m2.value}>{m2.label}</option>)}
        </select>
        <button className="btn btn-primary" onClick={generate} disabled={generating || loading}>
          {generating ? 'Generating...' : 'Regenerate'}
        </button>
      </div>

      {genAt && (
        <div className="page-meta">Generated {genAt}</div>
      )}

      {generating && (
        <div className="generating">
          <div className="spinner" />
          Analyzing transactions...
        </div>
      )}

      {error && <div className="error-msg">{error}</div>}

      {loading ? (
        <div className="empty-state">Loading...</div>
      ) : !record ? (
        <div className="empty-state">
          No insights for this month yet.
          <br />
          <button className="btn btn-primary" style={{ marginTop: 12 }} onClick={generate}>
            Generate insights
          </button>
        </div>
      ) : (
        <>
          {insight?.summary && (
            <div className="summary-card">{insight.summary}</div>
          )}

          {sections.map(section => (
            <div key={section.label}>
              <div className="section-label">{section.label}</div>
              {section.items.map((ins, i) => {
                const origIdx = section.indices[i]
                if (dismissed.has(origIdx)) return null
                return (
                  <div key={origIdx} className={`insight-card ${ins.type}`}>
                    <div className="insight-header">
                      <div className="insight-title">{ins.title}</div>
                      {ins.badge && (
                        <span className={`badge ${BADGE_CLASS[ins.type] || 'b-neutral'}`}>
                          {ins.badge}
                        </span>
                      )}
                    </div>
                    <div className="insight-body">{ins.body}</div>
                    {ins.data_points && Object.keys(ins.data_points).length > 0 && (
                      <div className="insight-data">
                        {Object.entries(ins.data_points).map(([label, val]) => (
                          <div key={label} className="data-point">
                            <div className="data-label">{label}</div>
                            <div className="data-value">{val}</div>
                          </div>
                        ))}
                      </div>
                    )}
                    <div className="insight-actions">
                      <button className="btn" onClick={() => dismiss(origIdx)}>Dismiss</button>
                    </div>
                  </div>
                )
              })}
            </div>
          ))}

          {insights.length > 0 && insights.every((_, i) => dismissed.has(i)) && (
            <div className="empty-state">All insights dismissed.</div>
          )}
        </>
      )}
    </>
  )
}
