import { useCallback, useEffect, useState } from 'react'
import { Alert, Button, Dialog, Paper } from '@mui/material'
import { getHealth, listBooks } from './api/books'
import { setDevUser } from './api/client'
import { getSession, logout } from './api/auth'
import version from '../package.json'
import Login from './components/login.jsx'
import AppHeader from './components/AppHeader'
import CatalogPage from './pages/CatalogPage'
import LibraryPage from './pages/LibraryPage'
import CirclesPage from './pages/CirclesPage'

// Seed-Konten für den optionalen Dev-Modus.
const DEV_USERS = [
  { id: '', label: 'Nicht angemeldet', admin: false },
  { id: '11111111-1111-1111-1111-111111111111', label: 'Jana (Admin)', admin: true },
  { id: '22222222-2222-2222-2222-222222222222', label: 'Ben (Admin)', admin: true },
  { id: '33333333-3333-3333-3333-333333333333', label: 'Maxi (Admin)', admin: true },
]

function currentPage() {
  const { pathname, hash } = window.location
  const path = pathname === '/' && /^#(buecher|regale|lesekreise)$/.test(hash)
    ? `/${hash.slice(1)}`
    : pathname.replace(/\/$/, '')
  return ['/regale', '/lesekreise'].includes(path) ? path : '/buecher'
}

export default function App() {
  const [books, setBooks] = useState([])
  const [loadError, setLoadError] = useState(null)
  const [dbOk, setDbOk] = useState(null)
  const [userId, setUserId] = useState('')
  const [account, setAccount] = useState(null)
  const [devAuth, setDevAuth] = useState(false)
  const [authError, setAuthError] = useState('')
  const [isLoginOpen, setIsLoginOpen] = useState(false)
  const [page, setPage] = useState(currentPage)

  const user = account
    ? { id: account.id, admin: account.role === 'admin' }
    : DEV_USERS.find((u) => u.id === userId) ?? DEV_USERS[0]

  const loadBooks = useCallback(async () => {
    try {
      setBooks(await listBooks())
      setLoadError(null)
    } catch (e) {
      setLoadError(e.message)
    }
  }, [])

  useEffect(() => {
    if (window.location.pathname === '/' && /^#(buecher|regale|lesekreise)$/.test(window.location.hash)) {
      window.history.replaceState(null, '', currentPage())
    }
    const onHistory = () => setPage(currentPage())
    window.addEventListener('popstate', onHistory)
    return () => window.removeEventListener('popstate', onHistory)
  }, [])

  useEffect(() => {
    let active = true
    getSession().then(({ user, dev_auth }) => {
      if (!active) return
      setAccount(user)
      setDevAuth(dev_auth)
    }).catch((e) => { if (active) setAuthError(e.message) })
    getHealth()
      .then(() => { if (active) setDbOk(true) })
      .catch(() => { if (active) setDbOk(false) })
    listBooks()
      .then((data) => { if (active) setBooks(data) })
      .catch((e) => { if (active) setLoadError(e.message) })
    return () => { active = false }
  }, [])

  function changeUser(event) {
    setUserId(event.target.value)
    setDevUser(event.target.value || null)
  }

  function signedIn(user) {
    setUserId('')
    setDevUser(null)
    setAccount(user)
    setAuthError('')
    setIsLoginOpen(false)
  }

  async function signOut() {
    setAuthError('')
    try {
      await logout()
      setAccount(null)
    } catch (e) {
      setAuthError(e.message)
    }
  }

  function navigate(url) {
    if (window.location.pathname !== url) window.history.pushState(null, '', url)
    setPage(url)
    window.scrollTo(0, 0)
  }

  return (
    <>
      <AppHeader page={page} account={account} onLogin={() => setIsLoginOpen(true)} onLogout={signOut} onNavigate={navigate} />
      <Dialog open={isLoginOpen} onClose={() => setIsLoginOpen(false)} aria-labelledby="account-dialog-title" fullWidth maxWidth="xs">
        <Login onLogin={signedIn} onClose={() => setIsLoginOpen(false)} />
      </Dialog>
      <main>
        {authError && <Alert severity="error" className="app-alert">{authError}</Alert>}
        {page === '/regale' || page === '/lesekreise' ? (
          user.id ? (
            page === '/regale'
              ? <LibraryPage key={user.id} books={books} />
              : <CirclesPage key={user.id} books={books} userId={user.id} />
          ) : (
            <section className="content-page">
              <Paper className="empty-panel" variant="outlined">
                <h1>{page === '/regale' ? 'Meine Regale' : 'Lesekreise'}</h1>
                <p>Melde dich an, um diesen Bereich zu öffnen.</p>
                <Button variant="contained" onClick={() => setIsLoginOpen(true)}>Jetzt anmelden</Button>
              </Paper>
            </section>
          )
        ) : <CatalogPage key={user.id} books={books} user={user} onChanged={loadBooks} loadError={loadError} />}
      </main>
      <footer className="app-footer">
        <span>BookCircle · {version.version}</span>
        {dbOk === false && <span role="status">Backend nicht erreichbar</span>}
        {devAuth && !account && (
          <label>
            Dev-Nutzer
            <select value={userId} onChange={changeUser}>
              {DEV_USERS.map((u) => <option key={u.id} value={u.id}>{u.label}</option>)}
            </select>
          </label>
        )}
      </footer>
    </>
  )
}
