import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { Empty, Loading, Pill, ReasonField, useApi } from '../components/ui.jsx'

const emptyForm = { name: '', email: '', iban: '', shared_iban_reason: '' }

export default function Suppliers({ notify, user }) {
  const [rows, error, reload] = useApi(() => api.get('/suppliers'))
  const [form, setForm] = useState(emptyForm)
  const [similar, setSimilar] = useState([])
  const [bank, setBank] = useState({ code: '', iban: '', reason: '', shared_iban_reason: '' })
  const [busy, setBusy] = useState(false)

  // Duplicate supplier warning while typing (name, email or IBAN already used).
  useEffect(() => {
    setSimilar([])
    if (form.name.trim().length < 3 && !form.email && form.iban.replace(/\s/g, '').length < 10) return
    const t = setTimeout(() => {
      const qs = new URLSearchParams({ name: form.name, email: form.email, iban: form.iban })
      api.get(`/suppliers/similar?${qs}`).then(setSimilar).catch(() => {})
    }, 300)
    return () => clearTimeout(t)
  }, [form.name, form.email, form.iban])

  const send = async (fn, ok, reset) => {
    setBusy(true)
    try { const r = await fn(); notify(ok(r)); reset(); reload() } catch (e) { notify(e.message, 'error') } finally { setBusy(false) }
  }
  const sharedIban = similar.some((s) => s.reasons.some((r) => r.includes('IBAN')))
  const blocked = similar.some((s) => s.exact)

  if (error) return <Empty>{error}</Empty>
  if (!rows) return <Loading />
  return (
    <>
      <div className="topbar"><div><h1>Suppliers</h1><div className="sub">A bank account change puts every unpaid invoice of that supplier on hold for 14 days.</div></div></div>
      <div className="card">
        <div className="table-wrap"><table>
          <thead><tr><th>Code</th><th>Name</th><th>Email</th><th>IBAN</th><th>Bank change hold</th></tr></thead>
          <tbody>{rows.map((s) => (
            <tr key={s.code}><td className="mono">{s.code}</td><td>{s.name}</td><td className="muted">{s.email}</td>
              <td className="mono muted">{s.iban}{s.shared_iban_reason && <div style={{ fontSize: 12 }}>shared IBAN allowed: {s.shared_iban_reason}</div>}</td>
              <td>{s.bank_hold_days_left > 0
                ? <><Pill value="HOLD" /> <span className="muted">{s.bank_hold_days_left} day(s) left</span></>
                : s.bank_changed_on ? <span className="muted mono">changed {s.bank_changed_on}, ended</span> : <span className="muted">—</span>}</td></tr>))}</tbody>
        </table></div>
      </div>
      <div className="grid-2" style={{ gridTemplateColumns: '1fr 1fr' }}>
        <form className="card stack" onSubmit={(e) => { e.preventDefault(); send(() => api.post('/suppliers', form), (r) => `${r.code} ${r.name} added`, () => setForm(emptyForm)) }}>
          <h2>Add supplier</h2>
          <p className="muted" style={{ fontSize: 14 }}>The code (S-1, S-2, …) is given automatically.</p>
          <div className="form-grid">
            <label>Company name<input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
            <label>Email<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></label>
            <label>IBAN<input value={form.iban} placeholder="TR33 0006 1005 …" onChange={(e) => setForm({ ...form, iban: e.target.value })} /><span className="help">The checksum is verified</span></label>
          </div>
          {similar.length > 0 && (
            <div className={`notice ${blocked || sharedIban ? 'bad' : 'warn'}`} role="alert">
              {similar.map((s) => <div key={s.code}><b>{s.code} {s.name}</b>: {s.reasons.join(', ')}</div>)}
              {blocked && <div style={{ marginTop: 6 }}>This looks like the same supplier. It can't be added twice.</div>}
            </div>)}
          {sharedIban && !blocked && (user.is_manager
            ? <ReasonField label="Manager: reason to allow a shared IBAN" value={form.shared_iban_reason} onChange={(v) => setForm({ ...form, shared_iban_reason: v })} />
            : <div className="notice">Another supplier uses this IBAN. Only a manager can allow that.</div>)}
          <div><button className="btn" disabled={busy || blocked}>Add supplier</button></div>
        </form>
        <form className="card stack" onSubmit={(e) => { e.preventDefault(); send(() => api.post(`/suppliers/${encodeURIComponent(bank.code)}/bank`, bank), (r) => `Bank of ${r.supplier.name} changed. ${r.rechecked.length} unpaid invoice(s) re-checked and held for 14 days.`, () => setBank({ code: '', iban: '', reason: '', shared_iban_reason: '' })) }}>
          <h2>Change bank account</h2>
          <p className="muted" style={{ fontSize: 14 }}>Fraudsters often ask companies to “update” a supplier's bank details. Call the supplier on a number you already know first.</p>
          <div className="form-grid">
            <label>Supplier<select required value={bank.code} onChange={(e) => setBank({ ...bank, code: e.target.value })}>
              <option value="">Choose…</option>{rows.map((s) => <option key={s.code} value={s.code}>{s.code} · {s.name}</option>)}</select></label>
            <label>New IBAN<input required value={bank.iban} onChange={(e) => setBank({ ...bank, iban: e.target.value })} /></label>
          </div>
          <ReasonField value={bank.reason} onChange={(v) => setBank({ ...bank, reason: v })} placeholder="e.g. Supplier letter dated 20 Nov, confirmed by phone" />
          <div><button className="btn danger" disabled={busy}>Change bank account</button></div>
        </form>
      </div>
    </>
  )
}
