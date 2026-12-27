import { useState } from 'react'
import { List, ListItemButton, ListItemText, Paper } from '@mui/material'
import { createShelf, listShelves } from '../api/library'
import useResource from '../hooks/useResource'
import ActionForm from '../components/ActionForm'
import ResourceStatus from '../components/ResourceStatus'
import ShelfDetails from '../components/ShelfDetails'

export default function LibraryPage({ books }) {
  const shelves = useResource(listShelves)
  const [selected, setSelected] = useState('')
  const activeShelf = selected || shelves.data?.[0]?.id

  async function addShelf({ name }) {
    const shelf = await createShelf(name)
    setSelected(shelf.id)
    shelves.reload()
  }

  return (
    <section className="content-page">
      <header className="page-heading section-intro">
        <h1>Meine Regale</h1>
        <p>Organisiere deine Bücher und halte deinen Lesestatus fest.</p>
      </header>
      <div className="workspace-layout">
        <Paper component="aside" className="surface" variant="outlined">
          <h2>Regale</h2>
          <ResourceStatus resource={shelves} />
          {shelves.data?.length === 0 && <p>Du hast noch keine Regale.</p>}
          <List disablePadding>
            {shelves.data?.map((shelf) => (
              <ListItemButton key={shelf.id} selected={activeShelf === shelf.id}
                onClick={() => setSelected(shelf.id)} aria-current={activeShelf === shelf.id ? 'true' : undefined}>
                <ListItemText primary={shelf.name} />
              </ListItemButton>
            ))}
          </List>
          <details className="inline-disclosure">
            <summary>Neues Regal</summary>
            <ActionForm label="Regal anlegen" submitLabel="Regal anlegen" onSubmit={addShelf}>
              <label>Regalname <input name="name" maxLength={100} required /></label>
            </ActionForm>
          </details>
        </Paper>
        {activeShelf && <ShelfDetails key={activeShelf} id={activeShelf} books={books} />}
      </div>
    </section>
  )
}
