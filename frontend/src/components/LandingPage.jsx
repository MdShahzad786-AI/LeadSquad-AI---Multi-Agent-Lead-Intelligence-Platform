import { useState } from 'react'
import {
  ArrowRight,
  Search,
  Globe,
  ShieldCheck,
  Activity,
  Target,
  Mail,
  RefreshCw,
  MessageSquare,
  Layers,
  CheckCircle2,
  AlertTriangle,
  Building2,
  TrendingUp,
  Briefcase,
  Menu,
  X,
  Compass,
} from 'lucide-react'
import { BrandLogo } from './BrandLogo'

const REAL_AGENTS = [
  {
    stage: 'Stage 01',
    name: 'Lead Discovery Agent',
    file: 'agents/discovery_agent.py',
    desc: 'Discovers local businesses matching your target niche, location, and optional rating or review criteria.',
    icon: Search,
  },
  {
    stage: 'Stage 02',
    name: 'Website Verification Agent',
    file: 'agents/website_verification_agent.py',
    desc: 'Checks live HTTP availability, redirects, SSL validity, and response times for discovered websites.',
    icon: Globe,
  },
  {
    stage: 'Stage 03',
    name: 'Business Classification Agent',
    file: 'agents/classification_agent.py',
    desc: 'Categorizes prospects into No Website (Category A), Needs Improvement (Category B), or Insufficient Evidence (Category C).',
    icon: Layers,
  },
  {
    stage: 'Stage 04',
    name: 'Website Audit Agent',
    file: 'agents/website_audit_agent.py',
    desc: 'Performs PageSpeed and HTML checks for mobile usability, SEO metadata, schema, SSL, and conversion signals.',
    icon: Activity,
  },
  {
    stage: 'Stage 05',
    name: 'AI Qualification Agent',
    file: 'agents/qualification_agent.py',
    desc: 'Assesses service fit and generates evidence-grounded qualification reasons based on observed gaps.',
    icon: ShieldCheck,
  },
  {
    stage: 'Stage 06',
    name: 'Lead Scoring Agent',
    file: 'agents/scoring_agent.py',
    desc: 'Computes explainable 0–100 opportunity scores and priority tiers from verified discovery and audit signals.',
    icon: Target,
  },
  {
    stage: 'Stage 07',
    name: 'Personalized Email Agent',
    file: 'agents/email_agent.py',
    desc: 'Writes tailored outreach drafts referencing real findings — strictly gated behind manual human approval.',
    icon: Mail,
  },
  {
    stage: 'Stage 08',
    name: 'Follow-up Management Agent',
    file: 'agents/followup_agent.py',
    desc: 'Schedules up to 2 contextual follow-up touches and halts automatically on reply or opt-out.',
    icon: RefreshCw,
  },
  {
    stage: 'Stage 09',
    name: 'AI Operator Assistant',
    file: 'agents/chat_agent.py',
    desc: 'Executes natural-language CRM queries, discovery runs, CSV exports, and confirmation-gated commands.',
    icon: MessageSquare,
  },
]

const HOW_IT_WORKS = [
  {
    num: 'STEP 01',
    title: 'Define Your Target Audience',
    desc: 'Specify your business category, target location, service offering, and optional qualification filters.',
  },
  {
    num: 'STEP 02',
    title: 'Discover Potential Businesses',
    desc: 'The Lead Discovery Agent queries configured business data sources to identify matching local companies.',
  },
  {
    num: 'STEP 03',
    title: 'Analyze Their Digital Presence',
    desc: 'Verification and Audit agents inspect website availability, SSL, mobile readiness, and SEO signals.',
  },
  {
    num: 'STEP 04',
    title: 'Qualify the Leads',
    desc: 'Qualification and Scoring agents evaluate fit and assign explainable 0–100 opportunity scores.',
  },
  {
    num: 'STEP 05',
    title: 'Generate Personalized Outreach',
    desc: 'After you approve a lead, the Email Agent drafts tailored outreach grounded in verified findings.',
  },
]

const USE_CASES = [
  {
    title: 'Web Design Agencies',
    desc: 'Find high-rated local businesses without websites or with outdated, non-responsive sites ready for redesign.',
    icon: Globe,
  },
  {
    title: 'SEO Agencies',
    desc: 'Pinpoint websites missing meta titles, descriptions, schema markup, sitemaps, or mobile performance.',
    icon: TrendingUp,
  },
  {
    title: 'Digital Marketing Agencies',
    desc: 'Build targeted prospecting pipelines by city and niche, prioritized by measurable digital presence gaps.',
    icon: Building2,
  },
  {
    title: 'Freelancers & Consultants',
    desc: 'Replace hours of manual searching with structured lead intelligence, audit evidence, and approval-gated outreach.',
    icon: Briefcase,
  },
]

export function LandingPage({ onEnterApp, onOpenAuth, authUser }) {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  const scrollTo = (id) => {
    setMobileMenuOpen(false)
    const el = document.getElementById(id)
    if (el) el.scrollIntoView({ behavior: 'smooth' })
  }

  return (
    <div className="lp-root" id="home">
      {/* Navigation Bar */}
      <header className="lp-nav">
        <div className="container lp-nav-inner">
          <a href="#home" onClick={(e) => { e.preventDefault(); scrollTo('home') }}>
            <BrandLogo theme="dark" />
          </a>

          <nav className="lp-nav-links" aria-label="Main navigation">
            <button className="lp-nav-link" onClick={() => scrollTo('home')}>Home</button>
            <button className="lp-nav-link" onClick={() => scrollTo('features')}>Features</button>
            <button className="lp-nav-link" onClick={() => scrollTo('how-it-works')}>How It Works</button>
            <button className="lp-nav-link" onClick={() => scrollTo('agents')}>AI Agents</button>
            <button className="lp-nav-link" onClick={() => scrollTo('use-cases')}>Use Cases</button>
          </nav>

          <div className="lp-nav-actions">
            {authUser ? (
              <button className="btn btn-dark-ghost btn-sm" onClick={() => onEnterApp('overview')}>
                Workspace ({authUser.full_name.split(' ')[0]})
              </button>
            ) : (
              <button className="btn btn-dark-ghost btn-sm" onClick={onOpenAuth}>
                Sign In
              </button>
            )}
            <button className="btn btn-primary btn-sm" onClick={() => onEnterApp('discover')}>
              Try Free Demo
              <ArrowRight size={14} />
            </button>
          </div>

          <button
            className="mobile-menu-btn"
            aria-label="Toggle menu"
            onClick={() => setMobileMenuOpen((v) => !v)}
          >
            {mobileMenuOpen ? <X size={18} /> : <Menu size={18} />}
          </button>
        </div>

        {mobileMenuOpen && (
          <div style={{ background: '#0B1120', borderTop: '1px solid #263247', padding: '16px 24px', display: 'flex', flexDirection: 'column', gap: 12 }}>
            <button className="lp-nav-link" style={{ textAlign: 'left' }} onClick={() => scrollTo('features')}>Features</button>
            <button className="lp-nav-link" style={{ textAlign: 'left' }} onClick={() => scrollTo('how-it-works')}>How It Works</button>
            <button className="lp-nav-link" style={{ textAlign: 'left' }} onClick={() => scrollTo('agents')}>AI Agents</button>
            <button className="lp-nav-link" style={{ textAlign: 'left' }} onClick={() => scrollTo('use-cases')}>Use Cases</button>
            <button className="btn btn-primary btn-sm" style={{ marginTop: 6 }} onClick={() => onEnterApp('discover')}>
              Start Finding Leads
              <ArrowRight size={14} />
            </button>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section className="lp-hero">
        <div className="container lp-hero-grid">
          <div>
            <div className="lp-eyebrow">
              <span className="lp-eyebrow-dot" />
              AI-POWERED BUSINESS PROSPECTING
            </div>
            <h1 className="lp-hero-title">
              Find Businesses That Need Your Services. Before Your Competitors Do.
            </h1>
            <p className="lp-hero-desc">
              Meet your AI-powered lead generation team. Discover local businesses, identify website and digital presence gaps, and turn qualified prospects into real sales opportunities automatically.
            </p>
            <div className="lp-hero-ctas">
              <button className="btn btn-primary btn-lg" onClick={() => onEnterApp('discover')}>
                Try Free Demo (No Login)
                <ArrowRight size={16} />
              </button>
              {!authUser ? (
                <button className="btn btn-dark-ghost btn-lg" onClick={onOpenAuth}>
                  Agency Sign In
                </button>
              ) : (
                <button className="btn btn-dark-ghost btn-lg" onClick={() => onEnterApp('overview')}>
                  Open Workspace
                </button>
              )}
            </div>
            <div className="lp-hero-tagline">
              Discover smarter. Qualify faster. Grow your pipeline.
            </div>
          </div>

          {/* Illustrative Product UI Preview */}
          <div className="preview-window" aria-label="Illustrative LeadSquad AI workspace preview">
            <div className="preview-topbar">
              <div className="preview-dots">
                <span className="preview-dot" />
                <span className="preview-dot" />
                <span className="preview-dot" />
              </div>
              <span className="preview-label">LeadSquad AI — Illustrative Workspace Preview</span>
              <span className="badge badge-dark">9 Active Agents</span>
            </div>
            <div className="preview-body">
              <div className="preview-search-bar">
                <div className="preview-field">
                  <div className="preview-field-lbl">Target Industry</div>
                  <div className="preview-field-val">Restaurants &amp; Dental Clinics</div>
                </div>
                <div className="preview-field">
                  <div className="preview-field-lbl">Location</div>
                  <div className="preview-field-val">Dubai, UAE</div>
                </div>
                <button
                  type="button"
                  className="btn btn-primary btn-sm"
                  style={{ height: '100%' }}
                  onClick={() => onEnterApp('discover')}
                >
                  <Search size={13} />
                  Run
                </button>
              </div>

              <div className="preview-agent-strip">
                <div className="preview-agent-pill">
                  <span className="preview-agent-name">Discovery</span>
                  <span className="preview-agent-state done"><CheckCircle2 size={10} /> Complete</span>
                </div>
                <div className="preview-agent-pill">
                  <span className="preview-agent-name">Verification</span>
                  <span className="preview-agent-state done"><CheckCircle2 size={10} /> Complete</span>
                </div>
                <div className="preview-agent-pill active">
                  <span className="preview-agent-name">Audit Agent</span>
                  <span className="preview-agent-state"><Activity size={10} /> Analyzing</span>
                </div>
                <div className="preview-agent-pill">
                  <span className="preview-agent-name">Scoring</span>
                  <span className="preview-agent-state" style={{ color: '#94A3B8' }}>Queued</span>
                </div>
              </div>

              <div className="preview-lead-list">
                <div className="preview-lead-row">
                  <div className="preview-lead-info">
                    <h4>Example Dental Clinic</h4>
                    <p>Dental Clinic · Dubai, UAE · Website Development</p>
                  </div>
                  <div className="preview-lead-meta">
                    <span className="badge badge-dark">No Website Found</span>
                    <span className="preview-score">91/100</span>
                  </div>
                </div>

                <div className="preview-lead-row">
                  <div className="preview-lead-info">
                    <h4>Example Bistro Group</h4>
                    <p>Restaurant · Dubai, UAE · Redesign &amp; Speed Audit</p>
                  </div>
                  <div className="preview-lead-meta">
                    <span className="badge" style={{ background: 'rgba(245,158,11,0.16)', color: '#FCD34D', borderColor: 'rgba(245,158,11,0.32)' }}>
                      <AlertTriangle size={11} /> Outdated Site
                    </span>
                    <span className="preview-score">78/100</span>
                  </div>
                </div>

                <div className="preview-lead-row">
                  <div className="preview-lead-info">
                    <h4>Example Fitness Studio</h4>
                    <p>Gym · Dubai, UAE · SEO Optimization</p>
                  </div>
                  <div className="preview-lead-meta">
                    <span className="badge" style={{ background: 'rgba(22,163,74,0.16)', color: '#86EFAC', borderColor: 'rgba(22,163,74,0.32)' }}>
                      Qualified
                    </span>
                    <span className="preview-score">74/100</span>
                  </div>
                </div>
              </div>
              <div style={{ fontSize: '0.68rem', color: '#64748B', textAlign: 'right' }}>
                Illustrative interface example. Live searches display real workspace data.
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Problem & Value Proposition Section */}
      <section className="lp-section" id="features">
        <div className="container">
          <div className="lp-section-head">
            <div className="lp-section-kicker">Why LeadSquad AI</div>
            <h2 className="lp-section-title">
              Your Next Client Is Already Out There. You Just Haven&apos;t Found Them Yet.
            </h2>
            <p className="lp-section-desc">
              Thousands of local businesses need better websites, stronger online visibility, and digital marketing support. Finding those opportunities manually takes time. LeadSquad AI helps automate the discovery process.
            </p>
          </div>

          <div className="grid-3">
            <div className="feature-card">
              <div className="icon-box">
                <Compass size={20} />
              </div>
              <h3>Find Businesses Without Websites</h3>
              <p>
                Discover businesses that have a local listing presence but no identified website, creating potential opportunities for web development agencies.
              </p>
            </div>
            <div className="feature-card">
              <div className="icon-box">
                <Activity size={20} />
              </div>
              <h3>Identify Digital Presence Gaps</h3>
              <p>
                Find businesses with outdated websites, weak online information, missing SEO fundamentals, or slow performance signals where measurable.
              </p>
            </div>
            <div className="feature-card">
              <div className="icon-box">
                <Target size={20} />
              </div>
              <h3>Turn Prospects Into Opportunities</h3>
              <p>
                Analyze business information and generate explainable lead insights to help agencies approach potential clients with relevant services.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="lp-section lp-section-alt" id="how-it-works">
        <div className="container">
          <div className="lp-section-head">
            <div className="lp-section-kicker">How It Works</div>
            <h2 className="lp-section-title">
              From Business Search to Qualified Leads. Automatically.
            </h2>
            <p className="lp-section-desc">
              One simple workflow powered by multiple specialized AI agents.
            </p>
          </div>

          <div className="steps-grid">
            {HOW_IT_WORKS.map((step, i) => (
              <div className="step-card" key={step.num}>
                <span className="step-num">{step.num}</span>
                <h3>{step.title}</h3>
                <p>{step.desc}</p>
                {i < HOW_IT_WORKS.length - 1 && <span className="step-connector" aria-hidden="true" />}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Multi-Agent AI Architecture */}
      <section className="lp-section lp-section-dark" id="agents">
        <div className="container">
          <div className="lp-section-head">
            <div className="lp-section-kicker">Multi-Agent Architecture</div>
            <h2 className="lp-section-title">
              Not Just One AI. An Entire Team of Specialized Agents.
            </h2>
            <p className="lp-section-desc">
              LeadSquad AI coordinates 9 real, modular agents in Python to discover businesses, verify websites, audit performance, qualify opportunities, and prepare approval-gated outreach.
            </p>
          </div>

          <div className="agent-flow-grid">
            {REAL_AGENTS.map((agent) => {
              const Icon = agent.icon
              return (
                <div className="agent-arch-card" key={agent.name}>
                  <div className="agent-arch-top">
                    <div className="agent-icon-dark">
                      <Icon size={18} />
                    </div>
                    <span className="agent-arch-stage">{agent.stage}</span>
                  </div>
                  <h4>{agent.name}</h4>
                  <p>{agent.desc}</p>
                  <div className="agent-arch-file">{agent.file}</div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* Use Cases */}
      <section className="lp-section" id="use-cases">
        <div className="container">
          <div className="lp-section-head center">
            <div className="lp-section-kicker">Built For Service Teams</div>
            <h2 className="lp-section-title">Designed for Agencies That Sell Digital Outcomes</h2>
            <p className="lp-section-desc">
              Focus your outreach on businesses with verifiable technical or visibility gaps instead of cold-calling random directories.
            </p>
          </div>

          <div className="grid-2">
            {USE_CASES.map((uc) => {
              const Icon = uc.icon
              return (
                <div className="feature-card" key={uc.title} style={{ display: 'flex', gap: 18, alignItems: 'flex-start' }}>
                  <div className="icon-box" style={{ flexShrink: 0, marginBottom: 0 }}>
                    <Icon size={20} />
                  </div>
                  <div>
                    <h3 style={{ marginBottom: 6 }}>{uc.title}</h3>
                    <p>{uc.desc}</p>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* CTA Banner */}
      <section className="lp-cta-banner">
        <div className="container">
          <h2>Build a Smarter Prospecting Pipeline</h2>
          <p>
            Launch the LeadSquad AI workspace to run discovery, review qualified leads, inspect technical audits, and approve tailored outreach.
          </p>
          <button className="btn btn-primary btn-lg" onClick={() => onEnterApp('discover')}>
            Open LeadSquad AI Workspace
            <ArrowRight size={16} />
          </button>
        </div>
      </section>

      {/* Footer */}
      <footer className="lp-footer">
        <div className="container lp-footer-inner">
          <BrandLogo theme="dark" size={24} />
          <span>Multi-Agent AI Business Lead Generation &amp; Sales Automation Platform</span>
        </div>
      </footer>
    </div>
  )
}
