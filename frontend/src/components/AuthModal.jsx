import { useState } from 'react'
import { X, Loader2, AlertTriangle, Lock } from 'lucide-react'
import { api, setStoredToken } from '../api/client'
import { BrandLogo } from './BrandLogo'

export function AuthModal({ onClose, onSuccess }) {
  const [mode, setMode] = useState('login') // 'login' | 'register'
  const [fullName, setFullName] = useState('')
  const [agencyName, setAgencyName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (loading) return
    setError('')
    setLoading(true)
    try {
      const res = mode === 'login'
        ? await api.login({ email, password })
        : await api.register({ full_name: fullName, email, password, agency_name: agencyName })
      setStoredToken(res.access_token)
      onSuccess(res.user)
    } catch (err) {
      setError(err.message || 'Authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 70,
        background: 'rgba(8, 13, 24, 0.65)',
        backdropFilter: 'blur(4px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 16,
      }}
      onClick={onClose}
      role="dialog"
      aria-modal="true"
      aria-label="Agency Sign In"
    >
      <div
        className="panel fade-in"
        style={{ width: '100%', maxWidth: 420, padding: 28, position: 'relative' }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          className="btn btn-ghost btn-sm"
          style={{ position: 'absolute', top: 14, right: 14 }}
          onClick={onClose}
          aria-label="Close modal"
        >
          <X size={18} />
        </button>

        <div style={{ marginBottom: 18 }}>
          <BrandLogo theme="light" size={26} />
          <h2 style={{ margin: '14px 0 4px', fontSize: '1.25rem', fontWeight: 800 }}>
            {mode === 'login' ? 'Sign in to your workspace' : 'Create an agency account'}
          </h2>
          <p style={{ margin: 0, fontSize: '0.84rem', color: '#64748B' }}>
            {mode === 'login'
              ? 'Access your saved API keys and live agency prospecting mode.'
              : 'Save your own Google Places & OpenAI API keys in Settings.'}
          </p>
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 6, background: '#F1F5F9', padding: 4, borderRadius: 8, marginBottom: 18 }}>
          <button
            type="button"
            className={`btn btn-sm ${mode === 'login' ? 'btn-secondary' : 'btn-ghost'}`}
            onClick={() => { setMode('login'); setError('') }}
          >
            Sign In
          </button>
          <button
            type="button"
            className={`btn btn-sm ${mode === 'register' ? 'btn-secondary' : 'btn-ghost'}`}
            onClick={() => { setMode('register'); setError('') }}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
          {mode === 'register' && (
            <>
              <div className="field-group">
                <label className="field-label" htmlFor="auth-name">Full Name</label>
                <input
                  id="auth-name"
                  className="input"
                  required
                  placeholder="Alex Morgan"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                />
              </div>
              <div className="field-group">
                <label className="field-label" htmlFor="auth-agency">Agency Name (Optional)</label>
                <input
                  id="auth-agency"
                  className="input"
                  placeholder="Apex Digital Growth"
                  value={agencyName}
                  onChange={(e) => setAgencyName(e.target.value)}
                />
              </div>
            </>
          )}

          <div className="field-group">
            <label className="field-label" htmlFor="auth-email">Work Email</label>
            <input
              id="auth-email"
              type="email"
              className="input"
              required
              placeholder="you@agency.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <div className="field-group">
            <label className="field-label" htmlFor="auth-pass">Password</label>
            <input
              id="auth-pass"
              type="password"
              className="input"
              required
              minLength={6}
              placeholder="Minimum 6 characters"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>

          {error && (
            <div className="alert-box alert-error">
              <AlertTriangle size={15} style={{ flexShrink: 0, marginTop: 2 }} />
              <span>{error}</span>
            </div>
          )}

          <button type="submit" className="btn btn-primary" disabled={loading} style={{ marginTop: 4 }}>
            {loading ? <Loader2 size={15} className="spin" /> : <Lock size={15} />}
            {mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  )
}
