import { useCallback, useEffect, useState } from 'react'
import { api, onUnauthorized, setCsrf } from './api.js'
import { Icon, Loading, Toast } from './components/ui.jsx'
import Login from './pages/Login.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Invoices from './pages/Invoices.jsx'
import InvoiceDetail from './pages/InvoiceDetail.jsx'
import NewInvoice from './pages/NewInvoice.jsx'
import PurchaseOrders from './pages/PurchaseOrders.jsx'
import Suppliers from './pages/Suppliers.jsx'
import Alerts from './pages/Alerts.jsx'
import Users from './pages/Users.jsx'
import Account from './pages/Account.jsx'
import Settings from './pages/Settings.jsx'

// Very small hash router: #/invoices/INV-3301 -> ['invoices', 'INV-3301'], #/invoices?status=PAID -> query {status:'PAID'}
function readRoute() {
  const [path, query = ''] = window.location.hash.replace(/^#\/?/, '').split('?')
  return { parts: path.split('/').filter(Boolean).map(decodeURIComponent), query: Object.fromEntries(new URLSearchParams(query)) }
}
function useRoute() {
  const [route, setRoute] = useState(readRoute)
  useEffect(() => {
    const onChange = () => { setRoute(readRoute()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])
  return route
}

function loadTheme() {
  try { return localStorage.getItem('twpg-theme') || 'dark' } catch { return 'dark' }
}

const NAV = [
  ['', 'home', 'Dashboard'],
  ['invoices', 'inbox', 'Invoices'],
  ['orders', 'box', 'Orders & receipts'],
  ['suppliers', 'users', 'Suppliers'],
  ['alerts', 'bell', 'Alerts'],
]

export default function App() {
  const { parts, query } = useRoute()
  const [theme, setTheme] = useState(loadTheme)
  const [toast, setToast] = useState(null)
  const [user, setUser] = useState(undefined) // undefined = still checking, null = logged out
  const notify = useCallback((text, kind = 'ok') => setToast({ text, kind, at: Date.now() }), [])
  const clearToast = useCallback(() => setToast(null), [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try { localStorage.setItem('twpg-theme', theme) } catch { /* private mode: theme just isn't remembered */ }
  }, [theme])
  useEffect(() => {
    onUnauthorized(() => setUser(null))
    api.get('/me').then((r) => setUser(r.user)).catch(() => setUser(null))
  }, [])

  const logout = async () => {
    try { await api.post('/logout') } catch { /* already logged out */ }
    setCsrf(null); setUser(null); window.location.hash = '#/'
  }

  const themeButton = (
    <button className="btn ghost theme-toggle" onClick={() => setTheme(theme === 'dark' ? 'light' : 'dark')}
      aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
      title={theme === 'dark' ? 'Light mode' : 'Dark mode'}>
      <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
    </button>)

  if (user === undefined) return <div className="login-wrap"><Loading /></div>
  if (user === null) return <>{themeButton}<Login onLogin={(u) => { setUser(u); notify(`Welcome, ${u.display_name}`) }} /></>

  const [page, param] = parts
  const props = { notify, user }
  let content
  if (page === 'invoices' && param) content = <InvoiceDetail key={param} number={param} {...props} />
  else if (page === 'invoices') content = <Invoices status={query.status || ''} />
  else if (page === 'new-invoice') content = <NewInvoice {...props} />
  else if (page === 'orders') content = <PurchaseOrders {...props} />
  else if (page === 'suppliers') content = <Suppliers {...props} />
  else if (page === 'alerts') content = <Alerts status={query.status || 'OPEN'} user={user} />
  else if (page === 'users' && user.is_manager) content = <Users {...props} />
  else if (page === 'settings' && user.is_manager) content = <Settings {...props} />
  else if (page === 'account') content = <Account {...props} />
  else content = <Dashboard />

  return (
    <div className="shell">
      <nav className="side" aria-label="Main">
        <div className="brand"><span className="brand-mark"><Icon name="shield" size={17} /></span>ThreeWay Pay Guard</div>
        {[...NAV, ...(user.is_manager ? [['users', 'users', 'Users'], ['settings', 'gear', 'Settings']] : [])].map(([path, icon, text]) => (
          <a key={path} href={`#/${path}`} className={`nav ${(page || '') === path ? 'on' : ''}`}
            aria-current={(page || '') === path ? 'page' : undefined}>
            <Icon name={icon} /><span>{text}</span>
          </a>
        ))}
        <div className="side-user">
          <a className="who" href="#/account" title="My account: change password">{user.display_name}</a>
          <div className={`role-tag ${user.role}`}>{user.role_label}</div>
          <a className="side-link" href="#/account">My account</a>
          <button className="btn ghost small" onClick={logout}><Icon name="logout" size={15} /> Log out</button>
        </div>
        <div className="side-foot">COE203 · PythonHub Team</div>
      </nav>
      <main className="main">{content}</main>
      {themeButton}
      <Toast toast={toast} onDone={clearToast} />
    </div>
  )
}
