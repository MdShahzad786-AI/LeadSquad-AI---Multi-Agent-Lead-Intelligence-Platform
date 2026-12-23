import {
  Search,
  CheckCircle2,
  Loader2,
  Clock,
  AlertTriangle,
  ArrowRight,
  Globe,
  RotateCcw,
} from 'lucide-react'
import { api } from '../api/client'

const CATEGORY_PRESETS = [
  'Restaurants',
  'Dental Clinics',
  'Gyms & Fitness',
  'Real Estate Agencies',
  'Salons & Spas',
  'Cafes & Bakeries',
  'Hotels',
  'Law Firms',
  'Medical Clinics',
  'Automotive Businesses',
]

const RADIUS_OPTIONS = [
  { label: 'Optional (Default)', value: '' },
  { label: 'Within 3 km', value: '3' },
  { label: 'Within 5 km', value: '5' },
  { label: 'Within 10 km', value: '10' },
  { label: 'Within 15 km', value: '15' },
  { label: 'Within 25 km', value: '25' },
  { label: 'Within 50 km', value: '50' },
]

const SERVICE_OPTIONS = [
  'Website Design & Development',
  'Website Redesign',
  'SEO Services',
  'Digital Marketing',
  'Social Media Management',
  'Google Business Profile Optimization',
]

const PIPELINE_STAGES = [
  { id: 1, title: 'Understanding Search Requirements', desc: 'Validating category, target location, and service criteria.' },
  { id: 2, title: 'Discovering Local Businesses', desc: 'Lead Discovery Agent queries configured business data sources.' },
  { id: 3, title: 'Checking Website Availability', desc: 'Website Verification Agent probes live URLs, HTTP status, and SSL.' },
  { id: 4, title: 'Classifying Digital Presence', desc: 'Classification Agent groups businesses into Category A, B, or C.' },
  { id: 5, title: 'Analyzing Website Performance & SEO', desc: 'Website Audit Agent runs PageSpeed and on-page technical checks.' },
  { id: 6, title: 'Qualifying & Scoring Opportunities', desc: 'Qualification and Scoring Agents assign explainable 0–100 scores.' },
]

export function DiscoverView({ state, setState, onReset, onDiscoveryComplete, onSelectLead, notify }) {
  const {
    categoryInput,
    location,
    selectedService,
    requirements,
    totalLimit,
    websiteStatusFilter,
    minRating,
    searchRadiusKm = '',
    running,
    error,
    result,
    stageState,
  } = state

  const updateField = (field, value) => {
    setState((prev) => ({ ...prev, [field]: value }))
  }

  const parsedCategories = categoryInput
    .split(',')
    .map((c) => c.trim())
    .filter(Boolean)

  const toggleCategoryPreset = (preset) => {
    const exists = parsedCategories.some((c) => c.toLowerCase() === preset.toLowerCase())
    const next = exists
      ? parsedCategories.filter((c) => c.toLowerCase() !== preset.toLowerCase())
      : [...parsedCategories, preset]
    updateField('categoryInput', next.join(', '))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (running) return
    const trimmedLoc = location.trim()
    if (!trimmedLoc) {
      updateField('error', 'Please enter a target location (e.g. Dubai, UAE or Jamshedpur, India).')
      return
    }
    const categories = categoryInput
      .split(',')
      .map((c) => c.trim())
      .filter(Boolean)
    if (categories.length === 0) {
      updateField('error', 'Please enter at least one business category (e.g. Restaurants, Dental Clinics).')
      return
    }

    setState((prev) => ({
      ...prev,
      error: '',
      result: null,
      running: true,
      stageState: 'running',
    }))

    try {
      const payload = {
        location: trimmedLoc,
        agency_service: selectedService,
        categories,
        total_limit: Number(totalLimit) || 10,
        min_rating: minRating ? Number(minRating) : null,
        website_status_filter: websiteStatusFilter === 'All Leads' ? null : websiteStatusFilter,
        search_radius_km: searchRadiusKm ? Number(searchRadiusKm) : null,
      }
      const res = await api.discoverLeads(payload)
      setState((prev) => ({
        ...prev,
        result: res,
        stageState: 'completed',
        running: false,
      }))
      notify(`Discovery complete: ${res.total_discovered} businesses analyzed.`)
      onDiscoveryComplete && onDiscoveryComplete(res)
    } catch (err) {
      setState((prev) => ({
        ...prev,
        stageState: 'failed',
        error: err.message || 'Unable to complete lead discovery.',
        running: false,
      }))
    }
  }

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Find Your Next Business Opportunity</h1>
          <p>Tell LeadSquad AI which businesses you&apos;re looking for, and let your AI agents discover relevant prospects.</p>
        </div>
        {(categoryInput || location || requirements || result) && (
          <button
            type="button"
            className="btn btn-secondary btn-sm"
            disabled={running}
            onClick={onReset}
          >
            <RotateCcw size={14} /> Clear Form
          </button>
        )}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 0.8fr', gap: 24, alignItems: 'start' }} className="discover-layout">
        {/* Form Panel */}
        <form className="panel panel-pad" onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="field-group">
            <label className="field-label" htmlFor="target-category">What Type of Businesses Are You Targeting?</label>
            <div className="chip-group" style={{ marginBottom: 6 }}>
              {CATEGORY_PRESETS.map((preset) => {
                const isSelected = parsedCategories.some((c) => c.toLowerCase() === preset.toLowerCase())
                return (
                  <button
                    type="button"
                    key={preset}
                    className={`chip ${isSelected ? 'selected' : ''}`}
                    onClick={() => toggleCategoryPreset(preset)}
                  >
                    {preset}
                  </button>
                )
              })}
            </div>
            <input
              id="target-category"
              className="input"
              placeholder="Click options above or type custom categories (e.g. Restaurants, Dental Clinics)"
              value={categoryInput}
              onChange={(e) => updateField('categoryInput', e.target.value)}
            />
            <span className="field-hint">Click to select multiple niches, or type your own separated by commas.</span>
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="target-location">Where Should We Find Businesses?</label>
            <input
              id="target-location"
              className="input"
              placeholder="e.g. Dubai, UAE or Jamshedpur, India"
              value={location}
              onChange={(e) => updateField('location', e.target.value)}
            />
          </div>

          <div className="field-group">
            <span className="field-label">What Services Do You Want to Offer?</span>
            <div className="chip-group">
              {SERVICE_OPTIONS.map((svc) => (
                <button
                  type="button"
                  key={svc}
                  className={`chip ${selectedService === svc ? 'selected' : ''}`}
                  onClick={() => updateField('selectedService', svc)}
                >
                  {svc}
                </button>
              ))}
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 12 }}>
            <div className="field-group">
              <label className="field-label" htmlFor="lead-limit">Max Leads</label>
              <input
                id="lead-limit"
                type="number"
                min={1}
                max={50}
                className="input"
                value={totalLimit}
                onChange={(e) => updateField('totalLimit', e.target.value)}
              />
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="search-radius">Search Radius (Optional)</label>
              <select
                id="search-radius"
                className="select"
                value={searchRadiusKm}
                onChange={(e) => updateField('searchRadiusKm', e.target.value)}
              >
                {RADIUS_OPTIONS.map((opt) => (
                  <option key={opt.label} value={opt.value}>{opt.label}</option>
                ))}
              </select>
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="web-filter">Website Filter (Optional)</label>
              <select
                id="web-filter"
                className="select"
                value={websiteStatusFilter}
                onChange={(e) => updateField('websiteStatusFilter', e.target.value)}
              >
                <option value="All Leads">All Leads</option>
                <option value="No Website">No Website</option>
                <option value="Website with Technical Issues">Website with Technical Issues</option>
                <option value="Modern Website">Modern Website</option>
              </select>
            </div>

            <div className="field-group">
              <label className="field-label" htmlFor="min-rating">Min Rating (Optional)</label>
              <input
                id="min-rating"
                type="number"
                min={0}
                max={5}
                step={0.1}
                placeholder="Any"
                className="input"
                value={minRating}
                onChange={(e) => updateField('minRating', e.target.value)}
              />
            </div>
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="lead-reqs">Additional Lead Requirements (Optional)</label>
            <textarea
              id="lead-reqs"
              className="textarea"
              placeholder="Describe your ideal business prospects or any additional requirements..."
              value={requirements}
              onChange={(e) => updateField('requirements', e.target.value)}
            />
          </div>

          {error && (
            <div className="alert-box alert-error">
              <AlertTriangle size={16} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
            <span style={{ fontSize: '0.78rem', color: '#64748B' }}>
              Email drafts remain gated until you manually approve a lead in the CRM.
            </span>
            <button type="submit" className="btn btn-primary btn-lg" disabled={running}>
              {running ? <Loader2 size={16} className="spin" /> : <Search size={16} />}
              {running ? 'Running AI Agents...' : 'Find Business Leads'}
            </button>
          </div>
        </form>

        {/* Agent Execution Panel */}
        <div className="panel">
          <div className="panel-header">
            <h3>AI Agent Execution Pipeline</h3>
            <span className={`badge ${stageState === 'running' ? 'badge-blue' : stageState === 'completed' ? 'badge-green' : stageState === 'failed' ? 'badge-red' : 'badge-neutral'}`}>
              {stageState === 'running' ? 'Running' : stageState === 'completed' ? 'Completed' : stageState === 'failed' ? 'Failed' : 'Ready'}
            </span>
          </div>
          <div className="panel-pad">
            <p style={{ margin: '0 0 18px', fontSize: '0.82rem', color: '#64748B' }}>
              {stageState === 'running'
                ? 'Multiple specialized agents are working together to discover and qualify potential business leads.'
                : stageState === 'completed'
                  ? 'Workflow finished. Review discovered prospects below or open All Leads.'
                  : stageState === 'failed'
                    ? 'Unable to complete lead discovery. Review the error message and try again.'
                    : 'Submit a target niche and location to execute the 6-stage discovery pipeline.'}
            </p>

            <div className="timeline">
              {PIPELINE_STAGES.map((st) => {
                const statusClass = stageState === 'running' ? 'running' : stageState === 'completed' ? 'completed' : stageState === 'failed' ? 'failed' : ''
                return (
                  <div className={`timeline-step ${statusClass}`} key={st.id}>
                    <div className="timeline-icon">
                      {stageState === 'running' ? <Loader2 size={13} className="spin" />
                        : stageState === 'completed' ? <CheckCircle2 size={14} />
                          : stageState === 'failed' ? <AlertTriangle size={13} />
                            : <Clock size={13} />}
                    </div>
                    <div className="timeline-content">
                      <h4>{st.title}</h4>
                      <p>{st.desc}</p>
                    </div>
                  </div>
                )
              })}
            </div>
          </div>
        </div>
      </div>

      {/* Results Preview */}
      {result && (
        <div className="panel" style={{ marginTop: 24 }}>
          <div className="panel-header">
            <h3>Discovery Run Results — {result.location}</h3>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              <span className="badge badge-blue">
                {result.data_source_mode === 'live_api'
                  ? 'Live Google Places API'
                  : result.data_source_mode === 'free_public_search'
                    ? 'Free Public Search'
                    : 'Demo Fallback'}
              </span>
              <span className="badge badge-neutral">Discovered: {result.total_discovered}</span>
              <span className="badge badge-green">Qualified: {result.total_qualified}</span>
              <span className="badge badge-blue">No Website: {result.no_website_count}</span>
            </div>
          </div>
          <div className="panel-pad">
            {result.leads && result.leads.length > 0 ? (
              <div className="leads-grid">
                {result.leads.map((lead) => (
                  <div className="lead-item" key={lead.lead_id}>
                    <div className="lead-item-top">
                      <div>
                        <h4 className="lead-item-title">{lead.business_name}</h4>
                        <div className="lead-meta-row">
                          <span>{lead.category}</span>
                          <span>{lead.city}</span>
                          {lead.website_url ? <span className="lead-meta-item"><Globe size={12} /> {lead.website_url}</span> : <span>No website found</span>}
                        </div>
                      </div>
                      <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                        <span className={`badge ${lead.website_status === 'No Website Found' ? 'badge-blue' : 'badge-amber'}`}>
                          {lead.website_status}
                        </span>
                        <span className="badge badge-neutral">Score {Math.round(lead.lead_score || 0)}/100</span>
                        <button className="btn btn-secondary btn-sm" onClick={() => onSelectLead(lead.lead_id)}>
                          View Details <ArrowRight size={13} />
                        </button>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state" style={{ border: 'none' }}>
                <h3>No Matching Businesses Found</h3>
                <p>Try adjusting your location, industry, or website filter requirements.</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
