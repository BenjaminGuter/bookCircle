import { useEffect, useState } from 'react'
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
      ? <p className="error" role="alert">{error}</p>
      : <p className="meta" role="status">Lesefortschritt wird geladen …</p>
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
      <progress aria-label="Gespeicherter Lesefortschritt" value={progress.page} max={progress.total_pages} />
      <label>
        <input
          type="checkbox" checked={correction} disabled={busy}
          onChange={(event) => setCorrection(event.target.checked)}
        />
        Fortschritt korrigieren
      </label>
      <button type="submit" disabled={busy}>{busy ? 'Speichert …' : 'Speichern'}</button>
      {error && <p className="error" role="alert">{error}</p>}
      {message && <p className="reading-feedback" role="status">{message}</p>}
    </form>
  )
}
