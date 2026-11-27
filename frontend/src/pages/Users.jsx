import { useState } from 'react'
import { api } from '../api.js'
import { Empty, Loading, useApi } from '../components/ui.jsx'

const LABEL = { STAFF: 'Finance staff', MANAGER: 'Manager' }

// Manager only: approve new accounts, change roles, turn accounts off, reset a forgotten password.
export default function Users({ notify, user }) {
  const [rows, error, reload] = useApi(() => api.get('/users'))
  const [temp, setTemp] = useState(null)
  const [busy, setBusy] = useState(false)
  const act = async (fn, ok) => {
    setBusy(true)
    try { const r = await fn(); if (ok) notify(ok(r)); reload(); return r } catch (e) { notify(e.message, 'error') } finally { setBusy(false) }
  }
  if (error) return <Empty>{error}</Empty>
  if (!rows) return <Loading />
  const waiting = rows.filter((r) => !r.active)
  const active = rows.filter((r) => r.active)
  return (
    <>
      <div className="topbar"><div><h1>Users</h1>
        <div className="sub">People create their own account and password on the login page. You decide who gets in and with which role.</div></div></div>

      {temp && (
        <div className="notice warn" role="alert">
          Temporary password for <b>{temp.username}</b>: <span className="mono" style={{ fontSize: 16 }}>{temp.password}</span><br />
          Give it to them in person. It is shown only now. They should change it under <b>My account</b> after logging in.
          <div style={{ marginTop: 8 }}><button className="btn ghost small" onClick={() => setTemp(null)}>Done, hide it</button></div>
        </div>)}

      <div className="card">
        <div className="card-head"><h2>Waiting for approval / turned off</h2></div>
        {waiting.length === 0 ? <Empty>No accounts waiting.</Empty> : (
          <div className="table-wrap"><table>
            <thead><tr><th>Name</th><th>Username</th><th>Created</th><th>Give access as</th></tr></thead>
            <tbody>{waiting.map((r) => (
              <tr key={r.username}><td>{r.display_name}</td><td className="mono">{r.username}</td><td className="mono muted">{r.created_at}</td>
                <td><div className="actions">
                  <button className="btn good small" disabled={busy} onClick={() => act(() => api.post(`/users/${r.username}/approve`, { role: 'STAFF' }), () => `${r.username} approved as Finance staff`)}>Finance staff</button>
                  <button className="btn small" disabled={busy} onClick={() => act(() => api.post(`/users/${r.username}/approve`, { role: 'MANAGER' }), () => `${r.username} approved as Manager`)}>Manager</button>
                </div></td></tr>))}</tbody>
          </table></div>)}
      </div>

      <div className="card">
        <div className="card-head"><h2>Active accounts</h2></div>
        <div className="table-wrap"><table>
          <thead><tr><th>Name</th><th>Username</th><th>Role</th><th>Actions</th></tr></thead>
          <tbody>{active.map((r) => {
            const me = r.username === user.username
            return (
              <tr key={r.username}><td>{r.display_name}{me && <span className="muted"> (you)</span>}{r.locked ? <span className="diff-bad"> · locked 15 min</span> : null}</td>
                <td className="mono">{r.username}</td>
                <td><select aria-label={`Role of ${r.username}`} value={r.role} disabled={busy}
                  onChange={(e) => act(() => api.post(`/users/${r.username}/role`, { role: e.target.value }), () => `${r.username} is now ${LABEL[e.target.value]}`)}>
                  <option value="STAFF">Finance staff</option><option value="MANAGER">Manager</option></select></td>
                <td><div className="actions">
                  {!me && <button className="btn ghost small" disabled={busy} onClick={() => act(() => api.post(`/users/${r.username}/reset-password`)).then((x) => x && setTemp({ username: r.username, password: x.temporary_password }))}>Reset password</button>}
                  {!me && <button className="btn danger small" disabled={busy} onClick={() => act(() => api.post(`/users/${r.username}/deactivate`), () => `${r.username} can no longer log in`)}>Turn off</button>}
                </div></td></tr>)
          })}</tbody>
        </table></div>
      </div>
    </>
  )
}
