import { useEffect, useMemo, useState } from 'react'
import {
  Search,
  MapPin,
  Phone,
  Globe,
  ExternalLink,
  Mail,
  XCircle,
  Eye,
  Activity,
  RotateCcw,
  AlertTriangle,
  Star,
  Loader2,
  Calendar,
} from 'lucide-react'
import { api } from '../api/client'

export function LeadsView({ filters, setFilters, onResetFilters, onSelectLead, onNavigate, notify, refreshKey }) {
  const [leads, setLeads] = useState([])
  const [cities, setCities] = useState([])
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  const {
    searchQuery,
    city,
    category,
    websiteStatus,
    priority,
    targetDate,
    sortBy,
  } = filters

  const updateFilter = (field, value) => {
    setFilters((prev) => ({ ...prev, [field]: value }))
  }

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [leadsRes, overviewRes] = await Promise.all([
        api.getLeads({
          city: city !== 'All' ? city : undefined,
          category: category !== 'All' ? category : undefined,
          priority: priority !== 'All' ? priority : undefined,
          target_date: targetDate || undefined,
          limit: 300,
        }),
        api.getOverview(),
      ])
      setLeads(leadsRes.leads || [])
      setCities(overviewRes.cities || [])
      setCategories(overviewRes.categories || [])
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [city, category, priority, targetDate, refreshKey])

  const filtered = useMemo(() => {
    let list = [...leads]
    if (websiteStatus !== 'All') {
      list = list.filter((l) => l.website_status === websiteStatus)
    }
    if (searchQuery.trim()) {
      const q = searchQuery.trim().toLowerCase()
      list = list.filter((l) => (l.business_name || '').toLowerCase().includes(q))
    }
    if (sortBy === 'score_desc') list.sort((a, b) => (b.lead_score || 0) - (a.lead_score || 0))
    if (sortBy === 'score_asc') list.sort((a, b) => (a.lead_score || 0) - (b.lead_score || 0))
    if (sortBy === 'newest') list.sort((a, b) => (b.created_at || '').localeCompare(a.created_at || ''))
    return list
  }, [leads, websiteStatus, searchQuery, sortBy])

  const stats = useMemo(() => ({
    total: filtered.length,
    noWeb: filtered.filter((l) => l.website_status === 'No Website Found').length,
    needsImp: filtered.filter((l) => l.website_status === 'Website Needs Improvement').length,
    qualified: filtered.filter((l) => (l.lead_score || 0) >= 60).length,
  }), [filtered])

  const clearFilters = () => {
    onResetFilters()
  }

  const handleApprove = async (leadId) => {
    setBusyId(leadId)
    try {
      await api.approveLead(leadId)
      notify('Lead approved — personalized outreach draft created.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleReject = async (leadId) => {
    setBusyId(leadId)
    try {
      await api.rejectLead(leadId)
      notify('Lead rejected and marked as Lost.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const handleAudit = async (leadId) => {
    setBusyId(leadId)
    try {
      await api.runAudit(leadId)
      notify('Website audit completed.')
      await loadData()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Your Qualified Business Leads</h1>
          <p>Explore businesses with potential digital improvement opportunities. Email drafts are generated only after your approval.</p>
        </div>
        <button className="btn btn-primary" onClick={() => onNavigate('discover')}>
          <Search size={15} /> Find More Leads
        </button>
      </div>

      {/* Summary Stats */}
      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-card-top"><span>Matching Leads</span></div>
          <div className="stat-value">{stats.total}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-top"><span>No Website Found</span></div>
          <div className="stat-value">{stats.noWeb}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-top"><span>Needs Improvement</span></div>
          <div className="stat-value">{stats.needsImp}</div>
        </div>
        <div className="stat-card">
          <div className="stat-card-top"><span>Qualified (60+)</span></div>
          <div className="stat-value">{stats.qualified}</div>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="filter-bar">
        <div className="field-group">
          <label className="field-label" htmlFor="filter-q">Search Business</label>
          <input
            id="filter-q"
            className="input"
            placeholder="Search by business name..."
            value={searchQuery}
            onChange={(e) => updateFilter('searchQuery', e.target.value)}
          />
        </div>
        <div className="field-group">
          <label className="field-label" htmlFor="filter-city">Location</label>
          <select id="filter-city" className="select" value={city} onChange={(e) => updateFilter('city', e.target.value)}>
            <option value="All">All Locations</option>
            {cities.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="field-group">
          <label className="field-label" htmlFor="filter-cat">Category</label>
          <select id="filter-cat" className="select" value={category} onChange={(e) => updateFilter('category', e.target.value)}>
            <option value="All">All Categories</option>
            {categories.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
        <div className="field-group">
          <label className="field-label" htmlFor="filter-web">Website Status</label>
          <select id="filter-web" className="select" value={websiteStatus} onChange={(e) => updateFilter('websiteStatus', e.target.value)}>
            <option value="All">All Statuses</option>
            <option value="No Website Found">No Website Found</option>
            <option value="Existing Website">Existing Website</option>
            <option value="Website Needs Improvement">Website Needs Improvement</option>
          </select>
        </div>
        <div className="field-group">
          <label className="field-label" htmlFor="filter-date">Discovery Date</label>
          <input
            id="filter-date"
            type="date"
            className="input"
            value={targetDate}
            onChange={(e) => updateFilter('targetDate', e.target.value)}
          />
        </div>
        <button className="btn btn-secondary" onClick={clearFilters} title="Clear all filters" style={{ height: 40 }}>
          <RotateCcw size={14} /> Clear
        </button>
      </div>

      {/* Sub-toolbar for Priority & Sort */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14, flexWrap: 'wrap', gap: 10 }}>
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span style={{ fontSize: '0.8rem', color: '#64748B', fontWeight: 500 }}>Priority:</span>
          {['All', 'High Priority', 'Medium Priority', 'Low Priority'].map((p) => (
            <button key={p} className={`chip ${priority === p ? 'selected' : ''}`} style={{ padding: '4px 10px', fontSize: '0.75rem' }} onClick={() => updateFilter('priority', p)}>
              {p}
            </button>
          ))}
        </div>
        <select className="select" style={{ width: 180, padding: '6px 10px', fontSize: '0.8rem' }} value={sortBy} onChange={(e) => updateFilter('sortBy', e.target.value)}>
          <option value="score_desc">Sort: Highest Score</option>
          <option value="score_asc">Sort: Lowest Score</option>
          <option value="newest">Sort: Most Recent</option>
        </select>
      </div>

      {error && (
        <div className="alert-box alert-error" style={{ marginBottom: 16 }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          {[1, 2, 3].map((i) => <div key={i} className="skeleton" style={{ height: 128 }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon"><Search size={22} /></div>
          <h3>No Matching Businesses Found</h3>
          <p>Try adjusting your location, industry, discovery date, or search requirements.</p>
          <div style={{ display: 'flex', gap: 10, justifyContent: 'center' }}>
            <button className="btn btn-secondary" onClick={clearFilters}>Clear Filters</button>
            <button className="btn btn-primary" onClick={() => onNavigate('discover')}>Find Business Leads</button>
          </div>
        </div>
      ) : (
        <div className="leads-grid">
          {filtered.map((lead) => {
            const isBusy = busyId === lead.lead_id
            const webBadgeClass =
              lead.website_status === 'No Website Found' ? 'badge-blue'
                : lead.website_status === 'Website Needs Improvement' ? 'badge-amber'
                  : 'badge-neutral'
            const scoreBadgeClass = (lead.lead_score || 0) >= 80 ? 'badge-green' : (lead.lead_score || 0) >= 60 ? 'badge-blue' : 'badge-neutral'

            return (
              <div className="lead-item" key={lead.lead_id}>
                <div className="lead-item-top">
                  <div style={{ minWidth: 0 }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap', marginBottom: 4 }}>
                      <h3 className="lead-item-title" style={{ margin: 0 }}>{lead.business_name}</h3>
                      {lead.created_at && (
                        <span className="badge badge-neutral" style={{ fontSize: '0.72rem', fontWeight: 500 }}>
                          <Calendar size={11} />
                          {new Date(lead.created_at).toLocaleDateString('en-IN', {
                            day: '2-digit',
                            month: 'short',
                            year: 'numeric',
                          })}
                        </span>
                      )}
                    </div>
                    <div className="lead-meta-row">
                      <span className="lead-meta-item">{lead.category || 'Local Business'}</span>
                      <span className="lead-meta-item"><MapPin size={13} /> {lead.city || '—'}</span>
                      {lead.phone && <span className="lead-meta-item"><Phone size={13} /> {lead.phone}</span>}
                      {lead.rating && (
                        <span className="lead-meta-item">
                          <Star size={13} color="#F59E0B" /> {lead.rating} ({lead.review_count || 0} reviews)
                        </span>
                      )}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', alignItems: 'center' }}>
                    <span className={`badge ${webBadgeClass}`}>{lead.website_status}</span>
                    <span className={`badge ${scoreBadgeClass}`}>{Math.round(lead.lead_score || 0)}/100</span>
                    <span className="badge badge-neutral">{lead.lead_status}</span>
                  </div>
                </div>

                {lead.qualification_reason && (
                  <p className="lead-reason">{lead.qualification_reason}</p>
                )}

                <div className="lead-actions">
                  <button className="btn btn-secondary btn-sm" onClick={() => onSelectLead(lead.lead_id)}>
                    <Eye size={14} /> View Details
                  </button>
                  {lead.lead_status !== 'Lost' && (
                    <button className="btn btn-primary btn-sm" disabled={isBusy} onClick={() => handleApprove(lead.lead_id)}>
                      {isBusy ? <Loader2 size={14} className="spin" /> : <Mail size={14} />}
                      {lead.has_draft ? 'Regenerate Outreach' : 'Approve & Generate Outreach'}
                    </button>
                  )}
                  {lead.website_url && (
                    <button className="btn btn-secondary btn-sm" disabled={isBusy} onClick={() => handleAudit(lead.lead_id)}>
                      <Activity size={14} /> {lead.has_audit ? 'Re-audit' : 'Generate Audit'}
                    </button>
                  )}
                  {lead.lead_status !== 'Lost' && (
                    <button className="btn btn-danger-outline btn-sm" disabled={isBusy} onClick={() => handleReject(lead.lead_id)}>
                      <XCircle size={14} /> Reject
                    </button>
                  )}
                  {lead.website_url && (
                    <a className="btn btn-ghost btn-sm" href={lead.website_url} target="_blank" rel="noreferrer">
                      <Globe size={14} /> Visit Website
                    </a>
                  )}
                  {lead.maps_url && (
                    <a className="btn btn-ghost btn-sm" href={lead.maps_url} target="_blank" rel="noreferrer">
                      <ExternalLink size={14} /> Business Profile
                    </a>
                  )}
                </div>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
