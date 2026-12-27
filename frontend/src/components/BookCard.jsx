import { useRef, useState } from 'react'
import { Alert, Button, Card, CardContent, Stack } from '@mui/material'
import { coverSrc, deleteCover, uploadCover } from '../api/books'
import ReadingProgress from './ReadingProgress'

const FORMAT_LABELS = { paperback: 'Taschenbuch', hardcover: 'Hardcover', ebook: 'E-Book' }

export default function BookCard({ book, userId, isAdmin, onChanged }) {
  const fileInput = useRef(null)
  const [error, setError] = useState(null)
  const [busy, setBusy] = useState(false)
  const [version, setVersion] = useState(0)
  const [editionId, setEditionId] = useState(book.editions[0].id)
  const [showProgress, setShowProgress] = useState(false)

  // Die gewählte Ausgabe bestimmt Cover und Seitenzahl
  const edition = book.editions.find((e) => e.id === editionId) ?? book.editions[0]

  async function run(action) {
    setBusy(true)
    setError(null)
    try {
      await action()
      setVersion((v) => v + 1)
      await onChanged()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  function handleFile(event) {
    const file = event.target.files[0]
    event.target.value = '' // gleiche Datei erneut wählbar
    if (file) run(() => uploadCover(edition.id, file))
  }

  return (
    <Card component="article" className="book-card" variant="outlined">
      <div className="book-art">
        {edition.cover_url ? (
          <img className="cover" src={coverSrc(edition.id, version)} alt={`Cover von ${book.title}`} loading="lazy" />
        ) : (
          <div className="book-placeholder" aria-hidden="true">
            <span>{book.title}</span>
          </div>
        )}
      </div>
      <CardContent className="book-content">
      <h3>{book.title}</h3>
      <p className="meta">{book.authors.join(', ') || 'Unbekannter Autor'}</p>

      <select
        className="edition"
        aria-label="Ausgabe"
        value={edition.id}
        onChange={(e) => setEditionId(e.target.value)}
      >
        {book.editions.map((e) => (
          <option key={e.id} value={e.id}>
            {FORMAT_LABELS[e.format] ?? e.format} · {e.page_count} Seiten
          </option>
        ))}
      </select>
      {(edition.publisher || edition.published_year) && (
        <p className="meta">{[edition.publisher, edition.published_year].filter(Boolean).join(', ')}</p>
      )}
      {userId && (
        <div className="reading-panel">
          <Button variant="outlined" fullWidth aria-expanded={showProgress} onClick={() => setShowProgress(!showProgress)}>
            Lesefortschritt
          </Button>
          {showProgress && <ReadingProgress key={`${userId}:${edition.id}`} editionId={edition.id} />}
        </div>
      )}

      {isAdmin && (
        <Stack direction="row" spacing={1} className="book-admin">
          <input ref={fileInput} type="file" accept="image/jpeg,image/png,image/webp" hidden onChange={handleFile} />
          <Button size="small" disabled={busy} onClick={() => fileInput.current.click()}>
            {edition.cover_url ? 'Cover ändern' : 'Cover hinzufügen'}
          </Button>
          {edition.cover_url && (
            <Button size="small" color="error" disabled={busy} onClick={() => run(() => deleteCover(edition.id))}>
              Cover entfernen
            </Button>
          )}
        </Stack>
      )}
      {error && <Alert severity="error">{error}</Alert>}
      </CardContent>
    </Card>
  )
}
