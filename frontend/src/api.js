// Small wrapper around fetch(). Every POST sends the CSRF token the server gave us.
// If the server says 401 (not logged in), the app shows the login page.
let csrfToken = null
let onLoggedOut = () => {}

export function setCsrf(token) { csrfToken = token }
export function onUnauthorized(fn) { onLoggedOut = fn }

async function getToken() {
  if (!csrfToken) {
    const res = await fetch('/api/csrf', { credentials: 'same-origin' })
    csrfToken = (await res.json()).token
  }
  return csrfToken
}

async function request(method, path, body) {
  const headers = { Accept: 'application/json' }
  if (method !== 'GET') {
    headers['Content-Type'] = 'application/json'
    headers['X-CSRF-Token'] = await getToken()
  }
  const res = await fetch(`/api${path}`, {
    method, headers, credentials: 'same-origin', body: body ? JSON.stringify(body) : undefined,
  })
  let data = null
  try { data = await res.json() } catch { /* empty body */ }
  if (res.status === 401 && path !== '/login') onLoggedOut()
  if (!res.ok) {
    const err = new Error(data?.error || `Request failed (${res.status})`)
    err.status = res.status
    throw err
  }
  return data
}

export const api = {
  get: (path) => request('GET', path),
  post: (path, body) => request('POST', path, body || {}),
}
