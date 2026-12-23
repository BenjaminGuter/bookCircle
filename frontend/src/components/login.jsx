import { useState } from 'react'
import { login, register } from '../api/auth'

export default function Login({ onLogin }) {
  const [registering, setRegistering] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const credentials = { email: form.get('email'), password: form.get('password') }
    setError('')
    setBusy(true)
    try {
      if (registering) {
        await register({ ...credentials, display_name: form.get('display_name') })
      }
      onLogin(await login(credentials))
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="login-form">
      <h2>{registering ? 'Registrieren' : 'Login'}</h2>
      <form className="login-form-fields" onSubmit={submit}>
        {registering && (
          <label className="login-label">
            Anzeigename
            <input name="display_name" autoComplete="nickname" maxLength={100} required />
          </label>
        )}
        <label className="login-label">
          E-Mail-Adresse
          <input name="email" type="email" autoComplete="username" maxLength={254} required />
        </label>
        <label className="login-label">
          Passwort
          <input name="password" type="password" maxLength={128} minLength={registering ? 12 : 1}
            autoComplete={registering ? 'new-password' : 'current-password'} required />
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button className="login-submit" type="submit" disabled={busy}>
          {busy ? 'Bitte warten …' : registering ? 'Registrieren' : 'Einloggen'}
        </button>
      </form>
      <div className="login-mode">
        <button type="button" disabled={busy} onClick={() => { setRegistering(!registering); setError('') }}>
          {registering ? 'Zum Login' : 'Konto erstellen'}
        </button>
      </div>
    </section>
  )
}
