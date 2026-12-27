import { useState } from 'react'
import { Alert, Button, DialogContent, DialogTitle, Stack, TextField } from '@mui/material'
import { login, register } from '../api/auth'

export default function Login({ onLogin, onClose }) {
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
    <>
      <DialogTitle id="account-dialog-title">{registering ? 'Konto erstellen' : 'Bei BookCircle anmelden'}</DialogTitle>
      <DialogContent>
        <Stack component="form" method="post" spacing={2} onSubmit={submit} sx={{ pt: 1 }}>
          {registering && (
            <TextField name="display_name" label="Anzeigename" autoComplete="nickname"
              slotProps={{ htmlInput: { maxLength: 100 } }} required />
          )}
          <TextField name="email" label="E-Mail-Adresse" type="email" autoComplete="username"
            autoFocus slotProps={{ htmlInput: { maxLength: 254 } }} required />
          <TextField name="password" label="Passwort" type="password"
            autoComplete={registering ? 'new-password' : 'current-password'}
            slotProps={{ htmlInput: { maxLength: 128, minLength: registering ? 12 : 1 } }} required />
          {error && <Alert severity="error">{error}</Alert>}
          <Button variant="contained" type="submit" disabled={busy}>
            {busy ? 'Bitte warten …' : registering ? 'Registrieren' : 'Einloggen'}
          </Button>
          <Stack direction="row" justifyContent="space-between">
            <Button disabled={busy} onClick={() => { setRegistering(!registering); setError('') }}>
              {registering ? 'Zum Login' : 'Konto erstellen'}
            </Button>
            <Button onClick={onClose}>Schließen</Button>
          </Stack>
        </Stack>
      </DialogContent>
    </>
  )
}
