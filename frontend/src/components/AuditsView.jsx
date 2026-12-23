import { useEffect, useState } from 'react'
import { Activity, CheckCircle2, XCircle, Globe, AlertTriangle, ShieldCheck } from 'lucide-react'
import { api } from '../api/client'

function MetricRing({ label, score }) {
  const valid = score !== null && score !== undefined
  const num = valid ? Math.round(score) : 0
  const color = !valid ? '#94A3B8' : num >= 75 ? '#16A34A' : num >= 50 ? '#F59E0B' : '#DC2626'
  return (
    <div style={{ padding: 14, background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: 10, display: 'flex', flexDirection: 'column', gap: 6 }}>
      <div style={{ fontSize: '0.75rem', fontWeight: 600, color: '#64748B' }}>{label}</div>
      <div style={{ fontSize: '1.4rem', fontWeight: 800, color }}>{valid ? `${num}/100` : 'N/A'}</div>
      <div className="score-bar-track">
        <div className="score-bar-fill" style={{ width: `${valid ? num : 0}%`, background: color }} />
      </div>
    </div>
  )
}

function CheckBadge({ label, ok }) {
  return (
    <span className={`badge ${ok ? 'badge-green' : 'badge-neutral'}`}>
      {ok ? <CheckCircle2 size={12} /> : <XCircle size={12} />}
      {label}
    </span>
  )
}

export function AuditsView({ onNavigate, refreshKey }) {
  const [audits, setAudits] = useState([])
  const [noWebLeads, setNoWebLeads] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    Promise.all([api.getAudits(), api.getLeads({ limit: 300 })])
      .then(([auditRes, leadRes]) => {
        if (!active) return
        setAudits(auditRes.audits || [])
        setNoWebLeads((leadRes.leads || []).filter((l) => l.website_status === 'No Website Found'))
      })
      .catch((err) => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [refreshKey])

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Business Digital Presence Audit</h1>
          <p>Technical website performance, SEO metadata, mobile readiness, and no-website opportunity reports.</p>
        </div>
        <button className="btn btn-secondary" onClick={() => onNavigate('leads')}>
          Inspect Leads
        </button>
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
      ) : (
        <>
          {audits.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 18, marginBottom: 28 }}>
              {audits.map((a) => (
                <div className="panel" key={a.id}>
                  <div className="panel-header">
                    <div>
                      <h3 style={{ marginBottom: 2 }}>{a.business_name}</h3>
                      <div style={{ fontSize: '0.78rem', color: '#64748B', display: 'flex', gap: 10, flexWrap: 'wrap' }}>
                        <span>{a.category}</span>
                        <span>{a.city}</span>
                        {a.website_url && (
                          <a href={a.website_url} target="_blank" rel="noreferrer" style={{ color: '#2563EB', display: 'inline-flex', alignItems: 'center', gap: 4 }}>
                            <Globe size={12} /> {a.website_url}
                          </a>
                        )}
                      </div>
                    </div>
                    <span className="badge badge-blue">Device: {a.tested_device || 'mobile'}</span>
                  </div>
                  <div className="panel-pad" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
                    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12 }}>
                      <MetricRing label="Performance" score={a.performance_score} />
                      <MetricRing label="SEO" score={a.seo_score} />
                      <MetricRing label="Accessibility" score={a.accessibility_score} />
                      <MetricRing label="Best Practices" score={a.best_practices_score} />
                    </div>

                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      <CheckBadge label="SSL / HTTPS" ok={a.has_ssl} />
                      <CheckBadge label="Mobile Viewport" ok={a.has_viewport} />
                      <CheckBadge label="Meta Title" ok={a.has_meta_title} />
                      <CheckBadge label="Meta Description" ok={a.has_meta_description} />
                      <CheckBadge label="H1 Tag" ok={a.has_h1} />
                      <CheckBadge label="Schema Markup" ok={a.has_schema_markup} />
                      <CheckBadge label="Sitemap" ok={a.has_sitemap} />
                      <CheckBadge label="Contact Form" ok={a.has_contact_form} />
                    </div>

                    {a.top_problems && a.top_problems.length > 0 && (
                      <div style={{ background: '#F8FAFC', border: '1px solid #E2E8F0', borderRadius: 8, padding: 14 }}>
                        <div style={{ fontSize: '0.78rem', fontWeight: 700, marginBottom: 8, color: '#0F172A' }}>
                          Verified Technical Issues
                        </div>
                        <ul style={{ margin: 0, paddingLeft: 18, fontSize: '0.84rem', color: '#475569', display: 'flex', flexDirection: 'column', gap: 4 }}>
                          {a.top_problems.map((p, idx) => <li key={idx}>{p}</li>)}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="empty-state" style={{ marginBottom: 24 }}>
              <div className="empty-state-icon"><Activity size={22} /></div>
              <h3>Audit Not Available</h3>
              <p>Additional website information is required before a technical audit can be generated.</p>
            </div>
          )}

          {/* No-Website Opportunity Reports */}
          {noWebLeads.length > 0 && (
            <div className="panel">
              <div className="panel-header">
                <h3>No-Website Opportunity Reports ({noWebLeads.length})</h3>
                <span className="badge badge-blue">Category A Opportunities</span>
              </div>
              <div className="panel-pad" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {noWebLeads.map((l) => (
                  <div key={l.lead_id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, padding: '12px 14px', border: '1px solid #E2E8F0', borderRadius: 8, flexWrap: 'wrap' }}>
                    <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                      <ShieldCheck size={18} color="#2563EB" />
                      <div>
                        <div style={{ fontWeight: 600, fontSize: '0.9rem' }}>{l.business_name}</div>
                        <div style={{ fontSize: '0.78rem', color: '#64748B' }}>
                          {l.category} · {l.city} — No website identified in available business data.
                        </div>
                      </div>
                    </div>
                    <span className="badge badge-blue">Opportunity Score: {Math.round(l.lead_score || 0)}/100</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  )
}
