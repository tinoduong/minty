import { useState, useEffect, useCallback } from 'react'
import { api } from '../api'
import { fmt, fmtDate, recentMonths, recentYears, fmtISO, getMonWeekStart, getHashParams, setHashParams } from '../utils'

const MONTHS = recentMonths(24)
const YEARS = recentYears(6)
const PAGE_SIZES = [25, 50, 100]
const TIME_MODES = ['All', 'Week', 'Month', 'Year', 'Custom']

function initWeekStart() {
  const ws = getHashParams().get('week_start')
  return ws ? new Date(ws + 'T00:00:00') : getMonWeekStart()
}

function weekEnd(start) {
  const d = new Date(start)
  d.setDate(d.getDate() + 6)
  return d
}

function fmtWeekRange(start) {
  const end = weekEnd(start)
  const opts = { month: 'short', day: 'numeric' }
  const s = start.toLocaleDateString('en-US', opts)
  const e = end.toLocaleDateString('en-US', { ...opts, year: 'numeric' })
  return `${s} – ${e}`
}

export default function Transactions() {
  const hp = getHashParams()
  const [search, setSearch]         = useState(() => hp.get('search') || '')
  const [accountId, setAccountId]   = useState(() => hp.get('account_id') || '')
  const [categoryId, setCategoryId] = useState(() => hp.get('category_id') || '')
  const [timeMode, setTimeMode]     = useState(() => TIME_MODES.find(m => m.toLowerCase() === hp.get('time')) || 'All')
  const [weekStart, setWeekStart]   = useState(initWeekStart)
  const [month, setMonth]           = useState(() => hp.get('month') || MONTHS[0].value)
  const [year, setYear]             = useState(() => hp.get('year') || YEARS[0])
  const [dateFrom, setDateFrom]     = useState(() => hp.get('date_from') || '')
  const [dateTo, setDateTo]         = useState(() => hp.get('date_to') || '')
  const [sortBy, setSortBy]         = useState(() => hp.get('sort_by') || 'date')
  const [sortDir, setSortDir]       = useState(() => hp.get('sort_dir') || 'desc')
  const [page, setPage]             = useState(() => parseInt(hp.get('page') || '1'))
  const [pageSize, setPageSize]     = useState(() => parseInt(hp.get('page_size') || '50'))

  const [data, setData]             = useState({ total: 0, total_amount: 0, transactions: [] })
  const [accounts, setAccounts]     = useState([])
  const [categories, setCategories] = useState([])
  const [editId, setEditId]         = useState(null)
  const [editCat, setEditCat]       = useState('')
  const [loading, setLoading]       = useState(true)
  const [error, setError]           = useState(null)
  const [saving, setSaving]         = useState(false)
  const [ruleConfirm, setRuleConfirm] = useState(null)
  const [showCreate, setShowCreate] = useState(false)
  const [createForm, setCreateForm] = useState({ date: '', merchant_raw: '', amount: '', direction: 'debit', account_id: '', category_id: '', notes: '' })
  const [createError, setCreateError] = useState(null)

  const resetPage = (setter) => (val) => { setter(val); setPage(1) }

  useEffect(() => {
    Promise.all([api.getAccounts(), api.getCategories()]).then(([accts, cats]) => {
      setAccounts(accts)
      setCategories(cats.filter(c => !c.parent_id))
    })
  }, [])

  function getDateRange() {
    if (timeMode === 'Week') {
      return { date_from: fmtISO(weekStart), date_to: fmtISO(weekEnd(weekStart)) }
    }
    if (timeMode === 'Month') {
      const [y, m] = month.split('-')
      const last = new Date(parseInt(y), parseInt(m), 0)
      return { date_from: `${y}-${m}-01`, date_to: fmtISO(last) }
    }
    if (timeMode === 'Year') {
      return { date_from: `${year}-01-01`, date_to: `${year}-12-31` }
    }
    if (timeMode === 'Custom') {
      const r = {}
      if (dateFrom) r.date_from = dateFrom
      if (dateTo)   r.date_to   = dateTo
      return r
    }
    return {}
  }

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const range = getDateRange()
      const res = await api.getTransactions({
        search, account_id: accountId, category_id: categoryId,
        ...range,
        sort_by: sortBy, sort_dir: sortDir,
        limit: pageSize, offset: (page - 1) * pageSize,
      })
      setData(res)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [search, accountId, categoryId, timeMode, weekStart, month, year, dateFrom, dateTo, sortBy, sortDir, page, pageSize])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    const p = {}
    if (search)           p.search      = search
    if (accountId)        p.account_id  = accountId
    if (categoryId)       p.category_id = categoryId
    if (timeMode !== 'All') p.time      = timeMode.toLowerCase()
    if (timeMode === 'Week')   p.week_start = fmtISO(weekStart)
    if (timeMode === 'Month')  p.month      = month
    if (timeMode === 'Year')   p.year       = year
    if (timeMode === 'Custom' && dateFrom) p.date_from = dateFrom
    if (timeMode === 'Custom' && dateTo)   p.date_to   = dateTo
    if (sortBy !== 'date')  p.sort_by  = sortBy
    if (sortDir !== 'desc') p.sort_dir = sortDir
    if (page > 1)           p.page     = page
    if (pageSize !== 50)    p.page_size = pageSize
    setHashParams(p)
  }, [search, accountId, categoryId, timeMode, weekStart, month, year, dateFrom, dateTo, sortBy, sortDir, page, pageSize])

  const openEdit = (tx) => { setEditId(tx.id); setEditCat(String(tx.category_id || '')) }

  const saveOne = async (tx) => {
    setSaving(true)
    try {
      await api.patchTransaction(tx.id, { category_id: parseInt(editCat) })
      setEditId(null); load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const openCreate = () => {
    setCreateForm({ date: '', merchant_raw: '', amount: '', direction: 'debit', account_id: accounts[0]?.id || '', category_id: '', notes: '' })
    setCreateError(null)
    setShowCreate(true)
  }

  const submitCreate = async (e) => {
    e.preventDefault()
    setSaving(true)
    setCreateError(null)
    try {
      await api.createTransaction({
        ...createForm,
        amount: parseFloat(createForm.amount),
        account_id: parseInt(createForm.account_id),
        category_id: createForm.category_id ? parseInt(createForm.category_id) : null,
        notes: createForm.notes || null,
      })
      setShowCreate(false)
      load()
    } catch (e) {
      setCreateError(e.message)
    } finally {
      setSaving(false)
    }
  }

  const saveRule = async (tx) => {
    setSaving(true)
    try {
      await api.updateRule({ merchant_pattern: tx.merchant_raw, category_id: parseInt(editCat) })
      setEditId(null); setRuleConfirm(null); load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const uncategorizedCount = data.transactions.filter(t => t.category === 'Uncategorized').length
  const totalPages = Math.ceil(data.total / pageSize)

  const handleSort = (col) => {
    if (sortBy === col) { setSortDir(d => d === 'asc' ? 'desc' : 'asc'); }
    else { setSortBy(col); setSortDir(col === 'amount' ? 'desc' : 'asc'); }
    setPage(1)
  }
  const sortIcon = (col) => sortBy === col ? (sortDir === 'asc' ? ' ↑' : ' ↓') : ''

  return (
    <>
      {showCreate && (
        <div className="modal-overlay" onClick={() => setShowCreate(false)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-title">Add transaction</div>
            <form onSubmit={submitCreate} style={{ display: 'flex', flexDirection: 'column', gap: 10, marginTop: 12 }}>
              <label style={{ fontSize: 12, color: '#aaa' }}>Date
                <input type="date" required value={createForm.date}
                  onChange={e => setCreateForm(f => ({ ...f, date: e.target.value }))}
                  style={{ display: 'block', width: '100%', marginTop: 4 }} />
              </label>
              <label style={{ fontSize: 12, color: '#aaa' }}>Merchant
                <input type="text" required placeholder="Merchant name" value={createForm.merchant_raw}
                  onChange={e => setCreateForm(f => ({ ...f, merchant_raw: e.target.value }))}
                  style={{ display: 'block', width: '100%', marginTop: 4 }} />
              </label>
              <div style={{ display: 'flex', gap: 8 }}>
                <label style={{ fontSize: 12, color: '#aaa', flex: 1 }}>Amount
                  <input type="number" required min="0" step="0.01" placeholder="0.00" value={createForm.amount}
                    onChange={e => setCreateForm(f => ({ ...f, amount: e.target.value }))}
                    style={{ display: 'block', width: '100%', marginTop: 4 }} />
                </label>
                <label style={{ fontSize: 12, color: '#aaa', flex: 1 }}>Direction
                  <select value={createForm.direction}
                    onChange={e => setCreateForm(f => ({ ...f, direction: e.target.value }))}
                    style={{ display: 'block', width: '100%', marginTop: 4 }}>
                    <option value="debit">Debit</option>
                    <option value="credit">Credit</option>
                  </select>
                </label>
              </div>
              <label style={{ fontSize: 12, color: '#aaa' }}>Account
                <select required value={createForm.account_id}
                  onChange={e => setCreateForm(f => ({ ...f, account_id: e.target.value }))}
                  style={{ display: 'block', width: '100%', marginTop: 4 }}>
                  <option value="">Select account...</option>
                  {accounts.map(a => (
                    <option key={a.id} value={a.id}>{a.nickname}{a.last4 && a.last4 !== '0000' ? ` ···${a.last4}` : ''}</option>
                  ))}
                </select>
              </label>
              <label style={{ fontSize: 12, color: '#aaa' }}>Category (optional)
                <select value={createForm.category_id}
                  onChange={e => setCreateForm(f => ({ ...f, category_id: e.target.value }))}
                  style={{ display: 'block', width: '100%', marginTop: 4 }}>
                  <option value="">Uncategorized</option>
                  {categories.map(c => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </label>
              <label style={{ fontSize: 12, color: '#aaa' }}>Notes (optional)
                <input type="text" placeholder="Notes" value={createForm.notes}
                  onChange={e => setCreateForm(f => ({ ...f, notes: e.target.value }))}
                  style={{ display: 'block', width: '100%', marginTop: 4 }} />
              </label>
              {createError && <div className="error-msg">{createError}</div>}
              <div className="modal-actions" style={{ marginTop: 4 }}>
                <button type="button" className="btn" onClick={() => setShowCreate(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? 'Saving...' : 'Add transaction'}</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {ruleConfirm && (
        <div className="modal-overlay" onClick={() => setRuleConfirm(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-title">Update rule for all "{ruleConfirm.merchant_raw}"?</div>
            <div className="modal-sub">This will retroactively re-categorize all matching non-overridden transactions.</div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setRuleConfirm(null)}>Cancel</button>
              <button className="btn btn-rule" onClick={() => saveRule(ruleConfirm)} disabled={saving}>
                {saving ? 'Saving...' : 'Update rule'}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="card" style={{ padding: 0 }}>

        {/* ── Filter section ── */}
        <div className="tx-filters">
          <div className="filter-row" style={{ marginBottom: 8 }}>
            <div className="search-wrap">
              <input
                type="text"
                className="search-input"
                placeholder="Search merchant or category..."
                value={search}
                onChange={e => resetPage(setSearch)(e.target.value)}
              />
              {search && (
                <button className="search-clear" onClick={() => resetPage(setSearch)('')}>✕</button>
              )}
            </div>
            <select value={accountId} onChange={e => resetPage(setAccountId)(e.target.value)}>
              <option value="">All accounts</option>
              {accounts.map(a => (
                <option key={a.id} value={a.id}>{a.nickname}{a.last4 && a.last4 !== '0000' ? ` ···${a.last4}` : ''}</option>
              ))}
            </select>
            <select value={categoryId} onChange={e => resetPage(setCategoryId)(e.target.value)}>
              <option value="">All categories</option>
              {categories.map(c => (
                <option key={c.id} value={c.id}>{c.name}</option>
              ))}
            </select>
          </div>

          <div className="filter-row" style={{ marginBottom: 0 }}>
            <span style={{ fontSize: 12, color: '#888' }}>Time:</span>
            {TIME_MODES.map(m => (
              <button key={m} className={`pill${timeMode === m ? ' active' : ''}`}
                onClick={() => { setTimeMode(m); setPage(1) }}>{m}</button>
            ))}
            {timeMode === 'Week' && (
              <div className="week-nav">
                <button className="btn" onClick={() => { const d = new Date(weekStart); d.setDate(d.getDate() - 7); setWeekStart(d); setPage(1) }}>←</button>
                <span className="week-label">{fmtWeekRange(weekStart)}</span>
                <button className="btn" onClick={() => { const d = new Date(weekStart); d.setDate(d.getDate() + 7); setWeekStart(d); setPage(1) }}>→</button>
              </div>
            )}
            {timeMode === 'Month' && (
              <select value={month} onChange={e => resetPage(setMonth)(e.target.value)}>
                {MONTHS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
              </select>
            )}
            {timeMode === 'Year' && (
              <select value={year} onChange={e => resetPage(setYear)(e.target.value)}>
                {YEARS.map(y => <option key={y} value={y}>{y}</option>)}
              </select>
            )}
            {timeMode === 'Custom' && (
              <>
                <input type="date" value={dateFrom} onChange={e => resetPage(setDateFrom)(e.target.value)} style={{ fontSize: 12 }} />
                <span style={{ fontSize: 12, color: '#888' }}>to</span>
                <input type="date" value={dateTo} onChange={e => resetPage(setDateTo)(e.target.value)} style={{ fontSize: 12 }} />
              </>
            )}
          </div>
        </div>

        {/* ── Toolbar: summary + pagination ── */}
        <div className="tx-toolbar">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <button className="btn btn-primary" onClick={openCreate}>+ Add transaction</button>
          </div>
          <div className="tx-summary">
            <span className="summary-pill"><strong>{data.total.toLocaleString()}</strong> transactions</span>
            <span className="summary-pill"><strong>{fmt(data.total_amount || 0)}</strong> total</span>
            {uncategorizedCount > 0 && (
              <span className="summary-pill"><strong>{uncategorizedCount}</strong> uncategorized</span>
            )}
          </div>
          <div className="tx-pager">
            <div className="page-size-toggle">
              {PAGE_SIZES.map(s => (
                <button key={s} className={`pill${pageSize === s ? ' active' : ''}`} onClick={() => { setPageSize(s); setPage(1) }}>{s}</button>
              ))}
            </div>
            <button className="btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>← Prev</button>
            <span className="page-info">{data.total > 0 ? `Page ${page} of ${totalPages}` : ''}</span>
            <button className="btn" disabled={page >= totalPages} onClick={() => setPage(p => p + 1)}>Next →</button>
          </div>
        </div>

        {error && <div className="error-msg" style={{ margin: '0 1.25rem 0.75rem' }}>{error}</div>}

        <div style={{ padding: '0 1.25rem 1rem' }}>

        <div className="tx-sort-header">
          <button className={`sort-col${sortBy === 'merchant' ? ' active' : ''}`} onClick={() => handleSort('merchant')}>
            Merchant{sortIcon('merchant')}
          </button>
          <button className={`sort-col${sortBy === 'date' ? ' active' : ''}`} onClick={() => handleSort('date')}>
            Date{sortIcon('date')}
          </button>
          <button className={`sort-col sort-col-right${sortBy === 'amount' ? ' active' : ''}`} onClick={() => handleSort('amount')}>
            Amount{sortIcon('amount')}
          </button>
        </div>

        {loading ? (
          <div className="empty-state">Loading...</div>
        ) : data.transactions.length === 0 ? (
          <div className="empty-state">No transactions found.</div>
        ) : (
          data.transactions.map(tx => (
            <div key={tx.id}>
              <div className="tx-row">
                <div className="tx-left">
                  <div className="tx-merchant">{tx.merchant_raw}</div>
                  <div className="tx-meta">
                    {fmtDate(tx.date)} · {tx.account_nickname}{tx.account_last4 && tx.account_last4 !== '0000' ? ` ···${tx.account_last4}` : ''}
                  </div>
                </div>
                <div className="tx-right">
                  {tx.category && (
                    <button className="cat-badge" onClick={() => editId === tx.id ? setEditId(null) : openEdit(tx)}>
                      {tx.category}{tx.subcategory ? ` · ${tx.subcategory}` : ''}
                    </button>
                  )}
                  <span className="tx-amount">{fmt(tx.amount)}</span>
                </div>
              </div>

              {editId === tx.id && (
                <div className="edit-row">
                  <span className="edit-label">Change to:</span>
                  <select value={editCat} onChange={e => setEditCat(e.target.value)}>
                    {categories.map(c => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                  <button className="btn btn-primary" onClick={() => saveOne(tx)} disabled={saving}>Save this transaction</button>
                  <button className="btn btn-rule" onClick={() => setRuleConfirm(tx)}>Update rule for all "{tx.merchant_raw}"</button>
                  <button className="btn" onClick={() => setEditId(null)}>Cancel</button>
                </div>
              )}
            </div>
          ))
        )}
        </div>{/* end tx body padding */}
      </div>{/* end card */}
    </>
  )
}
