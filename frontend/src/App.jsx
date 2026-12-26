import { useState, useCallback, useEffect } from 'react'
import {
  LayoutDashboard,
  Search,
  Users,
  Cpu,
  Activity,
  Mail,
  History,
  Settings,
  Menu,
  X,
  CheckCircle2,
  ArrowLeft,
  LogIn,
  LogOut,
} from 'lucide-react'
import { BrandLogo } from './components/BrandLogo'
import { LandingPage } from './components/LandingPage'
import { AuthModal } from './components/AuthModal'
import { OverviewView } from './components/OverviewView'
import { DiscoverView } from './components/DiscoverView'
import { LeadsView } from './components/LeadsView'
import { AuditsView } from './components/AuditsView'
import { OutreachView } from './components/OutreachView'
import { AgentsView } from './components/AgentsView'
import { HistoryView } from './components/HistoryView'
import { SettingsView } from './components/SettingsView'
import { LeadDetailDrawer } from './components/LeadDetailDrawer'
import { api, getStoredToken, setStoredToken } from './api/client'

const NAV_ITEMS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'discover', label: 'Find Leads', icon: Search },
  { id: 'leads', label: 'All Leads', icon: Users },
  { id: 'agents', label: 'AI Agents', icon: Cpu },
  { id: 'audits', label: 'Audit Reports', icon: Activity },
  { id: 'outreach', label: 'Outreach', icon: Mail },
  { id: 'history', label: 'Search History', icon: History },
  { id: 'settings', label: 'Settings', icon: Settings },
]

const DEFAULT_DISCOVER_STATE = {
  categoryInput: '',
  location: '',
  selectedService: 'Website Design & Development',
  requirements: '',
  totalLimit: 10,
  websiteStatusFilter: 'All Leads',
  minRating: '',
  searchRadiusKm: '',
  running: false,
  error: '',
  result: null,
  stageState: 'idle',
}

const DEFAULT_LEADS_FILTERS = {
  searchQuery: '',
  city: 'All',
  category: 'All',
  websiteStatus: 'All',
  priority: 'All',
  targetDate: '',
  sortBy: 'score_desc',
}

function loadSavedState(key, defaults) {
  try {
    const raw = sessionStorage.getItem(key)
    if (raw) {
      return { ...defaults, ...JSON.parse(raw) }
    }
  } catch {
    // ignore storage errors
  }
  return defaults
}

function loadSavedDiscoverState() {
  const loaded = loadSavedState('leadsquad_discover_form', DEFAULT_DISCOVER_STATE)
  return { ...loaded, running: false }
}

const VALID_VIEWS = new Set(NAV_ITEMS.map((n) => n.id))

function getViewFromPath(pathname) {
  const clean = (pathname || '/').replace(/\/+$/, '') || '/'
  if (clean === '/' || clean === '/landing') return 'landing'
  if (clean.startsWith('/app/')) {
    const sub = clean.slice(5)
    if (VALID_VIEWS.has(sub)) return sub
  }
  return 'landing'
}

function getPathForView(viewId) {
  if (!viewId || viewId === 'landing') return '/'
  return `/app/${viewId}`
}

export default function App() {
  const [view, setView] = useState(() => getViewFromPath(window.location.pathname))
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const [selectedLeadId, setSelectedLeadId] = useState(null)
  const [refreshKey, setRefreshKey] = useState(0)
  const [toast, setToast] = useState(null)
  const [apiOnline, setApiOnline] = useState(null)
  const [authUser, setAuthUser] = useState(null)
  const [showAuthModal, setShowAuthModal] = useState(false)
  const [discoverState, setDiscoverState] = useState(loadSavedDiscoverState)
  const [leadsFilters, setLeadsFilters] = useState(() => loadSavedState('leadsquad_leads_filters', DEFAULT_LEADS_FILTERS))

  useEffect(() => {
    try {
      const { running, ...persistable } = discoverState
      sessionStorage.setItem('leadsquad_discover_form', JSON.stringify(persistable))
    } catch {
      // ignore storage errors
    }
  }, [discoverState])

  useEffect(() => {
    try {
      sessionStorage.setItem('leadsquad_leads_filters', JSON.stringify(leadsFilters))
    } catch {
      // ignore storage errors
    }
  }, [leadsFilters])

  const notify = useCallback((message) => {
    setToast(message)
    setTimeout(() => {
      setToast((prev) => (prev === message ? null : prev))
    }, 3200)
  }, [])

  const bumpRefresh = useCallback(() => {
    setRefreshKey((k) => k + 1)
  }, [])

  useEffect(() => {
    api.health()
      .then(() => setApiOnline(true))
      .catch(() => setApiOnline(false))

    if (getStoredToken()) {
      api.getMe()
        .then(setAuthUser)
        .catch(() => {
          setStoredToken(null)
          setAuthUser(null)
        })
    }
  }, [])

  const handleAuthSuccess = (user) => {
    setAuthUser(user)
    setShowAuthModal(false)
    notify(`Signed in as ${user.full_name}`)
    bumpRefresh()
  }

  const handleLogout = () => {
    setStoredToken(null)
    setAuthUser(null)
    notify('Switched to Free Demo Mode.')
    bumpRefresh()
  }

  const refreshMe = () => {
    if (getStoredToken()) {
      api.getMe().then(setAuthUser).catch(() => {})
    }
  }

  useEffect(() => {
    const onPopState = () => {
      setView(getViewFromPath(window.location.pathname))
      setSelectedLeadId(null)
      setSidebarOpen(false)
    }
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  const handleNavigate = (target) => {
    const nextView = target || 'overview'
    const nextPath = getPathForView(nextView)
    if (window.location.pathname !== nextPath) {
      window.history.pushState({ view: nextView }, '', nextPath)
    }
    setView(nextView)
    setSidebarOpen(false)
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  if (view === 'landing') {
    return (
      <>
        <LandingPage
          authUser={authUser}
          onOpenAuth={() => setShowAuthModal(true)}
          onEnterApp={(target) => handleNavigate(target || 'overview')}
        />
        {showAuthModal && (
          <AuthModal
            onClose={() => setShowAuthModal(false)}
            onSuccess={(user) => {
              handleAuthSuccess(user)
              handleNavigate('overview')
            }}
          />
        )}
      </>
    )
  }

  const activeNav = NAV_ITEMS.find((n) => n.id === view) || NAV_ITEMS[0]

  return (
    <div className="app-shell">
      <div
        className={`sidebar-overlay ${sidebarOpen ? 'open' : ''}`}
        onClick={() => setSidebarOpen(false)}
      />

      {/* Sidebar */}
      <aside className={`app-sidebar ${sidebarOpen ? 'open' : ''}`} aria-label="Workspace navigation">
        <div className="sidebar-brand">
          <button
            type="button"
            onClick={() => handleNavigate('landing')}
            style={{ background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}
            title="Back to LeadSquad AI Landing Page"
          >
            <BrandLogo theme="light" size={26} />
          </button>
          <button
            className="topbar-mobile-btn"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={16} />
          </button>
        </div>

        <nav className="sidebar-nav">
          <div className="sidebar-section-label">Workspace</div>
          {NAV_ITEMS.slice(0, 6).map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.id}
                className={`nav-item ${view === item.id ? 'active' : ''}`}
                onClick={() => handleNavigate(item.id)}
              >
                <Icon size={17} strokeWidth={2} />
                {item.label}
              </button>
            )
          })}

          <div className="sidebar-section-label">System</div>
          {NAV_ITEMS.slice(6).map((item) => {
            const Icon = item.icon
            return (
              <button
                key={item.id}
                className={`nav-item ${view === item.id ? 'active' : ''}`}
                onClick={() => handleNavigate(item.id)}
              >
                <Icon size={17} strokeWidth={2} />
                {item.label}
              </button>
            )
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="sidebar-status-row">
            <span>Backend API</span>
            <span className={`badge ${apiOnline === true ? 'badge-green' : apiOnline === false ? 'badge-red' : 'badge-neutral'}`}>
              {apiOnline === true ? 'Online' : apiOnline === false ? 'Offline' : 'Checking'}
            </span>
          </div>
          <button className="btn btn-secondary btn-sm" style={{ width: '100%' }} onClick={() => handleNavigate('landing')}>
            <ArrowLeft size={13} /> Back to Landing
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="app-main">
        <header className="app-topbar">
          <div className="topbar-left">
            <button
              className="topbar-mobile-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu size={18} />
            </button>
            <h2 className="topbar-title">{activeNav.label}</h2>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <span className={`badge ${authUser?.has_places_key ? 'badge-green' : 'badge-blue'}`}>
              {authUser?.has_places_key ? 'Live Agency API' : 'Free Demo Mode'}
            </span>
            {authUser ? (
              <button className="btn btn-secondary btn-sm" onClick={handleLogout} title={`Signed in as ${authUser.email}`}>
                <LogOut size={14} /> Sign Out
              </button>
            ) : (
              <button className="btn btn-secondary btn-sm" onClick={() => setShowAuthModal(true)}>
                <LogIn size={14} /> Sign In
              </button>
            )}
            <button className="btn btn-primary btn-sm" onClick={() => handleNavigate('discover')}>
              <Search size={14} /> New Search
            </button>
          </div>
        </header>

        <main className="app-content">
          {view === 'overview' && (
            <OverviewView
              onNavigate={handleNavigate}
              onSelectLead={setSelectedLeadId}
              refreshKey={refreshKey}
            />
          )}
          {view === 'discover' && (
            <DiscoverView
              state={discoverState}
              setState={setDiscoverState}
              onReset={() => setDiscoverState(DEFAULT_DISCOVER_STATE)}
              onDiscoveryComplete={bumpRefresh}
              onSelectLead={setSelectedLeadId}
              notify={notify}
            />
          )}
          {view === 'leads' && (
            <LeadsView
              filters={leadsFilters}
              setFilters={setLeadsFilters}
              onResetFilters={() => setLeadsFilters(DEFAULT_LEADS_FILTERS)}
              onSelectLead={setSelectedLeadId}
              onNavigate={handleNavigate}
              notify={notify}
              refreshKey={refreshKey}
            />
          )}
          {view === 'agents' && <AgentsView />}
          {view === 'audits' && (
            <AuditsView onNavigate={handleNavigate} refreshKey={refreshKey} />
          )}
          {view === 'outreach' && (
            <OutreachView
              authUser={authUser}
              onNavigate={handleNavigate}
              notify={notify}
              refreshKey={refreshKey}
            />
          )}
          {view === 'history' && (
            <HistoryView onNavigate={handleNavigate} refreshKey={refreshKey} />
          )}
          {view === 'settings' && (
            <SettingsView
              authUser={authUser}
              onOpenAuth={() => setShowAuthModal(true)}
              onKeysUpdated={refreshMe}
              notify={notify}
            />
          )}
        </main>
      </div>

      {/* Business Intelligence Detail Drawer */}
      {selectedLeadId && (
        <LeadDetailDrawer
          leadId={selectedLeadId}
          onClose={() => setSelectedLeadId(null)}
          onMutated={bumpRefresh}
          notify={notify}
        />
      )}

      {showAuthModal && (
        <AuthModal
          onClose={() => setShowAuthModal(false)}
          onSuccess={handleAuthSuccess}
        />
      )}

      {/* Toast */}
      {toast && (
        <div className="toast" role="status">
          <CheckCircle2 size={16} color="#4ADE80" />
          <span>{toast}</span>
        </div>
      )}
    </div>
  )
}
