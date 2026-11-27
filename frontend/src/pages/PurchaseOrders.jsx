import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Empty, LinesEditor, Loading, ReasonField, useApi } from '../components/ui.jsx'

const blank = () => [{ item_code: '', quantity: '', unit_price: '' }]

// Live per-item numbers for the receipt form: ordered / already received / remaining / excess / after this receipt.
function ReceiptPreview({ summary, lines }) {
  const typed = {}
  lines.forEach((l) => { const q = parseInt(l.quantity, 10); if (l.item_code && q > 0) typed[l.item_code] = (typed[l.item_code] || 0) + q })
  const unknown = Object.keys(typed).filter((c) => !summary.items.some((i) => i.item_code === c))
  return (
    <div className="stack" style={{ gap: 8 }}>
      <div className="table-wrap"><table>
        <thead><tr><th>Item</th><th className="num">Ordered</th><th className="num">Received before</th><th className="num">Still expected</th><th className="num">This receipt</th><th className="num">After saving</th></tr></thead>
        <tbody>{summary.items.map((i) => {
          const now = typed[i.item_code] || 0
          const after = i.received + now
          const over = after > i.ordered
          return (
            <tr key={i.item_code}>
              <td><span className="mono">{i.item_code}</span><div className="muted" style={{ fontSize: 12.5 }}>{i.description}</div></td>
              <td className="mono num">{i.ordered}</td><td className="mono num">{i.received}</td>
              <td className="mono num">{i.remaining_to_receive}</td><td className="mono num">{now || '-'}</td>
              <td className={`mono num ${over ? 'diff-bad' : ''}`}>{after}{over ? ` (+${after - i.ordered} extra)` : ''}</td>
            </tr>)
        })}</tbody>
      </table></div>
      {summary.items.filter((i) => i.received + (typed[i.item_code] || 0) > i.ordered).map((i) => (
        <div key={i.item_code} className="notice bad" role="alert">
          {i.item_code}: this would make {i.received + typed[i.item_code]} received, but only {i.ordered} were ordered.
          You can still save it (it is what really arrived), but it will be flagged and the extra units can't be paid
          unless a manager amends the order.
        </div>))}
      {unknown.map((c) => <div key={c} className="notice bad">{c} is not on this purchase order.</div>)}
    </div>
  )
}

export default function PurchaseOrders({ notify, user }) {
  const [pos, error, reload] = useApi(() => api.get('/purchase-orders'))
  const [suppliers] = useApi(() => api.get('/suppliers'))
  const [supplier, setSupplier] = useState('')
  const [poLines, setPoLines] = useState(blank)
  const [grPo, setGrPo] = useState('')
  const [grLines, setGrLines] = useState([{ item_code: '', quantity: '' }])
  const [summary, setSummary] = useState(null)
  const [amend, setAmend] = useState({ po: '', item_code: '', quantity: '', reason: '' })
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    setSummary(null)
    if (!grPo) return
    api.get(`/purchase-orders/${encodeURIComponent(grPo)}/summary`).then(setSummary).catch((e) => notify(e.message, 'error'))
  }, [grPo, notify, pos])

  const send = async (fn, ok, reset) => {
    setBusy(true)
    try { const r = await fn(); ok(r); reset(); reload() } catch (e) { notify(e.message, 'error') } finally { setBusy(false) }
  }
  const saveReceipt = (e) => {
    e.preventDefault()
    send(() => api.post('/receipts', { po_number: grPo, lines: grLines }), (r) => {
      const held = r.rechecked.filter((o) => o.invoice.status !== 'READY_TO_PAY').map((o) => o.invoice.number)
      notify(`${r.receipt.number} saved${r.warnings.length ? ' with an over-delivery warning' : ''}.` +
        (r.rechecked.length ? ` ${r.rechecked.length} invoice(s) re-checked${held.length ? `; held: ${held.join(', ')}` : ''}.` : ''), r.warnings.length ? 'error' : 'ok')
    }, () => setGrLines([{ item_code: '', quantity: '' }]))
  }

  if (error) return <Empty>{error}</Empty>
  if (!pos || !suppliers) return <Loading />
  const amendPo = pos.find((p) => p.number === amend.po)
  return (
    <>
      <div className="topbar"><div><h1>Orders & receipts</h1><div className="sub">Documents 1 and 2 of the three-way match</div></div></div>
      <div className="grid-2" style={{ gridTemplateColumns: '1fr 1fr' }}>
        <form className="card stack" onSubmit={saveReceipt}>
          <h2>Record goods that arrived</h2>
          <p className="muted" style={{ fontSize: 14 }}>Count what really arrived and type it. Nothing is filled in for you.</p>
          <label>Purchase order<select required value={grPo} onChange={(e) => { setGrPo(e.target.value); setGrLines([{ item_code: '', quantity: '' }]) }}>
            <option value="">Choose…</option>{pos.map((p) => <option key={p.number} value={p.number}>{p.number} · {p.supplier_name}</option>)}</select></label>
          <LinesEditor lines={grLines} setLines={setGrLines} priced={false} items={summary ? summary.items : null} picker idPrefix="gr-item" />
          {summary && <ReceiptPreview summary={summary} lines={grLines} />}
          <div><button className="btn" disabled={busy || !summary}>Save receipt</button></div>
        </form>
        <form className="card stack" onSubmit={(e) => { e.preventDefault(); send(() => api.post('/purchase-orders', { supplier_code: supplier, lines: poLines }), (r) => notify(`${r.number} created`), () => setPoLines(blank())) }}>
          <h2>New purchase order</h2>
          <label>Supplier<select required value={supplier} onChange={(e) => setSupplier(e.target.value)}>
            <option value="">Choose…</option>{suppliers.map((s) => <option key={s.code} value={s.code}>{s.code} · {s.name}</option>)}</select></label>
          <LinesEditor lines={poLines} setLines={setPoLines} idPrefix="po-item" />
          <div><button className="btn" disabled={busy}>Create order</button></div>
        </form>
      </div>
      {user.is_manager && (
        <form className="card stack" onSubmit={(e) => { e.preventDefault(); send(() => api.post(`/purchase-orders/${encodeURIComponent(amend.po)}/amend`, amend), (r) => notify(`${r.purchase_order.number} amended. ${r.rechecked.length} invoice(s) re-checked.`), () => setAmend({ po: '', item_code: '', quantity: '', reason: '' })) }}>
          <h2>Amend an order (manager)</h2>
          <p className="muted" style={{ fontSize: 14 }}>The only correct way to accept more than was ordered: raise the ordered quantity, with a reason. Linked invoices are re-checked.</p>
          <div className="form-grid">
            <label>Purchase order<select required value={amend.po} onChange={(e) => setAmend({ ...amend, po: e.target.value, item_code: '' })}>
              <option value="">Choose…</option>{pos.map((p) => <option key={p.number} value={p.number}>{p.number} · {p.supplier_name}</option>)}</select></label>
            <label>Item<select required value={amend.item_code} onChange={(e) => setAmend({ ...amend, item_code: e.target.value })}>
              <option value="">Choose…</option>{(amendPo?.lines || []).map((l) => <option key={l.item_code} value={l.item_code}>{l.item_code} (now {l.quantity})</option>)}</select></label>
            <label>New ordered quantity<input type="number" min="1" required value={amend.quantity} onChange={(e) => setAmend({ ...amend, quantity: e.target.value })} /></label>
          </div>
          <ReasonField value={amend.reason} onChange={(v) => setAmend({ ...amend, reason: v })} />
          <div><button className="btn" disabled={busy}>Amend order</button></div>
        </form>)}
      <div className="card">
        <div className="card-head"><h2>Purchase orders</h2></div>
        {pos.length === 0 ? <Empty>No orders yet.</Empty> : (
          <div className="table-wrap"><table>
            <thead><tr><th>Order</th><th>Supplier</th><th>Date</th><th>Items</th><th className="num">Total</th><th>Receipts</th></tr></thead>
            <tbody>{pos.map((p) => (
              <tr key={p.number}>
                <td className="mono">{p.number}</td><td>{p.supplier_name}</td><td className="mono muted">{p.date}</td>
                <td className="muted">{p.lines.map((l) => `${l.quantity} × ${l.item_code}`).join(', ')}</td>
                <td className="mono num">{p.total.text}</td>
                <td className="mono muted">{p.receipts.map((r) => r.number).join(', ') || '—'}</td>
              </tr>))}</tbody>
          </table></div>)}
      </div>
    </>
  )
}
