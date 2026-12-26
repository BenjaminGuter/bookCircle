import { useCallback, useEffect, useState } from 'react'
import { getHealth, listBooks } from './api/books'
import { setDevUser } from './api/client'
import { getSession, logout } from './api/auth'
import version from '../package.json'
import Login from './components/login.jsx'
import CatalogPage from './pages/CatalogPage'
import LibraryPage from './pages/LibraryPage'
import CirclesPage from './pages/CirclesPage'

const PAGES = { '#buecher': 'Bücher', '#regale': 'Meine Regale', '#lesekreise': 'Lesekreise' }

// NUR FÜR DIE ENTWICKLUNG: Test-Nutzer aus db/init/02_seed.sql, bis es ein echtes Login gibt.
const DEV_USERS = [
  { id: '', label: 'Nicht angemeldet', admin: false },
  { id: '11111111-1111-1111-1111-111111111111', label: 'Jana (Admin)', admin: true },
  { id: '22222222-2222-2222-2222-222222222222', label: 'Ben (Admin)', admin: true },
  { id: '33333333-3333-3333-3333-333333333333', label: 'Maxi (Admin)', admin: true },
]

export default function App() {
  const [books, setBooks] = useState([])
  const [loadError, setLoadError] = useState(null)
  const [dbOk, setDbOk] = useState(null)
  const [userId, setUserId] = useState('')
  const [account, setAccount] = useState(null)
  const [devAuth, setDevAuth] = useState(false)
  const [authError, setAuthError] = useState('')
  const [isLoginOpen, setIsLoginOpen] = useState(false)
  const [page, setPage] = useState(() => window.location.hash || '#buecher')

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
    const onHashChange = () => setPage(window.location.hash || '#buecher')
    window.addEventListener('hashchange', onHashChange)
    return () => window.removeEventListener('hashchange', onHashChange)
  }, [])

  useEffect(() => {
    getSession().then(({ user, dev_auth }) => {
      setAccount(user)
      setDevAuth(dev_auth)
    }).catch((e) => setAuthError(e.message))
    getHealth()
      .then(() => setDbOk(true))
      .catch(() => setDbOk(false))
    listBooks()
      .then(setBooks)
      .catch((e) => setLoadError(e.message))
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

  return (
    <main>
      <header id="global-header" >
        <section className="navigation-elements">
          <h1>BookCircle</h1>
          <nav aria-label="Hauptnavigation">
            {Object.entries(PAGES).map(([url, name]) =>
              <a key={url} href={url} aria-current={page === url ? 'page' : undefined}>{name}</a>,
            )}
          </nav>
          {account ? (
            <button type="button" onClick={signOut}>Abmelden ({account.display_name})</button>
          ) : (
            <button type="button" onClick={() => setIsLoginOpen(true)}>Login</button>
          )}
        </section>
        </header>
      {/* Login-Modal muss noch bereinigt werden. Ersteinmal rudimentäre Implementation */}
      {isLoginOpen && (
        <div
          role="presentation"
          onClick={(event) => {
            if (event.target === event.currentTarget) setIsLoginOpen(false)
          }}
          style={{
            position: 'fixed',
            inset: 0,
            zIndex: 1000,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            backgroundColor: 'rgba(0, 0, 0, 0.5)',
          }}
        >
          <div role="dialog" aria-modal="true" aria-label="Login" style={{ position: 'relative', backgroundColor: '#fff', padding: '2rem', borderRadius: '8px' }}>
            <button
              type="button"
              aria-label="Login schließen"
              onClick={() => setIsLoginOpen(false)}
              style={{ position: 'absolute', top: '0.5rem', right: '0.5rem' }}
            >
              X
            </button>
            <Login onLogin={signedIn} />
          </div>
        </div>
      )}

      {authError && <p className="error" role="alert">{authError}</p>}
      {page === '#regale' || page === '#lesekreise' ? (
        user.id ? (
          page === '#regale'
            ? <LibraryPage key={user.id} books={books} />
            : <CirclesPage key={user.id} books={books} userId={user.id} />
        ) : <section className="prototype-page"><p>Bitte zuerst anmelden.</p></section>
      ) : <CatalogPage key={user.id} books={books} user={user} onChanged={loadBooks} loadError={loadError} />}
      <section className="devTools">
        <strong>Dev-Tools</strong>
        <span className="version">Version: {version.version}
        </span>
        <span className={`status ${dbOk === null ? '' : dbOk ? 'ok' : 'bad'}`}>
          {dbOk === null ? 'Backend prüfen …' : dbOk ? 'Backend verbunden' : 'Backend nicht erreichbar'}
        </span>
        {devAuth && !account && <label className="user">
          Dev-Nutzer:
          <select value={userId} onChange={changeUser}>
            {DEV_USERS.map((u) => (
              <option key={u.id} value={u.id}>{u.label}</option>
            ))}
          </select>
        </label>}
      </section>
    </main>
  )
}
