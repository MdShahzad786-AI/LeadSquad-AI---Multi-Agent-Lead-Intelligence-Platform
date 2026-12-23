import { useEffect, useState } from 'react'
import {
  X,
  Globe,
  Phone,
  MapPin,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  ShieldCheck,
  Mail,
  Activity,
  XCircle,
  Loader2,
  Star,
} from 'lucide-react'
import { api } from '../api/client'

function ScoreBar({ label, value }) {
  const num = value !== null && value !== undefined ? Math.round(value) : null
  const color = num === null ? '#CBD5E1' : num >= 75 ? '#16A34A' : num >= 50 ? '#F59E0B' : '#DC2626'
  return (
    <div className="score-bar-wrap">
      <div className="score-bar-label">
        <span>{label}</span>
        <span>{num !== null ? `${num}/100` : 'N/A'}</span>
      </div>
      <div className="score-bar-track">
        <div className="score-bar-fill" style={{ width: `${num !== null ? num : 0}%`, background: color }} />
      </div>
    </div>
  )
}

export function LeadDetailDrawer({ leadId, onClose, onMutated, notify }) {
  const [detail, setDetail] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api.getLeadDetail(leadId)
      .then((data) => {
        if (active) setDetail(data)
      })
      .catch((err) => {
        if (active) setError(err.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => { active = false }
  }, [leadId])

  const handleApprove = async () => {
    setBusy('approve')
    try {
      await api.approveLead(leadId)
      const updated = await api.getLeadDetail(leadId)
      setDetail(updated)
      notify('Lead approved and outreach email draft generated.')
      onMutated && onMutated()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy('')
    }
  }

  const handleReject = async () => {
    setBusy('reject')
    try {
      await api.rejectLead(leadId)
      const updated = await api.getLeadDetail(leadId)
      setDetail(updated)
      notify('Lead marked as Lost.')
      onMutated && onMutated()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy('')
    }
  }

  const handleRunAudit = async () => {
    setBusy('audit')
    try {
      await api.runAudit(leadId)
      const updated = await api.getLeadDetail(leadId)
      setDetail(updated)
      notify('Website audit completed.')
      onMutated && onMutated()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy('')
    }
  }

  const isNoWebsite = detail && (!detail.website_url || detail.website_status === 'No Website Found')

  return (
    <div className="drawer-backdrop" onClick={onClose} role="dialog" aria-modal="true" aria-label="Business intelligence details">
      <div className="drawer-panel fade-in" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div>
            <h3 style={{ margin: 0, fontSize: '1.15rem', fontWeight: 800 }}>
              {detail ? detail.business_name : 'Business Intelligence'}
            </h3>
            {detail && (
              <div className="lead-meta-row" style={{ marginTop: 6 }}>
                <span className="lead-meta-item">{detail.category || 'Local Business'}</span>
                <span className="lead-meta-item"><MapPin size={13} /> {detail.city || 'Unknown'}</span>
                <span className="badge badge-blue">Score {Math.round(detail.lead_score || 0)}/100</span>
              </div>
            )}
          </div>
          <button className="btn btn-ghost btn-sm" onClick={onClose} aria-label="Close detail panel">
            <X size={18} />
          </button>
        </div>

        <div className="drawer-body">
          {loading && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              <div className="skeleton" style={{ height: 96 }} />
              <div className="skeleton" style={{ height: 140 }} />
              <div className="skeleton" style={{ height: 110 }} />
            </div>
          )}

          {error && (
            <div className="alert-box alert-error">
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          {!loading && detail && (
            <>
              {/* Actions Bar */}
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                <button
                  className="btn btn-primary btn-sm"
                  disabled={busy !== '' || detail.lead_status === 'Lost'}
                  onClick={handleApprove}
                >
                  {busy === 'approve' ? <Loader2 size={14} className="spin" /> : <Mail size={14} />}
                  {detail.has_draft ? 'Draft Created (Regenerate)' : 'Approve & Write Outreach'}
                </button>
                {detail.website_url && (
                  <button className="btn btn-secondary btn-sm" disabled={busy !== ''} onClick={handleRunAudit}>
                    {busy === 'audit' ? <Loader2 size={14} className="spin" /> : <Activity size={14} />}
                    {detail.audit ? 'Re-run Audit' : 'Run Audit'}
                  </button>
                )}
                {detail.lead_status !== 'Lost' && (
                  <button className="btn btn-danger-outline btn-sm" disabled={busy !== ''} onClick={handleReject}>
                    <XCircle size={14} /> Reject
                  </button>
                )}
                {detail.website_url && (
                  <a className="btn btn-secondary btn-sm" href={detail.website_url} target="_blank" rel="noreferrer">
                    <Globe size={14} /> Visit Website
                  </a>
                )}
                {detail.maps_url && (
                  <a className="btn btn-secondary btn-sm" href={detail.maps_url} target="_blank" rel="noreferrer">
                    <ExternalLink size={14} /> Business Profile
                  </a>
                )}
              </div>

              {/* Business Information */}
              <div className="detail-section">
                <h4>Business Information</h4>
                <div className="kv-grid">
                  <div className="kv-item">
                    <span>Category</span>
                    <strong>{detail.category || '—'}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Location</span>
                    <strong>{[detail.city, detail.country].filter(Boolean).join(', ') || '—'}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Address</span>
                    <strong>{detail.address || '—'}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Phone</span>
                    <strong>{detail.phone ? <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}><Phone size={13} />{detail.phone}</span> : 'Not listed'}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Website</span>
                    <strong>{detail.website_url || 'No website identified'}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Rating / Reviews</span>
                    <strong>
                      {detail.rating ? (
                        <span style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                          <Star size={13} color="#F59E0B" /> {detail.rating} ({detail.review_count || 0} reviews)
                        </span>
                      ) : 'Not available'}
                    </strong>
                  </div>
                </div>
              </div>

              {/* Digital Presence Analysis */}
              <div className="detail-section">
                <h4>Digital Presence Analysis</h4>
                <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 12 }}>
                  <span className={`badge ${isNoWebsite ? 'badge-blue' : detail.website_status === 'Website Needs Improvement' ? 'badge-amber' : 'badge-neutral'}`}>
                    {detail.website_status}
                  </span>
                  <span className="badge badge-neutral">CRM Status: {detail.lead_status}</span>
                  <span className="badge badge-neutral">Priority: {detail.priority}</span>
                </div>

                {detail.verification && (
                  <div className="kv-grid" style={{ marginBottom: 12 }}>
                    <div className="kv-item">
                      <span>Verification Status</span>
                      <strong>{detail.verification.status}</strong>
                    </div>
                    <div className="kv-item">
                      <span>SSL Valid</span>
                      <strong>{detail.verification.ssl_valid ? 'Yes' : 'No'}</strong>
                    </div>
                    {detail.verification.http_status_code && (
                      <div className="kv-item">
                        <span>HTTP Status</span>
                        <strong>{detail.verification.http_status_code}</strong>
                      </div>
                    )}
                    {detail.verification.response_time_ms !== null && detail.verification.response_time_ms !== undefined && (
                      <div className="kv-item">
                        <span>Response Time</span>
                        <strong>{Math.round(detail.verification.response_time_ms)} ms</strong>
                      </div>
                    )}
                  </div>
                )}

                {detail.audit ? (
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                    <ScoreBar label="Performance" value={detail.audit.performance_score} />
                    <ScoreBar label="SEO" value={detail.audit.seo_score} />
                    <ScoreBar label="Accessibility" value={detail.audit.accessibility_score} />
                    <ScoreBar label="Best Practices" value={detail.audit.best_practices_score} />
                    {detail.audit.top_problems && detail.audit.top_problems.length > 0 && (
                      <div style={{ marginTop: 8 }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 700, marginBottom: 6 }}>Identified Issues</div>
                        <ul style={{ margin: 0, paddingLeft: 18, fontSize: '0.82rem', color: '#475569', display: 'flex', flexDirection: 'column', gap: 4 }}>
                          {detail.audit.top_problems.map((p, i) => <li key={i}>{p}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="alert-box alert-info">
                    <ShieldCheck size={16} style={{ flexShrink: 0, marginTop: 2 }} />
                    <span>
                      {isNoWebsite
                        ? 'Website Opportunity Identified: No website was identified for this business in the available data.'
                        : 'Audit Not Available: Run an audit to inspect performance, SEO, and mobile readiness.'}
                    </span>
                  </div>
                )}
              </div>

              {/* Lead Opportunity */}
              <div className="detail-section">
                <h4>Lead Opportunity</h4>
                <p style={{ margin: '0 0 10px', fontSize: '0.875rem', lineHeight: 1.6, color: '#334155' }}>
                  {detail.qualification_reason || 'No qualification rationale recorded.'}
                </p>
                <div className="kv-grid">
                  <div className="kv-item">
                    <span>Target Service</span>
                    <strong>{detail.agency_service}</strong>
                  </div>
                  <div className="kv-item">
                    <span>Classification</span>
                    <strong>{detail.classification_category}</strong>
                  </div>
                </div>
                {detail.potential_services && detail.potential_services.length > 0 && (
                  <div style={{ marginTop: 10, display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                    {detail.potential_services.map((s, i) => (
                      <span className="badge badge-blue" key={i}>{s}</span>
                    ))}
                  </div>
                )}
              </div>

              {/* Recommended Next Action */}
              <div className="detail-section" style={{ background: '#EFF6FF', borderColor: '#DBEAFE' }}>
                <h4 style={{ color: '#1E40AF' }}>Recommended Next Action</h4>
                <p style={{ margin: 0, fontSize: '0.85rem', color: '#1E3A8A', lineHeight: 1.55, display: 'flex', alignItems: 'flex-start', gap: 8 }}>
                  <CheckCircle2 size={16} style={{ flexShrink: 0, marginTop: 2 }} />
                  <span>
                    {isNoWebsite
                      ? 'This business may benefit from a professional website because no website was identified in the available business data. Approve the lead to prepare an outreach draft.'
                      : detail.audit && detail.audit.top_problems && detail.audit.top_problems.length > 0
                        ? 'This business has identifiable technical or SEO improvement opportunities. Review the audit report and approve the lead to generate tailored outreach.'
                        : 'Review business details and approve this lead when ready to draft personalized outreach.'}
                  </span>
                </p>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
