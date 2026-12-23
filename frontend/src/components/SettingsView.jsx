import { useEffect, useState } from 'react'
import { CheckCircle2, Info, AlertTriangle, KeyRound, Save, Loader2, Lock } from 'lucide-react'
import { api } from '../api/client'

export function SettingsView({ authUser, onOpenAuth, onKeysUpdated, notify }) {
  const [settings, setSettings] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  const [agencyName, setAgencyName] = useState('')
  const [placesKey, setPlacesKey] = useState('')
  const [openaiKey, setOpenaiKey] = useState('')
  const [pagespeedKey, setPagespeedKey] = useState('')

  const loadSettings = () => {
    setLoading(true)
    api.getSettings()
      .then((res) => {
        setSettings(res)
        setAgencyName(res.agency_name || '')
      })
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadSettings()
  }, [authUser])

  const handleSaveKeys = async (e) => {
    e.preventDefault()
    if (saving) return
    setSaving(true)
    setError('')
    try {
      const payload = { agency_name: agencyName }
      if (placesKey.trim()) payload.google_places_api_key = placesKey.trim()
      if (openaiKey.trim()) payload.openai_api_key = openaiKey.trim()
      if (pagespeedKey.trim()) payload.google_pagespeed_api_key = pagespeedKey.trim()

      await api.saveUserKeys(payload)
      setPlacesKey('')
      setOpenaiKey('')
      setPagespeedKey('')
      notify && notify('API keys and workspace settings saved.')
      loadSettings()
      onKeysUpdated && onKeysUpdated()
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>Settings &amp; Integrations</h1>
          <p>Active API integration modes, Free Public Demo status, and agency API key configuration (BYOK).</p>
        </div>
        {settings && (
          <span className={`badge ${settings.integrations?.google_places?.configured ? 'badge-green' : 'badge-blue'}`}>
            {settings.active_mode}
          </span>
        )}
      </div>

      {error && (
        <div className="alert-box alert-error" style={{ marginBottom: 16 }}>
          <AlertTriangle size={16} />
          <span>{error}</span>
        </div>
      )}

      {loading ? (
        <div className="skeleton" style={{ height: 220 }} />
      ) : settings && (
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="panel">
            <div className="panel-header">
              <h3>Integration Status</h3>
            </div>
            <div className="panel-pad grid-3" style={{ gap: 16 }}>
              {Object.entries(settings.integrations || {}).map(([key, info]) => (
                <div key={key} style={{ padding: 16, border: '1px solid #E2E8F0', borderRadius: 10, background: '#F8FAFC' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                    <strong style={{ fontSize: '0.9rem' }}>{info.label}</strong>
                    {info.configured ? <CheckCircle2 size={16} color="#16A34A" /> : <Info size={16} color="#2563EB" />}
                  </div>
                  <span className={`badge ${info.configured ? 'badge-green' : 'badge-blue'}`}>{info.mode}</span>
                </div>
              ))}
            </div>
          </div>

          {/* BYOK API Keys Section */}
          <div className="panel">
            <div className="panel-header">
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <KeyRound size={17} color="#2563EB" />
                <h3>Agency API Key Configuration (BYOK)</h3>
              </div>
              {authUser ? (
                <span className="badge badge-green">Signed in as {authUser.email}</span>
              ) : (
                <span className="badge badge-blue">Free Demo Mode</span>
              )}
            </div>
            <div className="panel-pad">
              {!authUser ? (
                <div className="alert-box alert-info" style={{ justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                    <Lock size={16} />
                    <span>
                      You are currently in <strong>Free Demo Mode</strong> (using zero-key Public Search). Sign in to save your own Google Places or OpenAI API keys for full live agency mode.
                    </span>
                  </div>
                  <button className="btn btn-primary btn-sm" onClick={onOpenAuth}>
                    Sign In / Create Account
                  </button>
                </div>
              ) : (
                <form onSubmit={handleSaveKeys} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div className="grid-2" style={{ gap: 14 }}>
                    <div className="field-group">
                      <label className="field-label" htmlFor="byok-agency">Agency Name</label>
                      <input
                        id="byok-agency"
                        className="input"
                        value={agencyName}
                        onChange={(e) => setAgencyName(e.target.value)}
                      />
                    </div>
                    <div className="field-group">
                      <label className="field-label" htmlFor="byok-places">
                        Google Places API Key {authUser.has_places_key && <span style={{ color: '#16A34A' }}>(Saved)</span>}
                      </label>
                      <input
                        id="byok-places"
                        type="password"
                        className="input"
                        placeholder={authUser.has_places_key ? '•••••••••••••••• (enter new key to replace)' : 'AIzaSy... (optional)'}
                        value={placesKey}
                        onChange={(e) => setPlacesKey(e.target.value)}
                      />
                    </div>
                    <div className="field-group">
                      <label className="field-label" htmlFor="byok-openai">
                        OpenAI API Key {authUser.has_openai_key && <span style={{ color: '#16A34A' }}>(Saved)</span>}
                      </label>
                      <input
                        id="byok-openai"
                        type="password"
                        className="input"
                        placeholder={authUser.has_openai_key ? '•••••••••••••••• (enter new key to replace)' : 'sk-... (optional)'}
                        value={openaiKey}
                        onChange={(e) => setOpenaiKey(e.target.value)}
                      />
                    </div>
                    <div className="field-group">
                      <label className="field-label" htmlFor="byok-pagespeed">
                        Google PageSpeed API Key {authUser.has_pagespeed_key && <span style={{ color: '#16A34A' }}>(Saved)</span>}
                      </label>
                      <input
                        id="byok-pagespeed"
                        type="password"
                        className="input"
                        placeholder={authUser.has_pagespeed_key ? '•••••••••••••••• (enter new key to replace)' : 'AIzaSy... (optional)'}
                        value={pagespeedKey}
                        onChange={(e) => setPagespeedKey(e.target.value)}
                      />
                    </div>
                  </div>
                  <div style={{ display: 'flex', justifyContent: 'flex-end' }}>
                    <button type="submit" className="btn btn-primary" disabled={saving}>
                      {saving ? <Loader2 size={15} className="spin" /> : <Save size={15} />}
                      Save Configuration
                    </button>
                  </div>
                </form>
              )}
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <h3>Workspace Profile</h3>
            </div>
            <div className="panel-pad">
              <div className="kv-grid">
                <div className="kv-item"><span>Platform</span><strong>{settings.app_name}</strong></div>
                <div className="kv-item"><span>Agency Name</span><strong>{settings.agency_name}</strong></div>
                <div className="kv-item"><span>Operator</span><strong>{settings.sender_name}</strong></div>
                <div className="kv-item"><span>Email</span><strong>{settings.sender_email}</strong></div>
                <div className="kv-item"><span>Website</span><strong>{settings.agency_website}</strong></div>
                <div className="kv-item"><span>Database</span><strong>{settings.database_url}</strong></div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
