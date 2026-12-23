import { useEffect, useState } from 'react'
import { Cpu, Send, Loader2, Bot } from 'lucide-react'
import { api } from '../api/client'

export function AgentsView() {
  const [agents, setAgents] = useState([])
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello. I am the LeadSquad AI Operator Assistant. Try asking: "Show me leads with score > 75", "What is the system status and overview?", or "Export all leads to CSV".',
    },
  ])
  const [input, setInput] = useState('')
  const [pendingAction, setPendingAction] = useState(null)
  const [sending, setSending] = useState(false)

  useEffect(() => {
    api.getSettings()
      .then((res) => setAgents(res.agents || []))
      .catch(() => {})
  }, [])

  const sendMessage = async (text) => {
    const msg = (text || input).trim()
    if (!msg || sending) return
    setInput('')
    setMessages((prev) => [...prev, { role: 'user', content: msg }])
    setSending(true)
    try {
      const res = await api.chat(msg, pendingAction)
      const reply = res.response || res.message || JSON.stringify(res)
      setPendingAction(res.pending_action || null)
      setMessages((prev) => [...prev, { role: 'assistant', content: reply }])
    } catch (e) {
      setMessages((prev) => [...prev, { role: 'assistant', content: `Error: ${e.message}` }])
    } finally {
      setSending(false)
    }
  }

  return (
    <div className="fade-in">
      <div className="page-header">
        <div>
          <h1>AI Agents</h1>
          <p>The 9 specialized Python agents powering LeadSquad AI, plus the natural-language Operator Assistant.</p>
        </div>
      </div>

      {/* Interactive Operator Chat */}
      <div className="panel" style={{ marginBottom: 24 }}>
        <div className="panel-header">
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
            <Bot size={18} color="#2563EB" />
            <h3>AI Operator Assistant</h3>
          </div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            <button className="btn btn-secondary btn-sm" onClick={() => sendMessage('Show me leads with score > 75')}>
              Top Leads
            </button>
            <button className="btn btn-secondary btn-sm" onClick={() => sendMessage('What is the system status and overview?')}>
              System Status
            </button>
          </div>
        </div>
        <div className="chat-messages">
          {messages.map((m, i) => (
            <div key={i} className={`chat-bubble ${m.role}`}>{m.content}</div>
          ))}
          {sending && (
            <div className="chat-bubble assistant" style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
              <Loader2 size={14} className="spin" /> Processing command...
            </div>
          )}
        </div>
        <form className="chat-input-bar" onSubmit={(e) => { e.preventDefault(); sendMessage() }}>
          <input
            className="input"
            placeholder="Ask LeadSquad AI to query leads, summarize status, or trigger workflows..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
          />
          <button type="submit" className="btn btn-primary" disabled={sending}>
            <Send size={15} /> Send
          </button>
        </form>
      </div>

      {/* Real Agent Registry */}
      <div className="grid-3" style={{ gap: 16 }}>
        {agents.map((ag) => (
          <div className="panel panel-pad" key={ag.id} style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div className="icon-box" style={{ width: 34, height: 34, marginBottom: 0 }}>
                <Cpu size={16} />
              </div>
              <span className="badge badge-green">Active</span>
            </div>
            <h4 style={{ margin: '4px 0 0', fontSize: '0.95rem', fontWeight: 700 }}>{ag.name}</h4>
            <p style={{ margin: 0, fontSize: '0.82rem', color: '#64748B', lineHeight: 1.55 }}>{ag.role}</p>
            <div style={{ marginTop: 'auto', fontSize: '0.72rem', fontFamily: 'ui-monospace, SFMono-Regular, Menlo, monospace', color: '#2563EB' }}>
              {ag.file}
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}
