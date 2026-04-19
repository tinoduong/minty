import { useState, useEffect, useCallback } from 'react'
import { api } from '../api'
import { fmt, fmtDate, recentMonths, getHashParams, setHashParams } from '../utils'

const MONTHS = [{ value: '', label: 'All time' }, ...recentMonths(18)]
const PAGE_SIZES = [25, 50, 100]

export default function Transactions() {
  const [search, setSearch]       = useState(() => getHashParams().get('search') || '')
  const [accountId, setAccountId] = useState(() => getHashParams().get('account_id') || '')
  const [categoryId, setCategoryId] = useState(() => getHashParams().get('category_id') || '')
  const [month, setMonth]         = useState(() => getHashParams().get('month') || '')
  const [page, setPage]           = useState(() => parseInt(getHashParams().get('page') || '1'))
  const [pageSize, setPageSize]   = useState(() => parseInt(getHashParams().get('page_size') || '50'))
  const [data, setData]           = useState({ total: 0, transactions: [] })
  const [accounts, setAccounts]   = useState([])
  const [categories, setCategories] = useState([])
  const [editId, setEditId]       = useState(null)
  const [editCat, setEditCat]     = useState('')
  const [loading, setLoading]     = useState(true)
  const [error, setError]         = useState(null)
  const [saving, setSaving]       = useState(false)
  const [ruleConfirm, setRuleConfirm] = useState(null)

  const resetPage = (setter) => (val) => { setter(val); setPage(1) }

  useEffect(() => {
    Promise.all([api.getAccounts(), api.getCategories()]).then(([accts, cats]) => {
      setAccounts(accts)
      setCategories(cats.filter(c => !c.parent_id))
    })
  }, [])

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.getTransactions({ search, account_id: accountId, category_id: categoryId, month, limit: pageSize, offset: (page - 1) * pageSize })
      setData(res)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }, [search, accountId, categoryId, month, page, pageSize])

  useEffect(() => { load() }, [load])

  useEffect(() => {
    const p = {}
    if (search)     p.search      = search
    if (accountId)  p.account_id  = accountId
    if (categoryId) p.category_id = categoryId
    if (month)      p.month       = month
    if (page > 1)   p.page        = page
    if (pageSize !== 50) p.page_size = pageSize
    setHashParams(p)
  }, [search, accountId, categoryId, month, page, pageSize])

  const openEdit = (tx) => {
    setEditId(tx.id)
    setEditCat(String(tx.category_id || ''))
  }

  const saveOne = async (tx) => {
    setSaving(true)
    try {
      await api.patchTransaction(tx.id, { category_id: parseInt(editCat) })
      setEditId(null)
      load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const saveRule = async (tx) => {
    setSaving(true)
    try {
      await api.updateRule({ merchant_pattern: tx.merchant_raw, category_id: parseInt(editCat) })
      setEditId(null)
      setRuleConfirm(null)
      load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const uncategorizedCount = data.transactions.filter(t => t.category === 'Uncategorized').length

  return (
    <>
      {ruleConfirm && (
        <div className="modal-overlay" onClick={() => setRuleConfirm(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-title">Update rule for all "{ruleConfirm.merchant_raw}"?</div>
            <div className="modal-sub">
              This will retroactively re-categorize all matching non-overridden transactions.
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setRuleConfirm(null)}>Cancel</button>
              <button className="btn btn-rule" onClick={() => saveRule(ruleConfirm)} disabled={saving}>
                {saving ? 'Saving...' : 'Update rule'}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="filter-row">
          <input
            type="text"
            className="search-input"
            placeholder="Search merchant or category..."
            value={search}
            onChange={e => resetPage(setSearch)(e.target.value)}
          />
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
          <select value={month} onChange={e => resetPage(setMonth)(e.target.value)}>
            {MONTHS.map(m => <option key={m.value} value={m.value}>{m.label}</option>)}
          </select>
        </div>

        <div className="summary-row">
          <div className="summary-pill"><strong>{data.total.toLocaleString()}</strong> transactions</div>
          <div className="summary-pill"><strong>{fmt(data.total_amount || 0)}</strong> total</div>
          {uncategorizedCount > 0 && (
            <div className="summary-pill"><strong>{uncategorizedCount}</strong> uncategorized</div>
          )}
        </div>

        {error && <div className="error-msg">{error}</div>}

        <div className="pagination" style={{ borderTop: 'none', marginTop: 0, paddingTop: 0, marginBottom: '0.75rem', justifyContent: 'flex-start' }}>
          <div className="page-size-toggle">
            {PAGE_SIZES.map(s => (
              <button key={s} className={`pill${pageSize === s ? ' active' : ''}`} onClick={() => { setPageSize(s); setPage(1) }}>{s}</button>
            ))}
          </div>
          <button className="btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>← Prev</button>
          <span className="page-info">{data.total > 0 ? `Page ${page} of ${Math.ceil(data.total / pageSize)}` : ''}</span>
          <button className="btn" disabled={page >= Math.ceil(data.total / pageSize)} onClick={() => setPage(p => p + 1)}>Next →</button>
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
                  <button className="btn btn-primary" onClick={() => saveOne(tx)} disabled={saving}>
                    Save this transaction
                  </button>
                  <button className="btn btn-rule" onClick={() => setRuleConfirm(tx)}>
                    Update rule for all "{tx.merchant_raw}"
                  </button>
                  <button className="btn" onClick={() => setEditId(null)}>Cancel</button>
                </div>
              )}
            </div>
          ))
        )}

      </div>
    </>
  )
}
