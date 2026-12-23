import { useEffect, useState } from 'react'
import {
  Building2,
  Target,
  Globe,
  Activity,
  Mail,
  ArrowRight,
  Search,
  AlertTriangle,
  Plus,
} from 'lucide-react'
import { api } from '../api/client'

export function OverviewView({ onNavigate, onSelectLead, refreshKey }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    setError('')
    api.getOverview()
      .then((res) => { if (active) setData(res) })
      .catch((err) => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [refreshKey])

  const metrics = data?.metrics

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Welcome to LeadSquad AI</h1>
          <p>Your AI-powered business prospecting workspace.</p>
        </div>
        <button className="btn btn-primary" onClick={() => onNavigate('discover')}>
          <Plus size={16} />
          Start New Lead Search
        </button>
      </div>

      {error && (
        <div className="alert-box alert-error" style={{ marginBottom: 20 }}>
          <AlertTriangle size={16} />
          <span>Unable to load workspace overview: {error}</span>
        </div>
      )}

      {loading ? (
        <div className="stats-grid">
          {[1, 2, 3, 4].map((i) => <div key={i} className="skeleton" style={{ height: 104 }} />)}
        </div>
      ) : (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-card-top">
              <span>Discovered Businesses</span>
              <Building2 size={16} color="#2563EB" />
            </div>
            <div className="stat-value">{metrics?.total_businesses ?? 0}</div>
            <div className="stat-sub">Stored in workspace database</div>
          </div>

          <div className="stat-card">
            <div className="stat-card-top">
              <span>Qualified Leads</span>
              <Target size={16} color="#16A34A" />
            </div>
            <div className="stat-value">{metrics?.qualified_leads ?? 0}</div>
            <div className="stat-sub">{metrics?.high_priority_leads ?? 0} high priority</div>
          </div>

          <div className="stat-card">
            <div className="stat-card-top">
              <span>Website Opportunities</span>
              <Globe size={16} color="#F59E0B" />
            </div>
            <div className="stat-value">{metrics?.no_website_leads ?? 0}</div>
            <div className="stat-sub">{metrics?.existing_website_leads ?? 0} with existing websites</div>
          </div>

          <div className="stat-card">
            <div className="stat-card-top">
              <span>Audits &amp; Outreach</span>
              <Activity size={16} color="#2563EB" />
            </div>
            <div className="stat-value">{metrics?.audit_reports ?? 0}</div>
            <div className="stat-sub">{metrics?.outreach_drafts ?? 0} approved outreach drafts</div>
          </div>
        </div>
      )}

      {/* Recent High-Scoring Leads */}
      <div className="panel" style={{ marginBottom: 24 }}>
        <div className="panel-header">
          <h3>Recent Qualified Prospects</h3>
          <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('leads')}>
            View All Leads <ArrowRight size={14} />
          </button>
        </div>

        {loading ? (
          <div className="panel-pad"><div className="skeleton" style={{ height: 180 }} /></div>
        ) : data?.recent_leads?.length > 0 ? (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Business</th>
                  <th>Category</th>
                  <th>Location</th>
                  <th>Website Status</th>
                  <th>Score</th>
                  <th>Status</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {data.recent_leads.map((lead) => (
                  <tr key={lead.lead_id}>
                    <td><strong>{lead.business_name}</strong></td>
                    <td>{lead.category || '—'}</td>
                    <td>{lead.city || '—'}</td>
                    <td>
                      <span className={`badge ${lead.website_status === 'No Website Found' ? 'badge-blue' : lead.website_status === 'Website Needs Improvement' ? 'badge-amber' : 'badge-neutral'}`}>
                        {lead.website_status}
                      </span>
                    </td>
                    <td><strong>{Math.round(lead.lead_score || 0)}/100</strong></td>
                    <td><span className="badge badge-neutral">{lead.lead_status}</span></td>
                    <td style={{ textAlign: 'right' }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => onSelectLead(lead.lead_id)}>
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="panel-pad">
            <div className="empty-state" style={{ border: 'none', padding: '28px 16px' }}>
              <div className="empty-state-icon"><Search size={22} /></div>
              <h3>Your Next Business Opportunity Starts Here</h3>
              <p>Choose a business category and location to discover potential clients.</p>
              <button className="btn btn-primary" onClick={() => onNavigate('discover')}>
                Find Your First Leads
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Bottom 2-column summary: Recent Searches + API Usage */}
      <div className="grid-2">
        <div className="panel">
          <div className="panel-header">
            <h3>Recent Lead Searches</h3>
            <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('history')}>
              History <ArrowRight size={14} />
            </button>
          </div>
          <div className="panel-pad">
            {data?.recent_campaigns?.length > 0 ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {data.recent_campaigns.map((c) => (
                  <div key={c.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 12px', background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
                    <div>
                      <div style={{ fontSize: '0.85rem', fontWeight: 600 }}>{c.name}</div>
                      <div style={{ fontSize: '0.75rem', color: '#64748B' }}>{c.agency_service}</div>
                    </div>
                    <span className="badge badge-blue">{c.leads_discovered} found</span>
                  </div>
                ))}
              </div>
            ) : (
              <p style={{ margin: 0, fontSize: '0.85rem', color: '#64748B' }}>
                No search runs recorded yet. Start a new discovery run to track history here.
              </p>
            )}
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <h3>Integration Activity</h3>
            <button className="btn btn-ghost btn-sm" onClick={() => onNavigate('settings')}>
              Settings <ArrowRight size={14} />
            </button>
          </div>
          <div className="panel-pad" style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12 }}>
            <div style={{ padding: 14, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
              <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 600 }}>Places Calls</div>
              <div style={{ fontSize: '1.35rem', fontWeight: 800, marginTop: 4 }}>{data?.api_usage?.google_places ?? 0}</div>
            </div>
            <div style={{ padding: 14, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
              <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 600 }}>PageSpeed Audits</div>
              <div style={{ fontSize: '1.35rem', fontWeight: 800, marginTop: 4 }}>{data?.api_usage?.google_pagespeed ?? 0}</div>
            </div>
            <div style={{ padding: 14, background: '#F8FAFC', borderRadius: 8, border: '1px solid #E2E8F0' }}>
              <div style={{ fontSize: '0.72rem', color: '#64748B', fontWeight: 600 }}>OpenAI Calls</div>
              <div style={{ fontSize: '1.35rem', fontWeight: 800, marginTop: 4 }}>{data?.api_usage?.openai ?? 0}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
