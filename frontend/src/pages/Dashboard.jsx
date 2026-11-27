import { api } from '../api.js'
import { Empty, Icon, Loading, Pill, useApi } from '../components/ui.jsx'

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

function MonthChart({ data }) {
  if (!data.length) return <Empty>No invoices yet.</Empty>
  const max = Math.max(...data.map((d) => d.total), 1)
  return (
    <>
      <div className="bars" role="img" aria-label="Invoices and held invoices per month">
        {data.map((d) => (
          <div className="bar-col" key={d.month} title={`${d.total} invoices, ${d.held} held`}>
            <div className="bar-stack">
              {d.held > 0 && <div className="bar-held" style={{ height: `${(d.held / max) * 100}%` }} />}
              <div className="bar-main" style={{ height: `${((d.total - d.held) / max) * 100}%` }} />
            </div>
            <span>{MONTHS[Number(d.month.slice(5, 7)) - 1]}</span>
          </div>
        ))}
      </div>
      <div className="legend"><span><i style={{ background: 'var(--chart-main)' }} />Not held</span>
        <span><i style={{ background: 'var(--hold)' }} />Held now</span></div>
    </>
  )
}

// Each card is a link to the invoice list, already filtered by that status.
const CARDS = [
  ['ON_HOLD', 'On hold', 'var(--hold)', 'blocked: fix the problem first'],
  ['NEEDS_APPROVAL', 'Needs approval', 'var(--ask)', 'waiting for a manager'],
  ['READY_TO_PAY', 'Ready to pay', 'var(--pay)', 'all checks passed'],
  ['PAID', 'Paid', 'var(--text)', 'payment recorded'],
]

export default function Dashboard() {
  const [d, error] = useApi(() => api.get('/dashboard'))
  if (error) return <Empty>Could not load the dashboard: {error}</Empty>
  if (!d) return <><Loading /><Loading /></>
  const s = d.by_status
  const notChecked = s.RECEIVED.count + s.RECHECK.count
  const latest = d.recent_alerts[0]
  return (
    <>
      <div className="topbar">
        <div>
          <h1>Accounts payable</h1>
          <div className="sub">{d.queue.length} invoice(s) waiting for a check, a fix or a decision</div>
        </div>
        <div className="actions">
          <a className="btn ghost" href="#/orders">Add receipt</a>
          <a className="btn" href="#/new-invoice"><Icon name="plus" size={16} /> New invoice</a>
        </div>
      </div>

      <div className="kpis">
        {CARDS.map(([status, text, color, hint]) => (
          <a key={status} className="card kpi kpi-link" href={`#/invoices?status=${status}`} aria-label={`${text}: ${s[status].count} invoices, open the list`}>
            <div className="label">{text}</div>
            <div className="value" style={{ color }}>{s[status].count}</div>
            <div className="hint mono">{s[status].total.text}</div>
            <div className="hint">{hint} <Icon name="arrow" size={13} /></div>
          </a>))}
      </div>
      {(notChecked > 0 || s.REJECTED.count > 0) && (
        <div className="chips">
          {s.RECEIVED.count > 0 && <a className="chip" href="#/invoices?status=RECEIVED"><Pill value="RECEIVED" /> {s.RECEIVED.count} not checked yet</a>}
          {s.RECHECK.count > 0 && <a className="chip" href="#/invoices?status=RECHECK"><Pill value="RECHECK" /> {s.RECHECK.count} need a new check</a>}
          {s.REJECTED.count > 0 && <a className="chip" href="#/invoices?status=REJECTED"><Pill value="REJECTED" /> {s.REJECTED.count} rejected</a>}
          <a className="chip" href="#/alerts"><Icon name="bell" size={14} /> {d.open_alerts} open alert(s)</a>
        </div>)}

      <div className="grid-2">
        <div className="card">
          <div className="card-head"><h2>Work queue</h2><a className="muted" href="#/invoices" style={{ fontSize: 13 }}>All invoices</a></div>
          {d.queue.length === 0 ? <Empty>Nothing to do. Every invoice is checked.</Empty> : (
            <div className="table-wrap"><table>
              <thead><tr><th>Invoice</th><th>Supplier</th><th>Order</th><th className="num">Total</th><th>Status</th></tr></thead>
              <tbody>{d.queue.map((i) => (
                <tr key={i.number} className="click" onClick={() => { window.location.hash = `#/invoices/${i.number}` }}>
                  <td className="mono"><a href={`#/invoices/${i.number}`}>{i.number}</a></td>
                  <td>{i.supplier_name}</td><td className="mono muted">{i.po_number}</td>
                  <td className="mono num">{i.total.text}</td><td><Pill value={i.status} /></td>
                </tr>))}
              </tbody></table></div>)}
        </div>
        <div className="stack">
          {latest ? (
            <div className={`card alert-card ${latest.level}`}>
              <div className="head"><Icon name="alert" size={16} /> Latest open alert · {latest.invoice_number || latest.po_number || latest.supplier_name}</div>
              <p><b>{latest.title}.</b> {latest.message}</p>
              <div className="next-step"><b>Next step</b>{latest.next_step}</div>
            </div>
          ) : <div className="card"><Empty>No open alerts.</Empty></div>}
          <div className="card"><div className="card-head"><h2>Invoices per month</h2></div><MonthChart data={d.by_month} /></div>
        </div>
      </div>
    </>
  )
}
