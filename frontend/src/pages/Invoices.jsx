import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Empty, Icon, Loading, Pill, label, useApi } from '../components/ui.jsx'

const FILTERS = ['', 'RECEIVED', 'RECHECK', 'ON_HOLD', 'NEEDS_APPROVAL', 'READY_TO_PAY', 'PAID', 'REJECTED']

// The status filter lives in the URL (#/invoices?status=ON_HOLD), so dashboard cards can link here.
export default function Invoices({ status }) {
  const [text, setText] = useState('')
  const [q, setQ] = useState('')
  useEffect(() => { const t = setTimeout(() => setQ(text), 250); return () => clearTimeout(t) }, [text])
  const [rows, error] = useApi(() => api.get(`/invoices?status=${encodeURIComponent(status)}&q=${encodeURIComponent(q)}`), [status, q])
  const setStatus = (f) => { window.location.hash = f ? `#/invoices?status=${f}` : '#/invoices' }

  return (
    <>
      <div className="topbar">
        <div><h1>Invoices{status ? ` · ${label(status)}` : ''}</h1><div className="sub">Every supplier bill and the decision it got</div></div>
        <a className="btn" href="#/new-invoice"><Icon name="plus" size={16} /> New invoice</a>
      </div>
      <div className="card">
        <div className="toolbar">
          <div className="tabs" role="tablist">
            {FILTERS.map((f) => (
              <button key={f} role="tab" aria-selected={status === f} className={`tab ${status === f ? 'on' : ''}`}
                onClick={() => setStatus(f)}>{f ? label(f) : 'All'}</button>))}
          </div>
          <input type="search" placeholder="Search invoice, supplier, PO…" value={text} onChange={(e) => setText(e.target.value)} aria-label="Search invoices" />
        </div>
        {error && <Empty>Could not load invoices: {error}</Empty>}
        {!rows && !error && <Loading />}
        {rows && rows.length === 0 && <Empty>No invoices with this status.</Empty>}
        {rows && rows.length > 0 && (
          <div className="table-wrap"><table>
            <thead><tr><th>Invoice</th><th>Supplier no.</th><th>Supplier</th><th>Order</th><th>Date</th><th className="num">Total</th><th>Status</th></tr></thead>
            <tbody>{rows.map((i) => (
              <tr key={i.number} className="click" onClick={() => { window.location.hash = `#/invoices/${i.number}` }}>
                <td className="mono"><a href={`#/invoices/${i.number}`}>{i.number}</a></td>
                <td className="mono muted">{i.supplier_invoice_no}</td><td>{i.supplier_name}</td>
                <td className="mono muted">{i.po_number}</td><td className="mono muted">{i.date}</td>
                <td className="mono num">{i.total.text}</td><td><Pill value={i.status} /></td>
              </tr>))}</tbody>
          </table></div>)}
      </div>
    </>
  )
}
