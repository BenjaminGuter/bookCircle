import { useCallback, useState } from 'react'
import { Alert, Button, Dialog, DialogContent, DialogTitle, List, ListItemButton, ListItemText, TextField } from '@mui/material'
import { discoverCircles, getJoinOptions, joinCircle } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import EditionOptions from './EditionOptions'
import ResourceStatus from './ResourceStatus'

export default function CircleJoin({ onJoined }) {
  const [query, setQuery] = useState('')
  const [candidate, setCandidate] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const load = useCallback(() => discoverCircles(query), [query])
  const circles = useResource(load)

  async function chooseCircle(id) {
    setError('')
    setBusy(true)
    try {
      const options = await getJoinOptions(id)
      if (options.already_member) {
        onJoined(options.id)
        return
      }
      setCandidate(options)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <details className="inline-disclosure">
        <summary>Per Kreis-ID beitreten</summary>
        <ActionForm label="Lesekreis per ID finden" submitLabel="Weiter"
          onSubmit={async ({ circle_id }) => {
            try {
              await chooseCircle(circle_id.trim())
            } catch (problem) {
              if (problem.status === 422) throw new Error('Diese Kreis-ID ist ungültig.')
              throw problem
            }
          }}>
          <label>Kreis-ID <input name="circle_id" required /></label>
        </ActionForm>
      </details>
      <details className="inline-disclosure">
        <summary>Offene Lesekreise finden</summary>
        <form className="circle-search" onSubmit={(event) => {
          event.preventDefault()
          const value = new FormData(event.currentTarget).get('query').trim()
          if (value === query) circles.reload()
          else setQuery(value)
        }}>
          <TextField name="query" label="Buchtitel oder Kreisname" slotProps={{ htmlInput: { maxLength: 200 } }} />
          <Button type="submit" variant="outlined">Suchen</Button>
        </form>
        <ResourceStatus resource={circles} />
        {circles.data?.length === 0 && <p>Keine offenen Lesekreise gefunden.</p>}
        <List disablePadding>
          {circles.data?.map((circle) => (
            <ListItemButton key={circle.id} disabled={busy}
              onClick={() => chooseCircle(circle.id).catch((problem) => setError(problem.message))}>
              <ListItemText primary={circle.name} secondary={circle.book_title} />
            </ListItemButton>
          ))}
        </List>
      </details>
      {error && <Alert severity="error">{error}</Alert>}
      <Dialog open={candidate !== null} onClose={() => setCandidate(null)}
        aria-labelledby="join-edition-title" fullWidth maxWidth="xs">
        {candidate && <>
          <DialogTitle id="join-edition-title">Ausgabe auswählen</DialogTitle>
          <DialogContent>
            <p>{candidate.name} · {candidate.book_title}</p>
            <ActionForm label="Buchausgabe für den Beitritt wählen" submitLabel="Lesekreis beitreten"
              onSubmit={async ({ edition_id }) => {
                await joinCircle(candidate.id, edition_id)
                setCandidate(null)
                onJoined(candidate.id)
              }}>
              <label>Eigene Ausgabe <select name="edition_id" required defaultValue="">
                <option value="" disabled>Ausgabe auswählen</option>
                <EditionOptions editions={candidate.editions} />
              </select></label>
            </ActionForm>
            <Button onClick={() => setCandidate(null)}>Zurück</Button>
          </DialogContent>
        </>}
      </Dialog>
    </>
  )
}
