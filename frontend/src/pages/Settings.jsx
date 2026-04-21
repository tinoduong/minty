import { useState, useEffect } from 'react'
import { api } from '../api'

const ACCOUNT_TYPES = [
  'credit', 'checking', 'savings', 'amazon',
  'investment', 'income', 'brokerage', 'retirement',
]
const OWNERS = ['joint', 'person_1', 'person_2']

const FILE_FORMATS = ['chase_cc', 'bofa_cc', 'boa_bank']

const BLANK_ACCOUNT = { nickname: '', last4: '0000', type: 'checking', owner: 'joint', file_format: 'bank_checking' }

export default function Settings() {
  const [categories, setCategories] = useState([])
  const [expanded, setExpanded]     = useState(new Set())
  const [newCatName, setNewCatName] = useState('')
  const [newSubNames, setNewSubNames] = useState({})
  const [renaming, setRenaming]     = useState(null)
  const [renameVal, setRenameVal]   = useState('')
  const [deleteModal, setDeleteModal] = useState(null)
  const [moveTo, setMoveTo]         = useState('')
  const [updateRules, setUpdateRules] = useState(true)
  const [error, setError]           = useState(null)
  const [saving, setSaving]         = useState(false)

  const [accounts, setAccounts]         = useState([])
  const [editingAcct, setEditingAcct]   = useState(null)
  const [editAcctVal, setEditAcctVal]   = useState({})
  const [newAcct, setNewAcct]           = useState(null)
  const [acctError, setAcctError]       = useState(null)
  const [acctSaving, setAcctSaving]     = useState(false)

  const loadCats = async () => {
    try {
      const cats = await api.getCategories()
      setCategories(cats)
    } catch (e) {
      setError(e.message)
    }
  }

  const loadAccounts = async () => {
    try {
      const accts = await api.getAccounts()
      setAccounts(accts)
    } catch (e) {
      setAcctError(e.message)
    }
  }

  const load = () => { loadCats(); loadAccounts() }

  useEffect(() => { load() }, [])

  const topLevel = categories.filter(c => !c.parent_id)
  const subsOf = (id) => categories.filter(c => c.parent_id === id)

  const toggle = (id) => {
    setExpanded(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const addCategory = async () => {
    if (!newCatName.trim()) return
    setSaving(true)
    try {
      await api.createCategory({ name: newCatName.trim() })
      setNewCatName('')
      load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const addSubcategory = async (parentId) => {
    const name = (newSubNames[parentId] || '').trim()
    if (!name) return
    setSaving(true)
    try {
      await api.createCategory({ name, parent_id: parentId })
      setNewSubNames(prev => ({ ...prev, [parentId]: '' }))
      load()
      setExpanded(prev => new Set([...prev, parentId]))
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const startRename = (cat) => {
    setRenaming(cat.id)
    setRenameVal(cat.name)
  }

  const saveRename = async (id) => {
    if (!renameVal.trim()) { setRenaming(null); return }
    setSaving(true)
    try {
      await api.renameCategory(id, renameVal.trim())
      setRenaming(null)
      load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const openDelete = (cat) => {
    const others = topLevel.filter(c => c.id !== cat.id)
    setDeleteModal(cat)
    setMoveTo(String(others[0]?.id || ''))
    setUpdateRules(true)
  }

  const confirmDelete = async () => {
    if (!deleteModal || !moveTo) return
    setSaving(true)
    try {
      await api.deleteCategory(deleteModal.id, {
        move_to_id: parseInt(moveTo),
        update_rules: updateRules,
      })
      setDeleteModal(null)
      load()
    } catch (e) { setError(e.message) }
    finally { setSaving(false) }
  }

  const mergeTargets = deleteModal
    ? topLevel.filter(c => c.id !== deleteModal.id && !c.parent_id)
    : []

  const startEditAcct = (a) => {
    setEditingAcct(a.id)
    setEditAcctVal({ nickname: a.nickname, last4: a.last4, type: a.type, owner: a.owner })
  }

  const saveEditAcct = async (id) => {
    setAcctSaving(true)
    try {
      await api.updateAccount(id, editAcctVal)
      setEditingAcct(null)
      loadAccounts()
    } catch (e) { setAcctError(e.message) }
    finally { setAcctSaving(false) }
  }

  const toggleActive = async (a) => {
    setAcctSaving(true)
    try {
      await api.updateAccount(a.id, { active: !a.active })
      loadAccounts()
    } catch (e) { setAcctError(e.message) }
    finally { setAcctSaving(false) }
  }

  const saveNewAcct = async () => {
    if (!newAcct.nickname.trim()) return
    setAcctSaving(true)
    try {
      await api.createAccount(newAcct)
      setNewAcct(null)
      loadAccounts()
    } catch (e) { setAcctError(e.message) }
    finally { setAcctSaving(false) }
  }

  return (
    <>
      {deleteModal && (
        <div className="modal-overlay" onClick={() => setDeleteModal(null)}>
          <div className="modal" onClick={e => e.stopPropagation()}>
            <div className="modal-title">Delete "{deleteModal.name}"</div>
            <div className="modal-sub">Move all transactions to:</div>
            <div className="modal-field">
              <div className="modal-label">Move transactions to</div>
              <select value={moveTo} onChange={e => setMoveTo(e.target.value)}>
                {mergeTargets.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </div>
            <div className="modal-field" style={{ display: 'flex', alignItems: 'flex-start', gap: 8 }}>
              <input
                type="checkbox"
                id="rule-check"
                checked={updateRules}
                onChange={e => setUpdateRules(e.target.checked)}
                style={{ width: 14, height: 14, marginTop: 2, flexShrink: 0 }}
              />
              <label htmlFor="rule-check" style={{ fontSize: 12, color: '#555' }}>
                Update categorization rules so future transactions go to the new category
              </label>
            </div>
            <div className="modal-actions">
              <button className="btn" onClick={() => setDeleteModal(null)}>Cancel</button>
              <button className="btn btn-danger" onClick={confirmDelete} disabled={saving || !moveTo}>
                {saving ? 'Deleting...' : 'Delete and move'}
              </button>
            </div>
          </div>
        </div>
      )}

      <div style={{ fontSize: 15, fontWeight: 500, marginBottom: 4 }}>Categories</div>
      <div className="page-sub">
        Manage spending categories and subcategories. Changes apply retroactively.
      </div>

      {error && <div className="error-msg">{error}</div>}

      <div className="add-cat-row">
        <input
          type="text"
          className="inline-input"
          style={{ fontSize: 13, flex: 1 }}
          placeholder="New category name..."
          value={newCatName}
          onChange={e => setNewCatName(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && addCategory()}
        />
        <button className="btn btn-primary" onClick={addCategory} disabled={saving}>Add category</button>
      </div>

      {topLevel.map(cat => {
        const subs = subsOf(cat.id)
        const isOpen = expanded.has(cat.id)
        const isRenaming = renaming === cat.id

        return (
          <div key={cat.id} className="cat-row">
            <div className="cat-header" onClick={() => toggle(cat.id)}>
              <span className={`chevron${isOpen ? ' open' : ''}`}>&#9654;</span>

              {isRenaming ? (
                <input
                  className="inline-input"
                  style={{ flex: 1, fontSize: 13 }}
                  value={renameVal}
                  onChange={e => setRenameVal(e.target.value)}
                  onClick={e => e.stopPropagation()}
                  onKeyDown={e => { if (e.key === 'Enter') saveRename(cat.id); if (e.key === 'Escape') setRenaming(null) }}
                  onBlur={() => setTimeout(() => setRenaming(null), 150)}
                  autoFocus
                />
              ) : (
                <span className="cat-name">{cat.name}</span>
              )}

              {!!cat.protected && <span className="protected">protected</span>}

              <div className="cat-actions" onClick={e => e.stopPropagation()}>
                {!cat.protected && (
                  <>
                    <button className="btn" onClick={() => startRename(cat)}>Rename</button>
                    <button className="btn btn-danger" onClick={() => openDelete(cat)}>Delete</button>
                  </>
                )}
              </div>
            </div>

            {isOpen && (
              <div className="subcats">
                {subs.map(sub => (
                  <div key={sub.id} className="subcat-row">
                    <span className="subcat-name">{sub.name}</span>
                    <button
                      className="btn"
                      onClick={() => {
                        const name = prompt('Rename subcategory:', sub.name)
                        if (name?.trim()) api.renameCategory(sub.id, name.trim()).then(load)
                      }}
                    >
                      Rename
                    </button>
                    <button
                      className="btn btn-danger"
                      onClick={() => {
                        if (confirm(`Delete subcategory "${sub.name}"?`)) {
                          api.deleteCategory(sub.id, { move_to_id: cat.id, update_rules: true }).then(load)
                        }
                      }}
                    >
                      Remove
                    </button>
                  </div>
                ))}
                <div className="add-subcat">
                  <input
                    className="inline-input"
                    style={{ flex: 1 }}
                    placeholder="Add subcategory..."
                    value={newSubNames[cat.id] || ''}
                    onChange={e => setNewSubNames(prev => ({ ...prev, [cat.id]: e.target.value }))}
                    onKeyDown={e => e.key === 'Enter' && addSubcategory(cat.id)}
                  />
                  <button className="btn btn-primary" onClick={() => addSubcategory(cat.id)}>Add</button>
                </div>
              </div>
            )}
          </div>
        )
      })}

      <div style={{ fontSize: 15, fontWeight: 500, marginTop: 32, marginBottom: 4 }}>Accounts</div>
      <div className="page-sub">Add, edit, or deactivate accounts. Deactivated accounts are hidden from uploads.</div>

      {acctError && <div className="error-msg">{acctError}</div>}

      <div className="add-cat-row">
        <button className="btn btn-primary" onClick={() => setNewAcct({ ...BLANK_ACCOUNT })}>
          Add account
        </button>
      </div>

      {newAcct && (
        <div className="acct-row acct-edit-row">
          <input
            className="inline-input"
            placeholder="Nickname"
            value={newAcct.nickname}
            onChange={e => setNewAcct(p => ({ ...p, nickname: e.target.value }))}
          />
          <input
            className="inline-input acct-last4"
            placeholder="Last 4"
            maxLength={4}
            value={newAcct.last4}
            onChange={e => setNewAcct(p => ({ ...p, last4: e.target.value }))}
          />
          <select value={newAcct.type} onChange={e => setNewAcct(p => ({ ...p, type: e.target.value }))}>
            {ACCOUNT_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
          </select>
          <select value={newAcct.owner} onChange={e => setNewAcct(p => ({ ...p, owner: e.target.value }))}>
            {OWNERS.map(o => <option key={o} value={o}>{o}</option>)}
          </select>
          <select value={newAcct.file_format || ''} onChange={e => setNewAcct(p => ({ ...p, file_format: e.target.value }))}>
            <option value=''>No parser</option>
            {FILE_FORMATS.map(f => <option key={f} value={f}>{f}</option>)}
          </select>
          <button className="btn btn-primary" onClick={saveNewAcct} disabled={acctSaving}>Save</button>
          <button className="btn" onClick={() => setNewAcct(null)}>Cancel</button>
        </div>
      )}

      {accounts.map(a => (
        <div key={a.id} className={`acct-row${a.active ? '' : ' acct-inactive'}`}>
          {editingAcct === a.id ? (
            <>
              <input
                className="inline-input"
                value={editAcctVal.nickname}
                onChange={e => setEditAcctVal(p => ({ ...p, nickname: e.target.value }))}
              />
              <input
                className="inline-input acct-last4"
                maxLength={4}
                value={editAcctVal.last4}
                onChange={e => setEditAcctVal(p => ({ ...p, last4: e.target.value }))}
              />
              <select value={editAcctVal.type} onChange={e => setEditAcctVal(p => ({ ...p, type: e.target.value }))}>
                {ACCOUNT_TYPES.map(t => <option key={t} value={t}>{t}</option>)}
              </select>
              <select value={editAcctVal.owner} onChange={e => setEditAcctVal(p => ({ ...p, owner: e.target.value }))}>
                {OWNERS.map(o => <option key={o} value={o}>{o}</option>)}
              </select>
              <select value={editAcctVal.file_format || ''} onChange={e => setEditAcctVal(p => ({ ...p, file_format: e.target.value || null }))}>
                <option value=''>No parser</option>
                {FILE_FORMATS.map(f => <option key={f} value={f}>{f}</option>)}
              </select>
              <button className="btn btn-primary" onClick={() => saveEditAcct(a.id)} disabled={acctSaving}>Save</button>
              <button className="btn" onClick={() => setEditingAcct(null)}>Cancel</button>
            </>
          ) : (
            <>
              <span className="acct-nickname">{a.nickname}</span>
              {a.last4 && a.last4 !== '0000' && <span className="acct-last4-display">···{a.last4}</span>}
              <span className="acct-badge">{a.type}</span>
              <span className="acct-badge acct-badge-owner">{a.owner}</span>
              {a.file_format && <span className="acct-badge acct-badge-format">{a.file_format}</span>}
              {!a.active && <span className="acct-badge acct-badge-inactive">inactive</span>}
              <div className="acct-actions">
                <button className="btn" onClick={() => startEditAcct(a)}>Edit</button>
                <button className="btn" onClick={() => toggleActive(a)}>
                  {a.active ? 'Deactivate' : 'Reactivate'}
                </button>
              </div>
            </>
          )}
        </div>
      ))}
    </>
  )
}
