import { useEffect, useState } from 'react'
import { api, setCsrf } from '../api.js'
import { Icon } from '../components/ui.jsx'

const RULES = 'At least 8 characters, letters and numbers.'

// Three screens in one: first start (create the first manager), log in, and create an account.
export default function Login({ onLogin }) {
  const [mode, setMode] = useState(null) // 'setup' | 'login' | 'register'
  const [form, setForm] = useState({ display_name: '', username: '', password: '', repeat: '' })
  const [error, setError] = useState('')
  const [done, setDone] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    api.get('/setup-status').then((r) => setMode(r.needs_setup ? 'setup' : 'login')).catch(() => setMode('login'))
  }, [])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const go = (m) => { setMode(m); setError(''); setDone(''); setForm({ ...form, password: '', repeat: '' }) }

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (mode !== 'login' && form.password !== form.repeat) { setError('The two passwords are not the same.'); return }
    setBusy(true)
    try {
      setCsrf(null)
      if (mode === 'register') {
        const r = await api.post('/register', form)
        setDone(r.message)
        setMode('login')
        setForm({ display_name: '', username: form.username, password: '', repeat: '' })
      } else {
        const r = await api.post(mode === 'setup' ? '/setup' : '/login', form)
        setCsrf(r.csrf)
        onLogin(r.user)
      }
    } catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  if (!mode) return null
  const title = { setup: 'Welcome! Create the manager account', login: 'Log in', register: 'Create an account' }[mode]
  return (
    <div className="login-wrap">
      <form className="card login-card stack" onSubmit={submit}>
        <div className="brand" style={{ padding: 0, marginBottom: 4 }}><span className="brand-mark"><Icon name="shield" size={17} /></span>ThreeWay Pay Guard</div>
        <h1 style={{ fontSize: 22 }}>{title}</h1>
        {mode === 'setup' && <p className="muted" style={{ fontSize: 14 }}>This is the first start. The account you create now is the <b>manager</b>. Choose your own password: nobody else will know it. Other people can then create their own accounts, and you approve them.</p>}
        {mode === 'register' && <p className="muted" style={{ fontSize: 14 }}>Choose your own username and password. A manager must approve your account before you can log in.</p>}
        {mode === 'login' && <p className="muted" style={{ fontSize: 14 }}>Finance staff enter and check invoices. Managers also approve, reject and manage accounts.</p>}
        {done && <div className="notice" role="status" style={{ marginBottom: 0 }}>{done}</div>}
        {mode !== 'login' && <label>Full name<input required maxLength={60} value={form.display_name} onChange={set('display_name')} placeholder="e.g. Yiğit Bekir Kaya" /></label>}
        <label>Username<input autoFocus autoComplete="username" required maxLength={30} value={form.username} onChange={set('username')}
          placeholder={mode === 'login' ? '' : 'e.g. ybkaya (letters, numbers, _)'} /></label>
        <label>Password<input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required
          value={form.password} onChange={set('password')} />{mode !== 'login' && <span className="help">{RULES}</span>}</label>
        {mode !== 'login' && <label>Repeat password<input type="password" autoComplete="new-password" required value={form.repeat} onChange={set('repeat')} /></label>}
        {error && <div className="form-error" role="alert">{error}</div>}
        <button className="btn" disabled={busy}><Icon name={mode === 'login' ? 'lock' : 'plus'} size={15} />
          {busy ? 'Please wait…' : { setup: 'Create manager account', login: 'Log in', register: 'Create account' }[mode]}</button>
        {mode === 'login' && <p className="help">No account yet? <button type="button" className="link-btn" onClick={() => go('register')}>Create an account</button></p>}
        {mode === 'register' && <p className="help">Already have an account? <button type="button" className="link-btn" onClick={() => go('login')}>Log in</button></p>}
        {mode === 'login' && <p className="help">Forgot your password? Ask a manager to reset it.</p>}
      </form>
    </div>
  )
}
