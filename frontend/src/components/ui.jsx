import { useEffect, useState } from 'react'

const paths = {
  home: <path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />,
  inbox: <><path d="M3 13h5l1 3h6l1-3h5" /><path d="M5 5h14l2 8v6a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1v-6z" /></>,
  file: <><path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z" /><path d="M14 3v5h5" /></>,
  box: <><path d="M3 7l9-4 9 4-9 4z" /><path d="M3 7v10l9 4 9-4V7" /><path d="M12 11v10" /></>,
  users: <><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14a6 6 0 0 1 3.5 6" /></>,
  bell: <><path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 7.5 2.5 7.5h-17S6 15 6 9z" /><path d="M10 20a2 2 0 0 0 4 0" /></>,
  shield: <><path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z" /><path d="M9 12l2 2 4-4" /></>,
  alert: <><path d="M12 3l10 18H2z" /><path d="M12 10v4M12 17.5v.01" /></>,
  sun: <><circle cx="12" cy="12" r="4" /><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" /></>,
  moon: <path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5z" />,
  plus: <path d="M12 5v14M5 12h14" />,
  play: <path d="M7 4l13 8-13 8z" />,
  x: <path d="M6 6l12 12M18 6L6 18" />,
  arrow: <path d="M5 12h14M13 6l6 6-6 6" />,
  back: <path d="M19 12H5M11 6l-6 6 6 6" />,
  logout: <><path d="M15 4h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1h-4" /><path d="M10 17l-5-5 5-5M5 12h11" /></>,
  lock: <><rect x="4" y="11" width="16" height="10" rx="2" /><path d="M8 11V7a4 4 0 0 1 8 0v4" /></>,
  check: <path d="M5 12l5 5 9-10" />,
  send: <><path d="M21 3L10 14" /><path d="M21 3l-7 18-4-7-7-4z" /></>,
  copy: <><rect x="9" y="9" width="11" height="11" rx="2" /><path d="M5 15V5a1 1 0 0 1 1-1h9" /></>,
  gear: <><circle cx="12" cy="12" r="3" /><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1" /></>,
  refresh: <><path d="M20 11a8 8 0 0 0-14.5-4.5L4 8" /><path d="M4 4v4h4" /><path d="M4 13a8 8 0 0 0 14.5 4.5L20 16" /><path d="M20 20v-4h-4" /></>,
}

export function Icon({ name, size = 18 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>
  )
}

const LABELS = {
  PAY: 'Pay', ASK_MANAGER: 'Ask manager', HOLD: 'Hold',
  RECEIVED: 'Not checked', RECHECK: 'Requires recheck', READY_TO_PAY: 'Ready to pay', NEEDS_APPROVAL: 'Needs approval',
  ON_HOLD: 'On hold', PAID: 'Paid', REJECTED: 'Rejected',
  SENT: 'Sent', FAILED: 'Failed', NOT_CONFIGURED: 'Not configured', PENDING: 'Pending',
  OPEN: 'Open', RESOLVED: 'Resolved', HIGH: 'High', MEDIUM: 'Medium', LOW: 'Low', INFO: 'Info',
  APPROVED: 'Approved', REOPENED: 'Reopened',
}
export const label = (value) => LABELS[value] || value

export function Pill({ value }) {
  return <span className={`pill ${value}`}>{label(value)}</span>
}

export function Toast({ toast, onDone }) {
  useEffect(() => {
    if (!toast) return
    const t = setTimeout(onDone, 4200)
    return () => clearTimeout(t)
  }, [toast, onDone])
  if (!toast) return null
  return <div className={`toast ${toast.kind}`} role="status" aria-live="polite">{toast.text}</div>
}

export function Empty({ children }) {
  return <div className="empty">{children}</div>
}

export function Loading() {
  return <div className="skeleton" aria-label="Loading" />
}

// Loads data from the API and gives back [data, error, reload].
export function useApi(loader, deps = []) {
  const [state, setState] = useState({ data: null, error: null })
  const [tick, setTick] = useState(0)
  useEffect(() => {
    let alive = true
    loader().then((data) => alive && setState({ data, error: null }))
      .catch((e) => alive && setState({ data: null, error: e.message }))
    return () => { alive = false }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, tick])
  return [state.data, state.error, () => setTick((n) => n + 1)]
}

// Searchable item picker. Only items on the chosen purchase order are offered.
// Keyboard: ↓/↑ to move, Enter to pick, Esc to close.
export function ItemPicker({ value, onChange, items, id }) {
  const [open, setOpen] = useState(false)
  const [active, setActive] = useState(0)
  const q = (value || '').trim().toLowerCase()
  const matches = (items || []).filter((it) => !q || it.item_code.toLowerCase().includes(q)
    || (it.description || '').toLowerCase().includes(q)).slice(0, 8)
  const pick = (it) => { onChange(it.item_code); setOpen(false) }
  const onKey = (e) => {
    if (!items) return
    if (e.key === 'ArrowDown') { e.preventDefault(); setOpen(true); setActive((a) => Math.min(a + 1, matches.length - 1)) }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)) }
    else if (e.key === 'Enter' && open && matches[active]) { e.preventDefault(); pick(matches[active]) }
    else if (e.key === 'Escape') setOpen(false)
  }
  const listId = `${id}-list`
  return (
    <div className="combo">
      <input id={id} value={value} autoComplete="off" required placeholder={items ? 'Type code or name' : 'Choose a PO first'}
        disabled={!items} role="combobox" aria-expanded={open && matches.length > 0} aria-controls={listId}
        aria-activedescendant={open && matches[active] ? `${listId}-${active}` : undefined}
        onFocus={() => { setOpen(true); setActive(0) }} onBlur={() => setTimeout(() => setOpen(false), 120)}
        onChange={(e) => { onChange(e.target.value.toUpperCase()); setOpen(true); setActive(0) }} onKeyDown={onKey} />
      {open && matches.length > 0 && (
        <ul className="combo-list" role="listbox" id={listId}>
          {matches.map((it, i) => (
            <li key={it.item_code} id={`${listId}-${i}`} role="option" aria-selected={i === active}
              className={i === active ? 'on' : ''} onMouseDown={(e) => { e.preventDefault(); pick(it) }}>
              <span className="mono">{it.item_code}</span> <span className="muted">{it.description}</span>
            </li>))}
        </ul>)}
      {open && items && matches.length === 0 && <div className="combo-list empty-list">No item on this PO matches “{value}”.</div>}
    </div>
  )
}

// Line editor. With `items` (from the PO summary) the item code becomes a searchable picker.
// Quantities are NEVER pre-filled: the user types what arrived / what the bill says.
export function LinesEditor({ lines, setLines, priced = true, items = null, picker = false, idPrefix = 'line' }) {
  const update = (i, key, value) => setLines(lines.map((l, j) => (j === i ? { ...l, [key]: value } : l)))
  return (
    <div className="stack" style={{ gap: 10 }}>
      {lines.map((l, i) => (
        <div className="line-row" key={i} style={priced ? undefined : { gridTemplateColumns: '1.3fr .7fr 40px' }}>
          <label htmlFor={`${idPrefix}-${i}`}>Item code
            {picker
              ? <ItemPicker id={`${idPrefix}-${i}`} value={l.item_code} items={items} onChange={(v) => update(i, 'item_code', v)} />
              : <input id={`${idPrefix}-${i}`} value={l.item_code} onChange={(e) => update(i, 'item_code', e.target.value)} placeholder="BOX-A" required />}
          </label>
          <label>Quantity<input type="number" min="1" step="1" value={l.quantity} onChange={(e) => update(i, 'quantity', e.target.value)} required /></label>
          {priced && <label>Unit price (TL)<input inputMode="decimal" value={l.unit_price} onChange={(e) => update(i, 'unit_price', e.target.value)} placeholder="50.00" required /></label>}
          <button type="button" className="icon-btn" aria-label="Remove line" disabled={lines.length === 1}
            onClick={() => setLines(lines.filter((_, j) => j !== i))}><Icon name="x" size={16} /></button>
        </div>
      ))}
      <div><button type="button" className="btn ghost" onClick={() => setLines([...lines, { item_code: '', quantity: '', unit_price: '' }])}>
        <Icon name="plus" size={16} /> Add line</button></div>
    </div>
  )
}

// Reason box used by every manager action and every financial change.
export function ReasonField({ value, onChange, label: text = 'Reason', placeholder = 'Why? (at least 5 characters, saved in the audit log)' }) {
  return <label>{text}<textarea rows={2} required minLength={5} maxLength={300} value={value} placeholder={placeholder}
    onChange={(e) => onChange(e.target.value)} /></label>
}
