const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '')
const TOKEN_KEY = 'leadsquad_token'

export function getStoredToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

export function setStoredToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // ignore storage errors
  }
}

async function request(path, options = {}) {
  const token = getStoredToken()
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })
  const contentType = res.headers.get('content-type') || ''
  const data = contentType.includes('application/json') ? await res.json() : await res.text()
  if (!res.ok) {
    const message = (data && data.detail) || (typeof data === 'string' && data) || `Request failed (${res.status})`
    throw new Error(message)
  }
  return data
}

export const api = {
  health: () => request('/health'),
  register: (payload) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  getMe: () => request('/api/auth/me'),
  saveUserKeys: (payload) =>
    request('/api/settings/keys', { method: 'PUT', body: JSON.stringify(payload) }),
  getOverview: () => request('/api/overview'),
  getSettings: () => request('/api/settings'),
  getLeads: (params = {}) => {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '' && v !== 'All') {
        qs.set(k, String(v))
      }
    })
    const query = qs.toString()
    return request(`/api/leads${query ? `?${query}` : ''}`)
  },
  getLeadDetail: (leadId) => request(`/api/leads/${leadId}`),
  discoverLeads: (payload) =>
    request('/api/leads/discover', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  approveLead: (leadId) =>
    request(`/api/leads/${leadId}/approve`, { method: 'POST' }),
  rejectLead: (leadId) =>
    request(`/api/leads/${leadId}/reject`, { method: 'POST' }),
  updateLeadStatus: (leadId, new_status) =>
    request(`/api/leads/${leadId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ new_status }),
    }),
  runAudit: (leadId) =>
    request(`/api/leads/${leadId}/audit`, { method: 'POST' }),
  getAudits: () => request('/api/audits'),
  getDrafts: (status) => request(`/api/drafts${status && status !== 'All' ? `?status=${encodeURIComponent(status)}` : ''}`),
  updateDraft: (draftId, payload) =>
    request(`/api/drafts/${draftId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  regenerateDraft: (leadId) =>
    request(`/api/leads/${leadId}/draft/regenerate`, { method: 'POST' }),
  syncGmailDraft: (draftId) =>
    request(`/api/drafts/${draftId}/gmail-draft`, { method: 'POST' }),
  sendDraft: (draftId) =>
    request(`/api/drafts/${draftId}/send`, { method: 'POST' }),
  getFollowups: () => request('/api/followups'),
  draftFollowup: (leadId) =>
    request(`/api/leads/${leadId}/followup`, { method: 'POST' }),
  getCampaigns: () => request('/api/campaigns'),
  chat: (message, pending_action = null) =>
    request('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, pending_action }),
    }),
}
