import { Avatar, Button } from '@mui/material'

const pages = { '/buecher': 'Bücher', '/regale': 'Meine Regale', '/lesekreise': 'Lesekreise' }

export default function AppHeader({ page, account, onLogin, onLogout, onNavigate }) {
  function navigate(event) {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || event.button !== 0) return
    event.preventDefault()
    onNavigate(event.currentTarget.pathname)
  }

  return (
    <header className="app-header">
      <div className="app-header-inner">
        <a className="brand" href="/buecher" onClick={navigate}>
          <span className="brand-mark" aria-hidden="true">B</span>
          BookCircle
        </a>
        <nav className="app-nav" aria-label="Hauptnavigation">
          {Object.entries(pages).map(([url, name]) => (
            <a key={url} href={url} onClick={navigate} aria-current={page === url ? 'page' : undefined}>{name}</a>
          ))}
        </nav>
        <div className="account-actions">
          {account ? (
            <>
              <Avatar aria-hidden="true" sx={{ width: 30, height: 30, bgcolor: 'primary.main', fontSize: 14 }}>
                {account.display_name.trim().charAt(0).toUpperCase()}
              </Avatar>
              <Button onClick={onLogout} aria-label={`Abmelden (${account.display_name})`}>Abmelden</Button>
            </>
          ) : <Button variant="contained" onClick={onLogin}>Login</Button>}
        </div>
      </div>
    </header>
  )
}
