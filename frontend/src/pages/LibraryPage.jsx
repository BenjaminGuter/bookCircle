import { useState } from 'react'
import { createShelf, listShelves } from '../api/library'
import useResource from '../hooks/useResource'
import ActionForm from '../components/ActionForm'
import ResourceStatus from '../components/ResourceStatus'
import ShelfDetails from '../components/ShelfDetails'

export default function LibraryPage({ books }) {
  const shelves = useResource(listShelves)
  const [selected, setSelected] = useState('')

  async function addShelf({ name }) {
    const shelf = await createShelf(name)
    setSelected(shelf.id)
    shelves.reload()
  }

  return (
    <section className="prototype-page">
      <h2>Meine Regale</h2>
      <ActionForm label="Regal anlegen" submitLabel="Regal anlegen" onSubmit={addShelf}>
        <label>Regalname <input name="name" maxLength={100} required /></label>
      </ActionForm>
      <ResourceStatus resource={shelves} />
      {shelves.data?.length === 0 && <p>Du hast noch keine Regale.</p>}
      {!!shelves.data?.length && (
        <label>Regal auswählen <select value={selected} onChange={(event) => setSelected(event.target.value)}>
          <option value="">Regal auswählen</option>
          {shelves.data.map((shelf) => <option key={shelf.id} value={shelf.id}>{shelf.name}</option>)}
        </select></label>
      )}
      {selected && <ShelfDetails key={selected} id={selected} books={books} />}
    </section>
  )
}
