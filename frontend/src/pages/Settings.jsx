import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import { Icon, Loading, Pill } from '../components/ui.jsx'

const BASE = '/settings/notifications'
const GMAIL_HELP = 'https://support.google.com/accounts/answer/185833'

// Manager only. Secrets are write-only: the server only says "set / not set".
export default function Settings({ notify }) {
  const [status, setStatus] = useState(null)
  const [error, setError] = useState('')
  const load = () => api.get(BASE).then((s) => { setStatus(s); setError('') }).catch((e) => setError(e.message))
  useEffect(() => { load() }, [])

  return (
    <>
      <div className="topbar"><div><h1>Notifications</h1>
        <div className="sub">Where Pay Guard sends an alert when an invoice is put on hold or needs a manager.</div></div></div>
      {error && <div className="notice bad">{error}</div>}
      {!status && !error && <Loading />}
      {status && <div className="settings-cols">
        <TelegramCard status={status.telegram} reload={load} notify={notify} />
        <EmailCard status={status.email} reload={load} notify={notify} />
      </div>}
      <p className="help">Saved in the <span className="mono">.env</span> file on this computer and used at once.
        A value set as a system environment variable wins the next time the app starts.</p>
    </>
  )
}

// ------------------------------------------------------------------ Telegram
function TelegramCard({ status, reload, notify }) {
  const [details, setDetails] = useState({ loading: true })
  const [editToken, setEditToken] = useState(false)
  const [reconnect, setReconnect] = useState(false)
  const [cleared, setCleared] = useState(false)
  const checkTelegram = () => {
    setDetails({ loading: true })
    api.get(`${BASE}/telegram/details`).then(setDetails).catch((e) => setDetails({ error: e.message }))
  }
  // Asked separately, so the page never waits for Telegram (an offline laptop opens it at once).
  useEffect(() => { if (status.token_set) checkTelegram(); else setDetails({}) }, [status])

  const tokenDone = status.token_set && !editToken
  const chatDone = status.chat_set && !reconnect
  const step = !tokenDone ? 1 : !chatDone ? 2 : 3

  return (
    <section className="card stack" aria-labelledby="tg-title">
      <div className="card-head" style={{ marginBottom: 0 }}>
        <h2 id="tg-title">Telegram</h2>
        <Ready on={status.token_set && status.chat_set} />
      </div>
      {status.token_set && details.error && <div className="notice bad" role="alert">{details.error}
        {' '}<button type="button" className="link-btn" onClick={checkTelegram}>Try again</button></div>}
      <ol className="steps">
        <Step n={1} state={tokenDone ? 'done' : 'now'} title="Create a bot and paste its token">
          {tokenDone
            ? <p className="step-line">Token saved{bot(details)}.{' '}
              <button type="button" className="link-btn" onClick={() => setEditToken(true)}>Use another bot</button></p>
            : <TokenForm hasToken={status.token_set} onCancel={status.token_set ? () => setEditToken(false) : null}
              onSaved={(r) => {
                setEditToken(false); setReconnect(false); setCleared(r.chat_cleared)
                notify(`Bot @${r.bot_username} saved.`); reload()
              }} />}
        </Step>
        <Step n={2} state={step < 2 ? 'later' : chatDone ? 'done' : 'now'} title="Connect the chat that gets the alerts">
          {step < 2 && <p className="step-line muted">Save a bot token first.</p>}
          {step >= 2 && chatDone && <p className="step-line">Sending to <b>{details.loading ? '…' : details.chat_title || 'the saved chat'}</b>.{' '}
            <button type="button" className="link-btn" onClick={() => setReconnect(true)}>Connect another chat</button></p>}
          {step === 2 && <>
            {cleared && <div className="notice warn">New bot saved. Connect a chat again: the old chat belonged to the previous bot.</div>}
            <ConnectFlow onCancel={status.chat_set ? () => setReconnect(false) : null}
              onConnected={(r) => {
                setReconnect(false); setCleared(false)
                notify(`Connected to ${r.chat_title}. A welcome message was sent there.`); reload()
              }} />
          </>}
        </Step>
        <Step n={3} state={step === 3 ? 'now' : 'later'} title="Check it works" last>
          {step < 3 ? <p className="step-line muted">Available after the chat is connected.</p>
            : <TestButton path={`${BASE}/telegram/test`} label="Send test message" notify={notify}
              note={<>From {details.bot_username ? `@${details.bot_username}` : 'your bot'} to <b>{details.chat_title || 'the saved chat'}</b></>} />}
        </Step>
      </ol>
    </section>
  )
}

const Ready = ({ on }) => <span className={`pill ${on ? 'SENT' : 'NOT_CONFIGURED'}`}>{on ? 'Ready' : 'Not set up'}</span>

const bot = (d) => (d.bot_username ? ` for @${d.bot_username}` : '')

function Step({ n, state, title, last, children }) {
  return (
    <li className={`step ${state} ${last ? 'last' : ''}`} aria-current={state === 'now' ? 'step' : undefined}>
      <span className="step-n" aria-hidden="true">{state === 'done' ? <Icon name="check" size={14} /> : n}</span>
      <div className="step-body"><h3>{title}{state === 'done' && <span className="sr-only"> (done)</span>}</h3>{children}</div>
    </li>
  )
}

function TokenForm({ hasToken, onSaved, onCancel }) {
  const [token, setToken] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try { const r = await api.post(`${BASE}/telegram/token`, { token }); setToken(''); onSaved(r) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <form className="stack" style={{ gap: 12 }} onSubmit={submit}>
      <ol className="guide">
        <li>Open <a href="https://t.me/BotFather" target="_blank" rel="noreferrer">@BotFather</a> in Telegram and send <span className="mono">/newbot</span>.</li>
        <li>Choose a name and a username ending in <span className="mono">bot</span>.</li>
        <li>BotFather replies with a token like <span className="mono">123456789:AAE…</span>. Paste it here.</li>
      </ol>
      {hasToken && <div className="notice warn">Saving a new token disconnects the current chat. You connect again in step 2.</div>}
      <label>Bot token<input type="password" autoComplete="off" spellCheck="false" required value={token}
        onChange={(e) => setToken(e.target.value)} placeholder="123456789:AAE…" /></label>
      {error && <div className="form-error" role="alert">{error}</div>}
      <div className="actions">
        <button className="btn" disabled={busy || !token.trim()}><Icon name="check" size={15} />{busy ? 'Checking with Telegram…' : 'Check and save'}</button>
        {onCancel && <button type="button" className="btn ghost" onClick={onCancel}>Keep current bot</button>}
      </div>
    </form>
  )
}

function ConnectFlow({ onConnected, onCancel }) {
  const [link, setLink] = useState(null)       // {code, link, group_link, expires_in, until}
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [expired, setExpired] = useState(false)
  const [now, setNow] = useState(Date.now())
  const inFlight = useRef(false)
  const done = useRef(onConnected)
  done.current = onConnected

  const start = async () => {
    setBusy(true); setError(''); setExpired(false)
    try { const r = await api.post(`${BASE}/telegram/connect`); const t = Date.now(); setNow(t); setLink({ ...r, until: t + r.expires_in * 1000 }) }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }

  // While a code is open: ask the server every 2 s whether someone pressed Start; stop when it expires.
  useEffect(() => {
    if (!link || expired) return undefined
    let alive = true
    const tick = async () => {
      setNow(Date.now())
      if (Date.now() >= link.until) { setExpired(true); return }
      if (inFlight.current) return
      inFlight.current = true
      try {
        const r = await api.post(`${BASE}/telegram/poll`, { code: link.code })
        if (alive && r.connected) { setLink(null); done.current(r) }
        else if (alive) setError('')
      } catch (err) {
        if (!alive) return
        if (err.status === 400 && /expired/i.test(err.message)) setExpired(true)
        else setError(err.message)            // e.g. cannot reach Telegram: keep trying until the code expires
      } finally { inFlight.current = false }
    }
    const id = setInterval(tick, 2000)
    const clock = setInterval(() => setNow(Date.now()), 1000)
    return () => { alive = false; clearInterval(id); clearInterval(clock) }
  }, [link, expired])

  if (!link) {
    return (
      <div className="stack" style={{ gap: 12 }}>
        <p className="step-line">Pay Guard makes a one-time link. You open it in Telegram and press <b>Start</b>; the chat is then saved here by itself.</p>
        {error && <div className="form-error" role="alert">{error}</div>}
        <div className="actions">
          <button type="button" className="btn" onClick={start} disabled={busy}><Icon name="send" size={15} />{busy ? 'Making a link…' : 'Connect'}</button>
          {onCancel && <button type="button" className="btn ghost" onClick={onCancel}>Keep current chat</button>}
        </div>
      </div>
    )
  }
  if (expired) {
    return (
      <div className="stack" style={{ gap: 12 }}>
        <div className="notice warn" role="status">This link has expired (links work for 10 minutes). Make a new one.</div>
        <div className="actions"><button type="button" className="btn" onClick={start} disabled={busy}><Icon name="refresh" size={15} />Make a new link</button>
          {onCancel && <button type="button" className="btn ghost" onClick={onCancel}>Keep current chat</button>}</div>
      </div>
    )
  }
  const left = Math.max(0, Math.ceil((link.until - now) / 1000))
  return (
    <div className="stack" style={{ gap: 12 }}>
      <div className="actions">
        <a className="btn" href={link.link} target="_blank" rel="noreferrer"><Icon name="send" size={15} />Open in Telegram</a>
        <a className="btn ghost" href={link.group_link} target="_blank" rel="noreferrer"><Icon name="users" size={15} />Add to a group</a>
      </div>
      <p className="help">For a group: pick the group in Telegram, add the bot, then send the <span className="mono">/start</span> message Telegram suggests.</p>
      <CopyField value={link.link} />
      <div className="waiting" role="status" aria-live="polite">
        <span className="dot" aria-hidden="true" />
        <span>Waiting for <b>Start</b> in Telegram… code expires in {Math.floor(left / 60)}:{String(left % 60).padStart(2, '0')}</span>
        <span className="drain" aria-hidden="true"><i style={{ width: `${(left / link.expires_in) * 100}%` }} /></span>
      </div>
      {error && <div className="notice bad" role="alert">{error} Still trying…</div>}
      {onCancel && <div><button type="button" className="btn ghost small" onClick={onCancel}>Cancel</button></div>}
    </div>
  )
}

function CopyField({ value }) {
  const ref = useRef(null)
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    try { await navigator.clipboard.writeText(value) } catch { ref.current.select(); document.execCommand('copy') }
    setCopied(true); setTimeout(() => setCopied(false), 1800)
  }
  return (
    <label>Or send this link to the phone that has Telegram
      <div className="copy-row">
        <input ref={ref} readOnly value={value} className="mono" onFocus={(e) => e.target.select()} />
        <button type="button" className="btn ghost" onClick={copy}><Icon name={copied ? 'check' : 'copy'} size={15} />{copied ? 'Copied' : 'Copy'}</button>
      </div>
    </label>
  )
}

function TestButton({ path, label, note, notify, disabled }) {
  const [busy, setBusy] = useState(false)
  const [result, setResult] = useState(null)
  const run = async () => {
    setBusy(true); setResult(null)
    try {
      const r = await api.post(path); setResult(r)
      if (r.status === 'SENT') notify(`${label.replace('Send ', '')} sent.`)
    } catch (err) { setResult({ status: 'FAILED', detail: err.message }) } finally { setBusy(false) }
  }
  return (
    <div className="stack" style={{ gap: 10 }}>
      {note && <p className="step-line">{note}</p>}
      <div className="actions">
        <button type="button" className="btn ghost" onClick={run} disabled={busy || disabled}><Icon name="send" size={15} />{busy ? 'Sending…' : label}</button>
        {result && <Pill value={result.status} />}
      </div>
      {result && result.status !== 'SENT' && <div className={`notice ${result.status === 'FAILED' ? 'bad' : 'warn'}`} role="alert">{result.detail}</div>}
      {result && result.status === 'SENT' && <p className="help">{result.detail}</p>}
    </div>
  )
}

// --------------------------------------------------------------------- email
function EmailCard({ status, reload, notify }) {
  const [form, setForm] = useState({ host: status.host || 'smtp.gmail.com', port: status.port || 587,
    user: status.user, password: '', to: status.to })
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })
  const gmail = form.host.trim().toLowerCase() === 'smtp.gmail.com'
  const submit = async (e) => {
    e.preventDefault(); setBusy(true); setError('')
    try { await api.post(`${BASE}/email`, form); setForm({ ...form, password: '' }); notify('Email settings saved.'); reload() }
    catch (err) { setError(err.message) } finally { setBusy(false) }
  }
  return (
    <section className="card stack" aria-labelledby="mail-title">
      <div className="card-head" style={{ marginBottom: 0 }}>
        <h2 id="mail-title">Email</h2>
        <Ready on={status.configured} />
      </div>
      <form className="stack" style={{ gap: 12 }} onSubmit={submit}>
        <div className="actions">
          <button type="button" className={`tab ${gmail && Number(form.port) === 587 ? 'on' : ''}`}
            onClick={() => setForm({ ...form, host: 'smtp.gmail.com', port: 587 })}>Gmail</button>
          <span className="help">Fills in smtp.gmail.com and port 587. Other providers: type their SMTP server.</span>
        </div>
        <div className="form-grid" style={{ gridTemplateColumns: 'minmax(0, 1fr) 96px' }}>
          <label>SMTP server<input required value={form.host} onChange={set('host')} spellCheck="false" /></label>
          <label>Port<input required inputMode="numeric" value={form.port} onChange={set('port')} /></label>
        </div>
        <label>Send from (email account)<input type="email" required autoComplete="off" value={form.user} onChange={set('user')} placeholder="team@gmail.com" /></label>
        <label>{gmail ? 'App Password' : 'Password'}
          <input type="password" autoComplete="new-password" value={form.password} onChange={set('password')} required={!status.password_set}
            placeholder={status.password_set ? '•••••••• saved. Leave empty to keep it' : gmail ? '16 letters, e.g. abcd efgh ijkl mnop' : ''} />
          {gmail && <span className="help">Not your normal Gmail password. Turn on 2-Step Verification, then create one
            in <a className="link-btn" href={GMAIL_HELP} target="_blank" rel="noreferrer">Google App Passwords</a>.</span>}
        </label>
        <label>Send alerts to<input type="email" required value={form.to} onChange={set('to')} placeholder="manager@example.com" /></label>
        {error && <div className="form-error" role="alert">{error}</div>}
        <div><button className="btn" disabled={busy}><Icon name="check" size={15} />{busy ? 'Saving…' : 'Save email settings'}</button></div>
      </form>
      <div className="divider" />
      <TestButton path={`${BASE}/email/test`} label="Send test email" notify={notify} disabled={!status.configured}
        note={status.configured ? <>From {status.user} to <b>{status.to}</b></> : <span className="muted">Save the settings first.</span>} />
    </section>
  )
}
