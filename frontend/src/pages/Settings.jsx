import { useState, useEffect } from 'react'
import { api } from '../api'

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

  const load = async () => {
    try {
      const cats = await api.getCategories()
      setCategories(cats)
    } catch (e) {
      setError(e.message)
    }
  }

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

              {cat.protected && <span className="protected">protected</span>}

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
    </>
  )
}
