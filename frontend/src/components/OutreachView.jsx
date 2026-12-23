import { useEffect, useState } from 'react'
import {
  Mail,
  Copy,
  RefreshCw,
  CheckCircle2,
  Save,
  AlertTriangle,
  Loader2,
  Send,
  ExternalLink,
  Inbox,
} from 'lucide-react'
import { api } from '../api/client'

export function OutreachView({ authUser, onNavigate, notify, refreshKey }) {
  const [drafts, setDrafts] = useState([])
  const [followups, setFollowups] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [tab, setTab] = useState('drafts')
  const [editing, setEditing] = useState({})
  const [busyId, setBusyId] = useState(null)

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [dRes, fRes] = await Promise.all([api.getDrafts(), api.getFollowups()])
      setDrafts(dRes.drafts || [])
      setFollowups(fRes.items || [])
      const initial = {}
      ;(dRes.drafts || []).forEach((d) => {
        initial[d.id] = { subject: d.subject, body_text: d.body_text, recipient_email: d.recipient_email || '' }
      })
      setEditing(initial)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [refreshKey])

  const handleSave = async (draftId) => {
    setBusyId(draftId)
    try {
      const payload = editing[draftId]
      await api.updateDraft(draftId, payload)
      notify('Outreach draft saved.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleApproveDraft = async (draftId) => {
    setBusyId(draftId)
    try {
      await api.updateDraft(draftId, { ...editing[draftId], draft_status: 'Approved' })
      notify('Draft approved.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleSyncGmailDraft = async (draftId) => {
    setBusyId(draftId)
    try {
      await api.updateDraft(draftId, editing[draftId])
      const res = await api.syncGmailDraft(draftId)
      notify(res.message)
      if (!res.is_live_gmail && res.gmail_compose_url) {
        window.open(res.gmail_compose_url, '_blank', 'noopener,noreferrer')
      }
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleSendOrSimulate = async (draftId) => {
    setBusyId(draftId)
    try {
      await api.updateDraft(draftId, editing[draftId])
      const res = await api.sendDraft(draftId)
      notify(res.message)
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleRegenerate = async (leadId, draftId) => {
    setBusyId(draftId)
    try {
      await api.regenerateDraft(leadId)
      notify('Outreach message regenerated from latest business data.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleCopy = (text) => {
    navigator.clipboard.writeText(text)
    notify('Email copied to clipboard.')
  }

  const handleDraftFollowup = async (leadId) => {
    setBusyId(leadId)
    try {
      await api.draftFollowup(leadId)
      notify('Follow-up message drafted.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const buildGmailUrl = (edit) =>
    `https://mail.google.com/mail/?view=cm&fs=1&to=${encodeURIComponent(edit.recipient_email || '')}&su=${encodeURIComponent(edit.subject || '')}&body=${encodeURIComponent(edit.body_text || '')}`

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Turn Your Leads Into Conversations</h1>
          <p>
            {authUser
              ? `Signed in as ${authUser.email}. Save approved outreach directly to Gmail Drafts or open in Gmail Compose.`
              : 'Demo Mode: Preview, copy, open in Gmail, or simulate outreach delivery locally.'}
          </p>
        </div>
        <div style={{ display: 'flex', gap: 8 }}>
          <button className={`btn btn-sm ${tab === 'drafts' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('drafts')}>
            Outreach Drafts ({drafts.length})
          </button>
          <button className={`btn btn-sm ${tab === 'followups' ? 'btn-primary' : 'btn-secondary'}`} onClick={() => setTab('followups')}>
            Follow-up Sequences ({followups.length})
          </button>
        </div>
      </div>

      {error && (
        <div className="alert-box alert-error" style={{ marginBottom: 16 }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {[1, 2].map((i) => <div key={i} className="skeleton" style={{ height: 220 }} />)}
        </div>
      ) : tab === 'drafts' ? (
        drafts.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon"><Mail size={22} /></div>
            <h3>No Approved Outreach Drafts Yet</h3>
            <p>Approve a qualified lead in All Leads first. LeadSquad AI enforces a human-approval gate before writing outreach emails.</p>
            <button className="btn btn-primary" onClick={() => onNavigate('leads')}>
              Review Qualified Leads
            </button>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {drafts.map((d) => {
              const edit = editing[d.id] || { subject: d.subject, body_text: d.body_text, recipient_email: '' }
              const isBusy = busyId === d.id
              const isSent = (d.draft_status || '').startsWith('Sent')
              return (
                <div className="panel" key={d.id}>
                  <div className="panel-header">
                    <div>
                      <h3 style={{ marginBottom: 2 }}>{d.business_name}</h3>
                      <div style={{ fontSize: '0.78rem', color: '#64748B' }}>
                        {d.classification_category} · {d.agency_service}
                        {d.sent_at && ` · Processed ${new Date(d.sent_at).toLocaleString()}`}
                      </div>
                    </div>
                    <span className={`badge ${isSent ? 'badge-green' : d.draft_status === 'Approved' ? 'badge-green' : 'badge-blue'}`}>
                      {d.draft_status}
                    </span>
                  </div>
                  <div className="panel-pad" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                    <div className="grid-2" style={{ gap: 12 }}>
                      <div className="field-group">
                        <label className="field-label">
                          Recipient Email{' '}
                          {d.recipient_email ? (
                            <span style={{ color: '#16A34A', fontWeight: 500 }}>(Detected / Saved)</span>
                          ) : (
                            <span style={{ color: '#64748B', fontWeight: 400 }}>(Enter manually)</span>
                          )}
                        </label>
                        <input
                          className="input"
                          placeholder="No website email found — enter recipient email"
                          value={edit.recipient_email}
                          onChange={(e) => setEditing((prev) => ({ ...prev, [d.id]: { ...edit, recipient_email: e.target.value } }))}
                        />
                      </div>
                      <div className="field-group">
                        <label className="field-label">Subject Line</label>
                        <input
                          className="input"
                          value={edit.subject}
                          onChange={(e) => setEditing((prev) => ({ ...prev, [d.id]: { ...edit, subject: e.target.value } }))}
                        />
                      </div>
                    </div>

                    <div className="field-group">
                      <label className="field-label">Personalized Email Body</label>
                      <textarea
                        className="textarea"
                        style={{ minHeight: 170 }}
                        value={edit.body_text}
                        onChange={(e) => setEditing((prev) => ({ ...prev, [d.id]: { ...edit, body_text: e.target.value } }))}
                      />
                    </div>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                        {!isSent && (
                          <button className="btn btn-primary btn-sm" disabled={isBusy} onClick={() => handleSendOrSimulate(d.id)}>
                            {isBusy ? <Loader2 size={14} className="spin" /> : <Send size={14} />}
                            {authUser ? 'Send / Process Outreach' : 'Simulate Send (Demo)'}
                          </button>
                        )}
                        {authUser && (
                          <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleSyncGmailDraft(d.id)}>
                            <Inbox size={14} /> Save to Gmail Drafts
                          </button>
                        )}
                        <a
                          className="btn btn-secondary btn-sm"
                          href={buildGmailUrl(edit)}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <ExternalLink size={14} /> Open in Gmail
                        </a>
                        {d.draft_status === 'Draft' && (
                          <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleApproveDraft(d.id)}>
                            <CheckCircle2 size={14} /> Approve
                          </button>
                        )}
                        <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleSave(d.id)}>
                          <Save size={14} /> Save Edits
                        </button>
                        <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleRegenerate(d.lead_id, d.id)}>
                          <RefreshCw size={14} /> Regenerate
                        </button>
                        <button className="btn btn-secondary btn-sm" onClick={() => handleCopy(`Subject: ${edit.subject}\n\n${edit.body_text}`)}>
                          <Copy size={14} /> Copy Email
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )
            })}
          </div>
        )
      ) : (
        followups.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state-icon"><Send size={22} /></div>
            <h3>No Active Follow-up Sequences</h3>
            <p>Approve outreach drafts to schedule contextual follow-ups (maximum 2 touches, stops automatically on reply or opt-out).</p>
          </div>
        ) : (
          <div className="leads-grid">
            {followups.map((item) => {
              const edit = (item.draft_id && editing[item.draft_id]) || {
                subject: item.subject || '',
                body_text: item.body_text || '',
                recipient_email: item.recipient_email || '',
              }
              const isBusy = busyId === item.lead_id || (item.draft_id && busyId === item.draft_id)
              return (
                <div className="panel" key={item.lead_id}>
                  <div className="panel-header">
                    <div>
                      <h4 style={{ margin: '0 0 2px', fontSize: '1rem', fontWeight: 700 }}>{item.business_name}</h4>
                      <div style={{ fontSize: '0.78rem', color: '#64748B' }}>
                        {item.agency_service} · {item.city} · Touches: {item.follow_up_count}/2
                        {item.suggested_date && ` · Next suggested: ${new Date(item.suggested_date).toLocaleDateString()}`}
                      </div>
                    </div>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
                      <span className="badge badge-neutral">{item.lead_status}</span>
                      {item.can_follow_up ? (
                        <button
                          className="btn btn-primary btn-sm"
                          disabled={isBusy}
                          onClick={() => handleDraftFollowup(item.lead_id)}
                        >
                          {busyId === item.lead_id ? <Loader2 size={14} className="spin" /> : <RefreshCw size={14} />}
                          Draft Follow-up #{item.follow_up_count + 1}
                        </button>
                      ) : (
                        <span className="badge badge-green">Max touches reached</span>
                      )}
                    </div>
                  </div>

                  {item.draft_id && (
                    <div className="panel-pad" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                      <div className="grid-2" style={{ gap: 12 }}>
                        <div className="field-group">
                          <label className="field-label">Recipient Email</label>
                          <input
                            className="input"
                            placeholder="Enter recipient email"
                            value={edit.recipient_email}
                            onChange={(e) =>
                              setEditing((prev) => ({
                                ...prev,
                                [item.draft_id]: { ...edit, recipient_email: e.target.value },
                              }))
                            }
                          />
                        </div>
                        <div className="field-group">
                          <label className="field-label">Follow-up Subject</label>
                          <input
                            className="input"
                            value={edit.subject}
                            onChange={(e) =>
                              setEditing((prev) => ({
                                ...prev,
                                [item.draft_id]: { ...edit, subject: e.target.value },
                              }))
                            }
                          />
                        </div>
                      </div>

                      <div className="field-group">
                        <label className="field-label">Follow-up Message Body</label>
                        <textarea
                          className="textarea"
                          style={{ minHeight: 140 }}
                          value={edit.body_text}
                          onChange={(e) =>
                            setEditing((prev) => ({
                              ...prev,
                              [item.draft_id]: { ...edit, body_text: e.target.value },
                            }))
                          }
                        />
                      </div>

                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                        <button className="btn btn-primary btn-sm" disabled={isBusy} onClick={() => handleSendOrSimulate(item.draft_id)}>
                          {isBusy ? <Loader2 size={14} className="spin" /> : <Send size={14} />}
                          {authUser ? 'Send / Process Follow-up' : 'Simulate Send (Demo)'}
                        </button>
                        {authUser && (
                          <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleSyncGmailDraft(item.draft_id)}>
                            <Inbox size={14} /> Save to Gmail Drafts
                          </button>
                        )}
                        <a
                          className="btn btn-secondary btn-sm"
                          href={buildGmailUrl(edit)}
                          target="_blank"
                          rel="noreferrer"
                        >
                          <ExternalLink size={14} /> Open in Gmail
                        </a>
                        <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleSave(item.draft_id)}>
                          <Save size={14} /> Save Edits
                        </button>
                        <button className="btn btn-secondary btn-sm" onClick={() => handleCopy(`Subject: ${edit.subject}\n\n${edit.body_text}`)}>
                          <Copy size={14} /> Copy Email
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        )
      )}
    </div>
  )
}
