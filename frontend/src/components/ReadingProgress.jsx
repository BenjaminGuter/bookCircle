import { useEffect, useState } from 'react'
import { Alert, Button, LinearProgress } from '@mui/material'
import { getProgress, updateProgress } from '../api/reading'

export default function ReadingProgress({ editionId }) {
  const [progress, setProgress] = useState(null)
  const [page, setPage] = useState('')
  const [correction, setCorrection] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  useEffect(() => {
    const controller = new AbortController()
    getProgress(editionId, controller.signal)
      .then((result) => {
        setProgress(result)
        setPage(String(result.page))
      })
      .catch((err) => {
        if (!controller.signal.aborted) setError(err.message)
      })
    return () => controller.abort()
  }, [editionId])

  async function save(event) {
    event.preventDefault()
    const nextPage = Number(page)
    setMessage('')
    if (!correction && nextPage < progress.page) {
      setError('Aktiviere die Korrektur, um eine frühere Seite zu speichern.')
      return
    }

    setBusy(true)
    setError('')
    try {
      const result = await updateProgress(editionId, nextPage, correction)
      setProgress(result)
      setPage(String(result.page))
      setCorrection(false)
      setMessage(result.just_finished ? 'Buch abgeschlossen!' : 'Lesefortschritt gespeichert.')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (!progress) {
    return error
      ? <Alert severity="error">{error}</Alert>
      : <LinearProgress aria-label="Lesefortschritt wird geladen" />
  }

  return (
    <form className="reading-progress" onSubmit={save}>
      <label className="reading-page">
        Zuletzt gelesene Seite
        <input
          type="number" min="0" max={progress.total_pages} step="1" required
          value={page} disabled={busy} onChange={(event) => setPage(event.target.value)}
        />
      </label>
      <p className="meta">Seite {progress.page} von {progress.total_pages} · {progress.percentage} %</p>
      <LinearProgress aria-label="Gespeicherter Lesefortschritt" variant="determinate" value={progress.percentage} />
      <label>
        <input
          type="checkbox" checked={correction} disabled={busy}
          onChange={(event) => setCorrection(event.target.checked)}
        />
        Fortschritt korrigieren
      </label>
      <Button type="submit" variant="contained" disabled={busy}>{busy ? 'Speichert …' : 'Speichern'}</Button>
      {error && <Alert severity="error">{error}</Alert>}
      {message && <Alert severity="success" role="status">{message}</Alert>}
    </form>
  )
}
