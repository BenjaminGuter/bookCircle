import { useState } from 'react'
import { Alert, Button, Dialog, DialogActions, DialogContent, DialogTitle } from '@mui/material'

export default function ConfirmAction({ label, description, onConfirm }) {
  const [open, setOpen] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function confirm() {
    setError('')
    setBusy(true)
    try {
      await onConfirm()
      setOpen(false)
    } catch (problem) {
      setError(problem.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <Button color="error" size="small" onClick={() => { setError(''); setOpen(true) }}>{label}</Button>
      <Dialog open={open} onClose={() => { if (!busy) setOpen(false) }} aria-label={label}>
        <DialogTitle>{label}</DialogTitle>
        <DialogContent>
          <p>{description}</p>
          {error && <Alert severity="error">{error}</Alert>}
        </DialogContent>
        <DialogActions>
          <Button autoFocus disabled={busy} onClick={() => setOpen(false)}>Abbrechen</Button>
          <Button variant="contained" color="error" disabled={busy} onClick={confirm}>{label}</Button>
        </DialogActions>
      </Dialog>
    </>
  )
}
