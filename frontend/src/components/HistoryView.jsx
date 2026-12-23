import { useEffect, useState } from 'react'
import { History, AlertTriangle, Search } from 'lucide-react'
import { api } from '../api/client'

export function HistoryView({ onNavigate, refreshKey }) {
  const [campaigns, setCampaigns] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setLoading(true)
    api.getCampaigns()
      .then((res) => { if (active) setCampaigns(res.campaigns || []) })
      .catch((err) => { if (active) setError(err.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [refreshKey])

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Search History</h1>
          <p>Log of business discovery runs executed inside LeadSquad AI.</p>
        </div>
        <button className="btn btn-primary" onClick={() => onNavigate('discover')}>
          <Search size={15} /> New Search
        </button>
      </div>

      {error && (
        <div className="alert-box alert-error" style={{ marginBottom: 16 }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="skeleton" style={{ height: 220 }} />
      ) : campaigns.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon"><History size={22} /></div>
          <h3>No Search Runs Logged Yet</h3>
          <p>Every new lead discovery run executed from the workspace is automatically recorded here.</p>
          <button className="btn btn-primary" onClick={() => onNavigate('discover')}>
            Start First Search
          </button>
        </div>
      ) : (
        <div className="panel">
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Search Run</th>
                  <th>Location</th>
                  <th>Service</th>
                  <th>Discovered</th>
                  <th>Qualified</th>
                  <th>Status</th>
                  <th>Date</th>
                </tr>
              </thead>
              <tbody>
                {campaigns.map((c) => (
                  <tr key={c.id}>
                    <td><strong>{c.name}</strong></td>
                    <td>{c.target_location}</td>
                    <td>{c.agency_service}</td>
                    <td>{c.leads_discovered}</td>
                    <td>{c.leads_qualified}</td>
                    <td><span className={`badge ${c.status === 'Completed' ? 'badge-green' : 'badge-neutral'}`}>{c.status}</span></td>
                    <td style={{ color: '#64748B', fontSize: '0.8rem' }}>
                      {c.created_at ? new Date(c.created_at).toLocaleString() : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}
