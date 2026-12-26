import { useCallback } from 'react'
import { getShelf, putShelfBook, removeShelfBook } from '../api/library'
import useResource from '../hooks/useResource'
import ActionForm from './ActionForm'
import BookOptions from './BookOptions'
import ResourceStatus from './ResourceStatus'

const STATUSES = {
  want_to_read: 'Möchte ich lesen',
  reading: 'Lese ich',
  read: 'Gelesen',
}

function StatusOptions() {
  return Object.entries(STATUSES).map(([value, name]) =>
    <option key={value} value={value}>{name}</option>,
  )
}

export default function ShelfDetails({ id, books }) {
  const load = useCallback(() => getShelf(id), [id])
  const shelf = useResource(load)

  async function saveBook(bookId, status) {
    await putShelfBook(id, bookId, status)
    shelf.reload()
  }

  return (
    <section className="prototype-panel">
      <ResourceStatus resource={shelf} />
      {shelf.data && <>
        <h3>{shelf.data.name}</h3>
        <ActionForm label="Buch ins Regal legen" submitLabel="Ins Regal legen"
          onSubmit={(data) => saveBook(data.book_id, data.status)}>
          <label>Buch <select name="book_id" required defaultValue="">
            <option value="" disabled>Buch auswählen</option>
            <BookOptions books={books.filter((book) =>
              !shelf.data.entries.some((entry) => entry.book_id === book.id))} />
          </select></label>
          <label>Lesestatus <select name="status"><StatusOptions /></select></label>
        </ActionForm>
        {shelf.data.entries.length === 0 && <p>Dieses Regal ist leer.</p>}
        <ul className="prototype-list">
          {shelf.data.entries.map((entry) => {
            const title = books.find((book) => book.id === entry.book_id)?.title ?? entry.book_id
            return (
              <li key={entry.book_id} className="prototype-panel">
                <h4>{title}</h4>
                <ActionForm label={`Lesestatus für ${title}`} submitLabel="Status speichern"
                  onSubmit={(data) => saveBook(entry.book_id, data.status)}>
                  <label>Lesestatus
                    <select name="status" defaultValue={entry.status}><StatusOptions /></select>
                  </label>
                </ActionForm>
                <ActionForm label={`${title} entfernen`} submitLabel="Aus dem Regal entfernen"
                  onSubmit={async () => { await removeShelfBook(id, entry.book_id); shelf.reload() }} />
              </li>
            )
          })}
        </ul>
      </>}
    </section>
  )
}
