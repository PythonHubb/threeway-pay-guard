import { useState } from 'react'
import { api } from '../api.js'
import { Empty, Icon, Loading, Pill, ReasonField, label, useApi } from '../components/ui.jsx'

function diffClass(pct) {
  if (pct == null) return ''
  if (pct > 5) return 'diff-bad'
  if (pct > 2) return 'diff-warn'
  return ''
}

function DecisionPanel({ result }) {
  return (
    <div className="card stack" style={{ gap: 14 }}>
      <div className={`decision-banner ${result.decision}`}>
        <div className="big">{label(result.decision).toUpperCase()}</div>
        <div><div style={{ fontWeight: 600 }}>{result.reason}</div>
          <div className="muted" style={{ fontSize: 14 }}>Next step: {result.next_step}</div>
          {result.approved_by && <div style={{ fontSize: 14, marginTop: 4 }}><Icon name="check" size={14} /> Approved by {result.approved_by}</div>}</div>
      </div>
      {result.approval_invalidated && (
        <div className="notice warn" role="alert">The earlier manager approval is no longer valid: the invoice data changed after it was given.</div>)}
      <ul className="checklist">
        {result.checks.map((c) => (
          <li key={c.check_name}><b>{c.check_name}</b><Pill value={c.decision} />
            <span className="muted">{c.reason}{c.impact && c.impact.kurus > 0 ? ` · ${c.impact.text} at risk` : ''}</span></li>))}
      </ul>
      {result.deliveries && result.deliveries.length > 0 && (
        <div>
          <div className="section-title">Alert delivery</div>
          {result.deliveries.map((d) => (
            <div key={d.channel} className="delivery"><span>{d.channel}</span><Pill value={d.status} /><span className="muted">{d.detail}</span></div>))}
        </div>)}
      {result.alert && !result.alert.new && <div className="muted" style={{ fontSize: 13 }}>This alert was already open, so it was updated and not sent again.</div>}
    </div>
  )
}

export default function InvoiceDetail({ number, notify, user }) {
  const [d, error, reload] = useApi(() => api.get(`/invoices/${encodeURIComponent(number)}`), [number])
  const [result, setResult] = useState(null)
  const [busy, setBusy] = useState(false)
  const [price, setPrice] = useState({ item_code: '', unit_price: '', reason: '', document_ref: '' })
  const [reason, setReason] = useState('')
  const [reference, setReference] = useState('')

  const act = async (fn, okText) => {
    setBusy(true)
    try { const r = await fn(); if (okText) notify(okText(r)); reload(); return r } catch (e) { notify(e.message, 'error'); reload() } finally { setBusy(false) }
  }
  const runCheck = () => act(() => api.post(`/invoices/${number}/match`), (r) => `Decision: ${label(r.decision)}`).then((r) => r && setResult(r))
  const changePrice = (e) => {
    e.preventDefault()
    act(() => api.post(`/invoices/${number}/price`, { ...price, item_code: price.item_code || d.invoice.lines[0].item_code }),
      (r) => `Price saved and checked again: ${label(r.decision)}`)
      .then((r) => { if (r) { setResult(r); setPrice({ item_code: '', unit_price: '', reason: '', document_ref: '' }) } })
  }
  const manage = (action) => act(() => api.post(`/invoices/${number}/${action}`, { reason }),
    (r) => `Status: ${label(r.invoice ? r.invoice.status : r.status)}`).then((r) => { if (r) { setReason(''); setResult(r.decision ? r : null) } })
  const pay = () => act(() => api.post(`/invoices/${number}/pay`, { reference }), (r) => `${r.number} recorded as paid`)

  if (error) return <Empty>{error} <a href="#/invoices">Back to invoices</a></Empty>
  if (!d) return <><Loading /><Loading /></>
  const inv = d.invoice
  const last = d.history[0]
  const open = !['PAID', 'REJECTED'].includes(inv.status)
  const shown = result || (last && inv.status !== 'RECHECK' && inv.status !== 'RECEIVED'
    ? { decision: last.decision, reason: last.reason, next_step: last.next_step, checks: last.checks, approved_by: last.approved_by } : null)
  const openAlert = d.alerts.find((a) => a.status === 'OPEN')

  return (
    <>
      <div className="topbar">
        <div>
          <a href="#/invoices" className="muted back-link"><Icon name="back" size={14} /> Invoices</a>
          <h1 style={{ display: 'flex', gap: 12, alignItems: 'center', marginTop: 4 }}><span className="mono" style={{ fontSize: 26 }}>{inv.number}</span><Pill value={inv.status} /></h1>
          <div className="sub">{d.supplier.name} · supplier no. {inv.supplier_invoice_no} · {inv.date} · <span className="mono">{inv.total.text}</span></div>
        </div>
        <div className="actions">
          {open && <button className="btn" onClick={runCheck} disabled={busy}><Icon name="play" size={15} /> Run 3-way check</button>}
        </div>
      </div>

      {inv.status === 'RECHECK' && <div className="notice warn">Something changed (price, receipt, bank account or order). This invoice must be checked again before anyone can pay it. Press “Run 3-way check”.</div>}
      {inv.status === 'RECEIVED' && <div className="notice">Not checked yet. Press “Run 3-way check”.</div>}
      {inv.status === 'REJECTED' && <div className="notice bad">Rejected by a manager. It cannot be paid. A manager can reopen it with a reason.</div>}
      {d.bank_hold_days_left > 0 && open && <div className="notice bad">Security hold: {d.supplier.name} changed bank account on {d.supplier.bank_changed_on}. {d.bank_hold_days_left} day(s) left. Even a manager can't approve until it ends.</div>}

      {shown && <DecisionPanel result={shown} />}

      {inv.status === 'READY_TO_PAY' && (
        <div className="card">
          <div className="card-head"><h2>Record the payment</h2></div>
          <p className="muted" style={{ fontSize: 14, marginBottom: 12 }}>The app checks everything again first. If any data changed, the payment is refused. This only records the payment; it does not send money.</p>
          <div className="form-grid" style={{ alignItems: 'end' }}>
            <label>Bank transfer reference (optional)<input maxLength={60} value={reference} onChange={(e) => setReference(e.target.value)} placeholder="EFT-2026-0042" /></label>
            <div><button className="btn good" onClick={pay} disabled={busy}>Mark as paid</button></div>
          </div>
        </div>)}

      {user.is_manager && (inv.status === 'NEEDS_APPROVAL' || inv.status === 'REJECTED' || (open && inv.status !== 'READY_TO_PAY')) && (
        <div className="card">
          <div className="card-head"><h2>Manager decision</h2><span className="muted" style={{ fontSize: 13 }}>as {user.display_name}</span></div>
          {inv.status === 'NEEDS_APPROVAL' && <p className="muted" style={{ fontSize: 14, marginBottom: 10 }}>Approve only the “Ask manager” points (small price rise, large amount). A HOLD can never be approved away.</p>}
          <div className="stack" style={{ gap: 10 }}>
            <ReasonField value={reason} onChange={setReason} />
            <div className="actions">
              {inv.status === 'NEEDS_APPROVAL' && <button className="btn good" disabled={busy || reason.trim().length < 5} onClick={() => manage('approve')}>Approve</button>}
              {open && <button className="btn danger" disabled={busy || reason.trim().length < 5} onClick={() => manage('reject')}>Reject</button>}
              {inv.status === 'REJECTED' && <button className="btn" disabled={busy || reason.trim().length < 5} onClick={() => manage('reopen')}><Icon name="refresh" size={15} /> Reopen</button>}
            </div>
          </div>
        </div>)}
      {!user.is_manager && inv.status === 'NEEDS_APPROVAL' && (
        <div className="notice">A manager must log in and approve or reject this invoice. Finance staff can't approve.</div>)}

      <div className="card">
        <div className="card-head"><h2>The three documents</h2></div>
        <div className="links" style={{ marginBottom: 14 }}>
          <span className="muted">Linked records:</span>
          <span className="mono">{inv.number}</span><span className="arrow"><Icon name="arrow" size={14} /></span>
          <span className="mono">{d.purchase_order.number}</span><span className="arrow"><Icon name="arrow" size={14} /></span>
          <span>{d.supplier.name} ({d.supplier.code})</span>
          {d.receipts.map((r) => <span key={r.number} className="mono muted">· receipt {r.number}</span>)}
        </div>
        <div className="three" style={{ marginBottom: 16 }}>
          <div className="doc"><div className="kind">1 · What we ordered</div><div className="no">{d.purchase_order.number}</div><div className="muted" style={{ fontSize: 13 }}>{d.purchase_order.date} · {d.purchase_order.total.text}</div></div>
          <div className="doc"><div className="kind">2 · What arrived</div><div className="no">{d.receipts.map((r) => r.number).join(', ') || 'Nothing yet'}</div><div className="muted" style={{ fontSize: 13 }}>{d.receipts.length} receipt(s)</div></div>
          <div className="doc"><div className="kind">3 · What we are billed</div><div className="no">{inv.number}</div><div className="muted" style={{ fontSize: 13 }}>{inv.date} · {inv.total.text}</div></div>
        </div>
        <div className="table-wrap"><table>
          <thead><tr><th>Item</th><th className="num">Ordered</th><th className="num">PO price</th><th className="num">Received</th>
            <th className="num">Billed before</th><th className="num">Billed now</th><th className="num">Billed price</th><th className="num">Difference</th></tr></thead>
          <tbody>{d.comparison.map((r) => {
            const allowed = Math.min(r.ordered_qty, r.received_qty) - r.billed_before
            return (
              <tr key={r.item_code}>
                <td><div className="mono">{r.item_code}</div><div className="muted" style={{ fontSize: 12.5 }}>{r.description}</div></td>
                <td className="mono num">{r.ordered_qty}</td><td className="mono num">{r.po_price?.text ?? '-'}</td>
                <td className={`mono num ${r.received_qty > r.ordered_qty ? 'diff-warn' : ''}`}>{r.received_qty}</td>
                <td className="mono num muted">{r.billed_before}</td>
                <td className={`mono num ${r.billed_qty > allowed ? 'diff-bad' : ''}`}>{r.billed_qty}</td>
                <td className="mono num">{r.billed_price?.text ?? '-'}</td>
                <td className={`mono num ${diffClass(r.price_diff_pct)}`}>{r.price_diff_pct == null ? '-' : `${r.price_diff_pct > 0 ? '+' : ''}${r.price_diff_pct.toFixed(2)}%`}</td>
              </tr>)
          })}</tbody>
        </table></div>
        <p className="help" style={{ marginTop: 10 }}>Rule: billed now + billed before can't be more than what was ordered, and can't be more than what arrived.</p>
      </div>

      <div className="grid-2">
        <div className="stack">
          {open && (
            <form className="card stack" onSubmit={changePrice}>
              <div className="card-head"><h2>Correct a billed price</h2></div>
              <p className="muted" style={{ fontSize: 14 }}>Use this when the supplier sends a corrected bill. The invoice is checked again at once and any approval is cancelled.</p>
              <div className="form-grid" style={{ alignItems: 'end' }}>
                <label>Item<select value={price.item_code} onChange={(e) => setPrice({ ...price, item_code: e.target.value })}>
                  {inv.lines.map((l) => <option key={l.item_code} value={l.item_code}>{l.item_code} (now {l.unit_price.text})</option>)}</select></label>
                <label>New unit price (TL)<input required inputMode="decimal" placeholder="53.50" value={price.unit_price} onChange={(e) => setPrice({ ...price, unit_price: e.target.value })} /></label>
                <label>Corrected document no. (optional)<input maxLength={60} value={price.document_ref} onChange={(e) => setPrice({ ...price, document_ref: e.target.value })} placeholder="AP-3301-R1" /></label>
              </div>
              <ReasonField value={price.reason} onChange={(v) => setPrice({ ...price, reason: v })} />
              <div><button className="btn ghost" disabled={busy}>Save price and re-check</button></div>
            </form>)}
          <div className="card">
            <div className="card-head"><h2>Check history</h2><span className="muted" style={{ fontSize: 13 }}>saved in the database</span></div>
            {d.history.length === 0 ? <Empty>Not checked yet.</Empty> : (
              <ul className="history">{d.history.map((h) => (
                <li key={h.id}><div style={{ display: 'flex', gap: 10, alignItems: 'center', flexWrap: 'wrap' }}><Pill value={h.decision} /><span className="mono muted">{h.checked_at}</span><span className="mono">{h.total.text}</span>
                  {h.triggered_by !== 'manual' && <span className="muted" style={{ fontSize: 12.5 }}>{h.triggered_by}</span>}</div>
                  <div>{h.reason}</div></li>))}</ul>)}
          </div>
        </div>
        <div className="stack">
          {openAlert && (
            <div className={`card alert-card ${openAlert.level}`}>
              <div className="head"><Icon name="alert" size={16} /> {openAlert.title} · <Pill value={openAlert.severity} /></div>
              <p>{openAlert.message}</p>
              {openAlert.impact.kurus > 0 && <p className="mono" style={{ fontSize: 13 }}>{openAlert.impact.text} at risk</p>}
              <div className="next-step"><b>Next step</b>{openAlert.next_step}</div>
              <div style={{ marginTop: 10 }}>{openAlert.deliveries.map((x, i) => (
                <div key={i} className="delivery"><span>{x.channel}</span><Pill value={x.status} /></div>))}</div>
            </div>)}
          {(d.approvals.length > 0 || d.payment) && (
            <div className="card">
              <div className="card-head"><h2>Approvals & payment</h2></div>
              <ul className="history">
                {d.payment && <li><div><Pill value="PAID" /> <span className="mono">{d.payment.amount.text}</span> by {d.payment.paid_by}</div>
                  <div className="muted mono" style={{ fontSize: 12.5 }}>{d.payment.paid_at}{d.payment.reference ? ` · ${d.payment.reference}` : ''}</div></li>}
                {d.approvals.map((a, i) => (
                  <li key={i}><div><Pill value={a.decision} /> by <b>{a.manager_name}</b></div>
                    <div className="muted" style={{ fontSize: 13 }}>{a.created_at} · {a.reason}</div>
                    {a.invalidated_at && <div className="diff-warn" style={{ fontSize: 13 }}>No longer valid: {a.invalidated_reason}</div>}</li>))}
              </ul>
            </div>)}
          <div className="card">
            <div className="card-head"><h2>Supplier</h2></div>
            <div style={{ fontWeight: 600 }}>{d.supplier.name} <span className="muted mono">{d.supplier.code}</span></div>
            <div className="muted mono" style={{ fontSize: 12.5, marginTop: 4 }}>{d.supplier.iban}</div>
            {d.supplier.bank_changed_on && <div style={{ marginTop: 8, fontSize: 13 }}>Bank changed {d.supplier.bank_changed_on}{d.bank_hold_days_left > 0 ? ` · ${d.bank_hold_days_left} day(s) of hold left` : ' · hold ended'}</div>}
          </div>
          <div className="card">
            <div className="card-head"><h2>Audit trail</h2></div>
            {d.events.length === 0 ? <Empty>No activity.</Empty> : (
              <ul className="history">{d.events.map((e, i) => (
                <li key={i}><div><b>{e.event.replaceAll('_', ' ').toLowerCase()}</b> <span className="muted">by {e.username} ({e.role.toLowerCase()})</span></div>
                  {(e.old_value || e.new_value) && <div className="mono" style={{ fontSize: 12.5 }}>{e.old_value}{e.old_value ? ' → ' : ''}{e.new_value}</div>}
                  <div className="muted" style={{ fontSize: 12.5 }}>{e.created_at}{e.reason ? ` · ${e.reason}` : ''}</div></li>))}</ul>)}
          </div>
        </div>
      </div>
    </>
  )
}
