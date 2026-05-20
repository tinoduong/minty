const BASE = 'http://localhost:8000'

function filterEmpty(params) {
  return Object.fromEntries(
    Object.entries(params || {}).filter(([, v]) => v != null && v !== '')
  )
}

async function call(path, opts = {}) {
  const res = await fetch(BASE + path, opts)
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }))
    const detail = Array.isArray(err.detail)
      ? err.detail.map(e => e.msg).join(', ')
      : err.detail
    throw new Error(detail || 'Request failed')
  }
  return res.json()
}

export const api = {
  getDashboard: (params) =>
    call('/dashboard?' + new URLSearchParams(filterEmpty(params))),

  getTransactions: (params) =>
    call('/transactions?' + new URLSearchParams(filterEmpty(params))),

  createTransaction: (body) =>
    call('/transactions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  patchTransaction: (id, body) =>
    call(`/transactions/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  updateRule: (body) =>
    call('/transactions/rule-update', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  getInsights: (params) =>
    call('/insights?' + new URLSearchParams(filterEmpty(params))),

  generateInsights: (month) =>
    call('/insights/generate' + (month ? `?month=${month}` : ''), { method: 'POST' }),

  dismissInsight: (id) =>
    call(`/insights/${id}/dismiss`, { method: 'PATCH' }),

  getAccounts: () => call('/accounts'),

  createAccount: (body) =>
    call('/accounts', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  updateAccount: (id, body) =>
    call(`/accounts/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  getCategories: () => call('/categories'),

  createCategory: (body) =>
    call('/categories', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  renameCategory: (id, name) =>
    call(`/categories/${id}/rename`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }),

  deleteCategory: (id, body) =>
    call(`/categories/${id}`, {
      method: 'DELETE',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),

  uploadFile: (formData) =>
    call('/upload', { method: 'POST', body: formData }),

  getProcessedFiles: () => call('/upload/files'),
}
