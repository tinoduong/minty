import { useState, useEffect, useRef } from 'react'
import { api } from '../api'
import { FILE_TYPES, acctTypeClass } from '../utils'

let _pendingId = 0

export default function Upload() {
  const [pending, setPending]   = useState([])
  const [accounts, setAccounts] = useState([])
  const [files, setFiles]       = useState([])
  const [dragOver, setDragOver] = useState(false)
  const [error, setError]       = useState(null)
  const inputRef = useRef()

  useEffect(() => {
    Promise.all([api.getAccounts(), api.getProcessedFiles()]).then(([accts, pfs]) => {
      setAccounts(accts.filter(a => a.active))
      setFiles(pfs)
    })
  }, [])

  const detectAccount = async (file) => {
    const text = await file.slice(0, 500).text()
    let fmt = null
    if (/Transaction Date/.test(text) && /Post Date/.test(text)) fmt = 'chase_cc'
    else if (/Reference Number/.test(text) && /Payee/.test(text))  fmt = 'bofa_cc'
    else if (/Summary Amt\.|Running Bal\./.test(text))             fmt = 'bank_checking'
    if (!fmt) return accounts[0]?.id || ''
    return accounts.find(a => a.file_format === fmt)?.id ?? accounts[0]?.id ?? ''
  }

  const addFiles = async (fileList) => {
    const newItems = await Promise.all(Array.from(fileList).map(async f => ({
      id: ++_pendingId,
      file: f,
      accountId: await detectAccount(f),
      periodStart: '',
      periodEnd: '',
    })))
    setPending(prev => [...prev, ...newItems])
  }

  const onDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    addFiles(e.dataTransfer.files)
  }

  const updatePending = (id, field, value) => {
    setPending(prev => prev.map(p => p.id === id ? { ...p, [field]: value } : p))
  }

  const removePending = (id) => {
    setPending(prev => prev.filter(p => p.id !== id))
  }

  const confirmOne = async (item) => {
    setPending(prev => prev.filter(p => p.id !== item.id))
    const fd = new FormData()
    fd.append('file', item.file)
    fd.append('account_id', item.accountId)
    const fmt = accounts.find(a => a.id === Number(item.accountId))?.file_format
    if (fmt) fd.append('file_type', fmt)
    if (item.periodStart) fd.append('period_start', item.periodStart)
    if (item.periodEnd)   fd.append('period_end', item.periodEnd)

    const placeholder = {
      id: `up-${item.id}`,
      filename: item.file.name,
      status: 'processing',
      account_id: item.accountId,
      file_type: accounts.find(a => a.id === Number(item.accountId))?.file_format || '',
    }
    setFiles(prev => [placeholder, ...prev])

    try {
      const res = await api.uploadFile(fd)
      setFiles(prev => prev.map(f =>
        f.id === placeholder.id
          ? { ...f, status: res.skipped ? 'skipped' : 'done', record_count: res.records_inserted }
          : f
      ))
    } catch (e) {
      setError(e.message)
      setFiles(prev => prev.filter(f => f.id !== placeholder.id))
    }
  }

  const confirmAll = () => {
    const items = [...pending]
    setPending([])
    items.forEach(confirmOne)
  }

  const fmtUploadedAt = (ts) => {
    if (!ts) return ''
    const utc = ts.endsWith('Z') ? ts : ts + 'Z'
    const d = new Date(utc)
    return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric', timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone }) +
      ' ' + d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit', timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone })
  }

  const [openGroups, setOpenGroups] = useState({})
  const toggleGroup = (val) => setOpenGroups(prev => ({ ...prev, [val]: !prev[val] }))

  const acct = (id) => accounts.find(a => a.id === Number(id))
  const last4Suffix = (a) => a.last4 && a.last4 !== '0000' ? ` ···${a.last4}` : ''
  const acctLabel = (id) => { const a = acct(id); return a ? `${a.nickname}${last4Suffix(a)}` : '' }
  const acctClass = (id) => { const a = acct(id); return a ? acctTypeClass(a.type) : 't-bank' }

  return (
    <>
      <div className="label">Drop files to upload</div>
      <div className="card">
        <div
          className={`drop-zone${dragOver ? ' drag-over' : ''}`}
          onClick={() => inputRef.current?.click()}
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={onDrop}
        >
          <div className="drop-title">Drop statements here or click to browse</div>
          <div className="drop-sub">Chase CC · BofA CC · bank checking · bank savings CSVs</div>
          <div className="drop-hint">Multiple files supported — drop your entire batch at once</div>
        </div>
        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".csv,.pdf"
          style={{ display: 'none' }}
          onChange={e => addFiles(e.target.files)}
        />
      </div>

      {error && <div className="error-msg">{error}</div>}

      {pending.length > 0 && (
        <>
          <div className="label">Review before processing</div>
          <div className="confirm-all-row">
            <button className="btn" onClick={() => setPending([])}>Remove all</button>
            <button className="btn-all" onClick={confirmAll} disabled={!accounts.length}>Confirm all</button>
          </div>
          {pending.map(item => (
            <div key={item.id} className="pending-bar">
              <div className="bar-file">
                <div className="bar-filename">{item.file.name}</div>
                {accounts.length === 0
                  ? <div className="bar-warn">No accounts found — add one in Settings</div>
                  : <div className="bar-hint">Select account and type below</div>
                }
              </div>
              <div className="bar-controls">
                <label className="bar-select-label">
                  <span>Account</span>
                  <select value={item.accountId} onChange={e => updatePending(item.id, 'accountId', e.target.value)}>
                    {accounts.map(a => (
                      <option key={a.id} value={a.id}>{a.nickname}{last4Suffix(a)}</option>
                    ))}
                  </select>
                </label>
                {!accounts.find(a => a.id === Number(item.accountId))?.file_format && (
                  <span className="bar-warn">No parser set for this account — configure in Settings</span>
                )}
                <button className="btn btn-primary" onClick={() => confirmOne(item)} disabled={!item.accountId}>
                  Confirm
                </button>
                <button className="btn" onClick={() => removePending(item.id)}>Remove</button>
              </div>
            </div>
          ))}
        </>
      )}

      <div className="label">Processed files</div>
      {files.length === 0 ? (
        <div className="card"><div className="empty-state">No files uploaded yet.</div></div>
      ) : (() => {
        const groups = FILE_TYPES.map(ft => ({
          ...ft,
          files: files.filter(f => f.file_type === ft.value),
        })).filter(g => g.files.length > 0)
        const unknownFiles = files.filter(f => !FILE_TYPES.find(ft => ft.value === f.file_type))
        if (unknownFiles.length) groups.push({ value: 'other', label: 'Other', files: unknownFiles })

        return groups.map(group => {
          const isOpen = openGroups[group.value] === true
          return (
            <div key={group.value} className="card file-group">
              <div className="file-group-header accordion-header" onClick={() => toggleGroup(group.value)}>
                <span>{group.label}</span>
                <span className="accordion-meta">
                  <span className="accordion-count">{group.files.length}</span>
                  <span className={`accordion-chevron${isOpen ? ' open' : ''}`}>▾</span>
                </span>
              </div>
              {isOpen && (
                <div className="file-list-scroll">
                  {group.files.map((f, i) => (
                    <div key={f.id || i} className="file-row">
                      <span className="file-name">{f.filename}</span>
                      <span className={`acct-type ${f.status === 'processing' ? 't-bank' : acctClass(f.account_id)}`}>
                        {f.nickname ? `${f.nickname}${last4Suffix(f)}` : acctLabel(f.account_id) || ''}
                      </span>
                      <span className="file-detail">
                        {f.period_start && f.period_end
                          ? `${f.period_start} – ${f.period_end}`
                          : f.record_count != null
                            ? `${f.record_count} tx`
                            : ''}
                      </span>
                      {f.uploaded_at && (
                        <span className="file-uploaded-at">{fmtUploadedAt(f.uploaded_at)}</span>
                      )}
                      <span className={`badge ${
                        f.status === 'skipped'    ? 'b-skip' :
                        f.status === 'processing' ? 'b-proc' :
                        'b-done'
                      }`}>
                        {f.status === 'processing' ? 'processing...' :
                         f.status === 'skipped'    ? 'skipped' :
                         'processed'}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )
        })
      })()}
    </>
  )
}
