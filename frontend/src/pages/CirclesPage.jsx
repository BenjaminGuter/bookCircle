import { useState } from 'react'
import { List, ListItemButton, ListItemText } from '@mui/material'
import { createCircle, listCircles } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from '../components/ActionForm'
import BookOptions from '../components/BookOptions'
import CircleDetails from '../components/CircleDetails'
import CircleJoin from '../components/CircleJoin'
import ResourceStatus from '../components/ResourceStatus'

export default function CirclesPage({ books, userId }) {
  const circles = useResource(listCircles)
  const [selected, setSelected] = useState('')
  const activeCircle = selected || circles.data?.[0]?.id

  function showCircle(id) {
    setSelected(id)
    circles.reload()
  }

  return (
    <section className="content-page">
      <header className="page-heading section-intro">
        <h1>Lesekreise</h1>
        <p>Lest gemeinsam, verfolgt euren Leseplan und diskutiert bis zu eurem Lesestand.</p>
      </header>
      <div className="workspace-layout">
       <aside className="surface">
        <h2>Meine Lesekreise</h2>
        <ResourceStatus resource={circles} />
        {circles.data?.length === 0 && <p>Du bist noch in keinem Lesekreis.</p>}
        <List disablePadding>
          {circles.data?.map((circle) => (
            <ListItemButton key={circle.id} selected={activeCircle === circle.id}
              onClick={() => setSelected(circle.id)} aria-current={activeCircle === circle.id ? 'true' : undefined}>
              <ListItemText primary={circle.name} />
            </ListItemButton>
          ))}
        </List>
        <details className="inline-disclosure">
          <summary>Lesekreis gründen</summary>
          <ActionForm label="Lesekreis gründen" submitLabel="Lesekreis gründen"
            onSubmit={async (data) => showCircle((await createCircle({ ...data, is_open: data.is_open === 'true' })).id)}>
            <label>Name <input name="name" required /></label>
            <label>Buch <select name="book_id" defaultValue="" required>
              <option value="" disabled>Buch auswählen</option>
              <BookOptions books={books} />
            </select></label>
            <label>Sichtbarkeit <select name="is_open">
              <option value="true">Offen · in der Suche sichtbar</option>
              <option value="false">Geschlossen · nur per Kreis-ID</option>
            </select></label>
          </ActionForm>
        </details>
        <CircleJoin onJoined={showCircle} />
       </aside>
       {activeCircle && (
         <CircleDetails key={activeCircle} id={activeCircle} books={books} userId={userId} onLeave={() => showCircle('')} />
       )}
      </div>
    </section>
  )
}
