import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Empty, LinesEditor, Loading, Pill, useApi } from '../components/ui.jsx'

const blank = () => [{ item_code: '', quantity: '', unit_price: '' }]

export default function NewInvoice({ notify }) {
  const [pos, error] = useApi(() => api.get('/purchase-orders'))
  // Supplier invoice number and date are NEVER auto-filled: they must be copied from the real bill.
  const [form, setForm] = useState({ po_number: '', supplier_invoice_no: '', date: '', duplicate_reason: '' })
  const [lines, setLines] = useState(blank)
  const [summary, setSummary] = useState(null)
  const [dupes, setDupes] = useState([])
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    setSummary(null)
    if (!form.po_number) return
    let alive = true
    api.get(`/purchase-orders/${encodeURIComponent(form.po_number)}/summary`).then((s) => alive && setSummary(s)).catch((e) => notify(e.message, 'error'))
    return () => { alive = false }
  }, [form.po_number, notify])

  // Early duplicate warning while typing the supplier's invoice number.
  useEffect(() => {
    setDupes([])
    if (!form.po_number || form.supplier_invoice_no.trim().length < 2) return
    const t = setTimeout(() => {
      api.get(`/invoices/check-number?po=${encodeURIComponent(form.po_number)}&number=${encodeURIComponent(form.supplier_invoice_no)}`)
        .then(setDupes).catch(() => {})
    }, 300)
    return () => clearTimeout(t)
  }, [form.po_number, form.supplier_invoice_no])

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const inv = await api.post('/invoices', { ...form, lines })
      notify(`${inv.number} saved${inv.status === 'ON_HOLD' ? ' and put ON HOLD (duplicate number)' : '. Now run the check.'}`)
      window.location.hash = `#/invoices/${inv.number}`
    } catch (err) { notify(err.message, 'error') } finally { setBusy(false) }
  }

  if (error) return <Empty>{error}</Empty>
  if (!pos) return <Loading />
  return (
    <>
      <div className="topbar"><div><h1>New supplier invoice</h1>
        <div className="sub">Copy the numbers from the supplier's bill. The app compares them with the order and the delivery.</div></div></div>
      <div className="grid-2">
        <form className="card stack" onSubmit={submit}>
          <div className="form-grid">
            <label>Purchase order<select required value={form.po_number} onChange={(e) => { setForm({ ...form, po_number: e.target.value }); setLines(blank()) }}>
              <option value="">Choose…</option>
              {pos.map((p) => <option key={p.number} value={p.number}>{p.number} · {p.supplier_name}</option>)}</select></label>
            <label>Supplier's invoice number<input required maxLength={40} value={form.supplier_invoice_no} onChange={(e) => setForm({ ...form, supplier_invoice_no: e.target.value })} placeholder="as printed on the bill" /></label>
            <label>Invoice date<input type="date" value={form.date} onChange={(e) => setForm({ ...form, date: e.target.value })} /><span className="help">Empty = today</span></label>
          </div>
          {dupes.length > 0 && (
            <div className="notice bad" role="alert">
              <b>This number is already used</b> by {dupes.map((i) => `${i.number} (${i.status.toLowerCase().replaceAll('_', ' ')}, ${i.total.text})`).join(', ')}.
              It may be the same bill sent twice. If you really must record it, give a reason: it will be saved ON HOLD.
              <label style={{ marginTop: 8 }}>Reason for recording it again<input value={form.duplicate_reason} minLength={5}
                onChange={(e) => setForm({ ...form, duplicate_reason: e.target.value })} placeholder="e.g. supplier re-sent with a different date" /></label>
            </div>)}
          <div className="section-title">Billed lines</div>
          <LinesEditor lines={lines} setLines={setLines} items={summary ? summary.items : null} picker idPrefix="inv-item" />
          <div className="actions"><button className="btn" disabled={busy || (dupes.length > 0 && form.duplicate_reason.trim().length < 5)}>{busy ? 'Saving…' : 'Save invoice'}</button><a className="btn ghost" href="#/invoices">Cancel</a></div>
        </form>
        <div className="stack">
          {!summary && <div className="card"><Empty>Choose a purchase order to see its items and its existing invoices.</Empty></div>}
          {summary && (
            <>
              <div className="card">
                <div className="card-head"><h2>{summary.purchase_order.number} · what can still be billed</h2></div>
                <div className="table-wrap"><table>
                  <thead><tr><th>Item</th><th className="num">Ordered</th><th className="num">Received</th><th className="num">Billed</th><th className="num">Left</th></tr></thead>
                  <tbody>{summary.items.map((i) => (
                    <tr key={i.item_code}><td><span className="mono">{i.item_code}</span><div className="muted" style={{ fontSize: 12.5 }}>{i.description} · {i.unit_price.text}</div></td>
                      <td className="mono num">{i.ordered}</td><td className="mono num">{i.received}</td><td className="mono num">{i.billed}</td>
                      <td className={`mono num ${i.billable_remaining === 0 ? 'diff-warn' : ''}`}>{i.billable_remaining}</td></tr>))}</tbody>
                </table></div>
              </div>
              <div className="card">
                <div className="card-head"><h2>Invoices already entered for this PO</h2></div>
                {summary.invoices.length === 0 ? <Empty>None yet.</Empty> : (
                  <ul className="history">{summary.invoices.map((i) => (
                    <li key={i.number}><div style={{ display: 'flex', gap: 10, alignItems: 'center' }}><a className="mono" href={`#/invoices/${i.number}`}>{i.number}</a>
                      <span className="mono muted">{i.supplier_invoice_no}</span><Pill value={i.status} /></div>
                      <div className="muted mono" style={{ fontSize: 12.5 }}>{i.date} · {i.total.text} · {i.lines.map((l) => `${l.quantity} × ${l.item_code}`).join(', ')}</div></li>))}</ul>)}
              </div>
            </>)}
        </div>
      </div>
    </>
  )
}
