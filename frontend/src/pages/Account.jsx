import { useState } from 'react'
import { api } from '../api.js'

export default function Account({ notify, user }) {
  const [form, setForm] = useState({ current_password: '', new_password: '', repeat: '' })
  const [busy, setBusy] = useState(false)
  const submit = async (e) => {
    e.preventDefault()
    if (form.new_password !== form.repeat) { notify('The two new passwords are not the same.', 'error'); return }
    setBusy(true)
    try {
      await api.post('/me/password', form)
      notify('Password changed.')
      setForm({ current_password: '', new_password: '', repeat: '' })
    } catch (err) { notify(err.message, 'error') } finally { setBusy(false) }
  }
  return (
    <>
      <div className="topbar"><div><h1>My account</h1><div className="sub">{user.display_name} · {user.username} · {user.role_label}</div></div></div>
      <form className="card stack" style={{ maxWidth: 480 }} onSubmit={submit}>
        <h2>Change my password</h2>
        <label>Current password<input type="password" autoComplete="current-password" required value={form.current_password} onChange={(e) => setForm({ ...form, current_password: e.target.value })} /></label>
        <label>New password<input type="password" autoComplete="new-password" required value={form.new_password} onChange={(e) => setForm({ ...form, new_password: e.target.value })} /><span className="help">At least 8 characters, letters and numbers.</span></label>
        <label>Repeat new password<input type="password" autoComplete="new-password" required value={form.repeat} onChange={(e) => setForm({ ...form, repeat: e.target.value })} /></label>
        <div><button className="btn" disabled={busy}>Change password</button></div>
      </form>
    </>
  )
}
