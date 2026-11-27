import { api } from '../api.js'
import { Empty, Icon, Loading, Pill, useApi } from '../components/ui.jsx'

const TABS = [['OPEN', 'Open'], ['RESOLVED', 'Resolved'], ['ALL', 'All']]

function subject(a) {
  if (a.invoice_number) return <a className="mono" href={`#/invoices/${a.invoice_number}`}>{a.invoice_number}</a>
  if (a.po_number) return <span className="mono">{a.po_number}</span>
  return <span className="mono">{a.supplier_code}</span>
}

export default function Alerts({ status, user }) {
  const [rows, error] = useApi(() => api.get(`/alerts?status=${status}`), [status])
  return (
    <>
      <div className="topbar"><div><h1>Alerts</h1>
        <div className="sub">One alert per risk. Checking again updates it instead of creating a copy. It is resolved when the problem is fixed.</div></div></div>
      <div className="tabs" role="tablist" style={{ marginBottom: 14 }}>
        {TABS.map(([v, t]) => <button key={v} role="tab" aria-selected={status === v} className={`tab ${status === v ? 'on' : ''}`}
          onClick={() => { window.location.hash = `#/alerts?status=${v}` }}>{t}</button>)}
      </div>
      {error && <Empty>{error}</Empty>}
      {!rows && !error && <Loading />}
      {rows && rows.length === 0 && <div className="card"><Empty>No {status === 'ALL' ? '' : status.toLowerCase()} alerts.</Empty></div>}
      <div className="stack">
        {(rows || []).map((a) => (
          <div key={a.id} className={`card alert-card ${a.status === 'RESOLVED' ? 'resolved' : a.level}`}>
            <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12, flexWrap: 'wrap' }}>
              <div className="head"><Icon name="alert" size={16} /> {a.title} · {subject(a)} · {a.supplier_name}</div>
              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}><Pill value={a.severity} /><Pill value={a.status} /></div>
            </div>
            <div className="muted" style={{ fontSize: 12.5, marginBottom: 6 }}>{a.risk_type.replaceAll('_', ' ').toLowerCase()} · first seen {a.created_at} · updated {a.updated_at}</div>
            <p>{a.message}</p>
            {a.impact.kurus > 0 && <p className="mono" style={{ fontSize: 13 }}>{a.impact.text} at risk</p>}
            {a.status === 'OPEN' ? <div className="next-step"><b>Next step</b>{a.next_step}</div>
              : <div className="next-step"><b>Resolved</b>{a.resolution}</div>}
            <div style={{ display: 'flex', gap: 16, marginTop: 10, flexWrap: 'wrap', fontSize: 13 }}>
              {a.deliveries.length === 0 ? <span className="muted">No external message for this alert</span> : a.deliveries.map((d, i) => (
                <span key={i} style={{ display: 'inline-flex', gap: 8, alignItems: 'center' }} title={d.detail}>
                  <span style={{ textTransform: 'capitalize' }}>{d.channel}</span><Pill value={d.status} /></span>))}
            </div>
            {a.preview && <details className="preview">
              <summary>Show the message that would have been sent</summary>
              <pre>{a.preview}</pre>
              <p className="help">Nothing was sent because a channel is not set up.
                {user?.is_manager ? <> Set it up in <a className="link-btn" href="#/settings">Settings</a>.</> : ' Ask a manager to set it up.'}</p>
            </details>}
          </div>))}
      </div>
    </>
  )
}
