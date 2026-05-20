const CAT_PILL = {
  Groceries:     { bg: '#e6f0fb', color: '#1a4a7a', border: '#85b7eb' },
  Dining:        { bg: '#fbeae3', color: '#7a2a10', border: '#c05030' },
  Shopping:      { bg: '#fef3e0', color: '#7a4a05', border: '#c08020' },
  Home:          { bg: '#e1f5ee', color: '#085041', border: '#5dcaa5' },
  Auto:          { bg: '#eeecfb', color: '#3c3489', border: '#9f99e0' },
  Health:        { bg: '#fbeaf0', color: '#72243e', border: '#d4537e' },
  Entertainment: { bg: '#f0f0ee', color: '#4a4a48', border: '#aaa' },
  Travel:        { bg: '#e3eef8', color: '#1a4070', border: '#7baad5' },
  Services:      { bg: '#f5f2d5', color: '#5a4a05', border: '#b5a642' },
  Uncategorized: { bg: '#f0f0ee', color: '#666',    border: '#ccc' },
}

export function catPillStyle(name) {
  return CAT_PILL[name] || { bg: '#f0f0ee', color: '#666', border: '#ccc' }
}

export const CAT_COLORS = {
  Groceries:     { line: '#378ADD', dash: [] },
  Dining:        { line: '#D85A30', dash: [5, 3] },
  Shopping:      { line: '#EF9F27', dash: [2, 2] },
  Home:          { line: '#1D9E75', dash: [8, 3] },
  Auto:          { line: '#7F77DD', dash: [4, 4] },
  Health:        { line: '#D4537E', dash: [6, 2, 2, 2] },
  Entertainment: { line: '#888780', dash: [3, 3] },
  Travel:        { line: '#5B9BD5', dash: [10, 3] },
  Services:      { line: '#B5A642', dash: [7, 2] },
  Uncategorized: { line: '#C0C0C0', dash: [2, 4] },
}

export function catColor(name) {
  return CAT_COLORS[name]?.line || '#999'
}

export function catDash(name) {
  return CAT_COLORS[name]?.dash || []
}

export function fmt(amount) {
  return '$' + Number(amount || 0).toLocaleString('en-US', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}

export function fmtDate(dateStr) {
  if (!dateStr) return ''
  const d = new Date(dateStr + 'T00:00:00')
  return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })
}

export function recentMonths(count = 18) {
  const months = []
  const now = new Date()
  for (let i = 0; i < count; i++) {
    const d = new Date(now.getFullYear(), now.getMonth() - i, 1)
    const label = d.toLocaleDateString('en-US', { month: 'short', year: 'numeric' })
    const value = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}`
    months.push({ value, label })
  }
  return months
}

export function pivotOverTime(rows) {
  const labels = [...new Set(rows.map(r => r.period_bucket))].sort()
  const catNames = [...new Set(rows.map(r => r.category))]
  const lookup = {}
  rows.forEach(r => { lookup[`${r.period_bucket}|${r.category}`] = r.total })
  return {
    labels,
    catNames,
    datasets: catNames.map(cat => ({
      label: cat,
      data: labels.map(l => lookup[`${l}|${cat}`] || 0),
      borderColor: catColor(cat),
      borderDash: catDash(cat),
      borderWidth: 2,
      pointBackgroundColor: catColor(cat),
      pointRadius: 3,
      tension: 0.3,
    })),
  }
}

export function fmtISO(date) {
  return date.toISOString().slice(0, 10)
}

export function getMonWeekStart(date = new Date()) {
  const d = new Date(date)
  const day = d.getDay()
  d.setDate(d.getDate() - (day === 0 ? 6 : day - 1))
  d.setHours(0, 0, 0, 0)
  return d
}

export function recentWeeks(count = 12) {
  const weeks = []
  const today = new Date()
  const day = today.getDay()
  const monday = new Date(today)
  monday.setDate(today.getDate() - (day === 0 ? 6 : day - 1))
  monday.setHours(0, 0, 0, 0)
  for (let i = 0; i < count; i++) {
    const mon = new Date(monday)
    mon.setDate(monday.getDate() - i * 7)
    const jan1 = new Date(mon.getFullYear(), 0, 1)
    const jan1Weekday = (jan1.getDay() + 6) % 7
    const dayOfYear = Math.floor((mon - jan1) / 86400000)
    const weekNum = Math.floor((dayOfYear + jan1Weekday) / 7)
    const value = `${mon.getFullYear()}-${String(weekNum).padStart(2, '0')}`
    const sun = new Date(mon)
    sun.setDate(mon.getDate() + 6)
    const sunLabel = sun.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })
    weeks.push({ value, label: `W${weekNum} ${mon.getFullYear()}` })
  }
  return weeks
}

export function recentYears(count = 5) {
  const y = new Date().getFullYear()
  return Array.from({ length: count }, (_, i) => String(y - i))
}

export function recentQuarters(count = 8) {
  const now = new Date()
  let year = now.getFullYear()
  let q = Math.floor(now.getMonth() / 3) + 1
  return Array.from({ length: count }, () => {
    const entry = { value: `${year}-Q${q}`, label: `Q${q} ${year}` }
    if (--q === 0) { q = 4; year-- }
    return entry
  })
}

export function getHashParams() {
  const search = window.location.hash.split('?')[1] || ''
  return new URLSearchParams(search)
}

export function setHashParams(params) {
  const tab = window.location.hash.split('?')[0] || '#dashboard'
  const search = new URLSearchParams(params).toString()
  history.replaceState(null, '', tab + (search ? '?' + search : ''))
}

export const FILE_TYPES = [
  { value: 'chase_cc',      label: 'Chase CC' },
  { value: 'bofa_cc',       label: 'BofA CC' },
  { value: 'bank_checking', label: 'BofA Checking' },
  { value: 'bank_savings',  label: 'BofA Savings' },
]

export function acctTypeClass(type) {
  if (type === 'credit') return 't-cc'
  if (type === 'amazon')  return 't-amz'
  return 't-bank'
}
