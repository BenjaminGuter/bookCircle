import { useState } from 'react'
import { createBook, createEdition, updateBook, updateEdition } from '../api/books'
import ActionForm from './ActionForm'
import EditionOptions, { FormatOptions } from './EditionOptions'

function BookFields({ book }) {
  return (
    <>
      <label>Titel <input name="title" defaultValue={book?.title} maxLength={200} required /></label>
      <label>Autoren (mit Komma trennen)
        <input name="authors" defaultValue={book?.authors.join(', ')} required />
      </label>
    </>
  )
}

function EditionFields({ edition }) {
  return (
    <>
      <label>Format
        <select name="format" defaultValue={edition?.format ?? 'paperback'}><FormatOptions /></select>
      </label>
      <label>Seitenzahl
        <input name="page_count" type="number" min="1" defaultValue={edition?.page_count} required />
      </label>
      <label>ISBN <input name="isbn" defaultValue={edition?.isbn ?? ''} pattern="[0-9]{10}([0-9]{3})?" /></label>
      <label>Verlag <input name="publisher" defaultValue={edition?.publisher ?? ''} /></label>
      <label>Erscheinungsjahr
        <input name="published_year" type="number" min="1000" max="2100" defaultValue={edition?.published_year} />
      </label>
    </>
  )
}

function bookData(data) {
  return { title: data.title, authors: data.authors.split(',').map((name) => name.trim()) }
}

function editionData(data) {
  return {
    format: data.format,
    page_count: Number(data.page_count),
    isbn: data.isbn || null,
    publisher: data.publisher || null,
    published_year: data.published_year ? Number(data.published_year) : null,
  }
}

export default function CatalogEditor({ books, onChanged }) {
  const [bookId, setBookId] = useState('')
  const [editionId, setEditionId] = useState('')
  const [message, setMessage] = useState('')
  const book = books.find((item) => item.id === bookId)
  const edition = book?.editions.find((item) => item.id === editionId)

  async function save(operation) {
    setMessage('')
    await operation()
    setMessage('Katalog gespeichert.')
    await onChanged()
  }

  return (
    <details className="prototype-panel">
      <summary>Katalog bearbeiten</summary>
      <h3>Buch anlegen</h3>
      <ActionForm label="Buch anlegen" submitLabel="Buch anlegen" onSubmit={(data) =>
        save(() => createBook({ ...bookData(data), edition: editionData(data) }))}>
        <BookFields />
        <EditionFields />
      </ActionForm>
      <h3>Vorhandenes Buch bearbeiten</h3>
      <label>Buch zur Bearbeitung
        <select value={bookId} onChange={(event) => {
          setBookId(event.target.value)
          setEditionId('')
        }}>
          <option value="">Buch auswählen</option>
          {books.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
        </select>
      </label>
      {book && (
        <>
          <ActionForm key={`${book.id}:${book.title}:${book.authors.join(',')}`} label="Buch bearbeiten"
            submitLabel="Buchdaten speichern" onSubmit={(data) => save(() => updateBook(book.id, bookData(data)))}>
            <BookFields book={book} />
          </ActionForm>
          <label>Ausgabe zur Bearbeitung
            <select value={editionId} onChange={(event) => setEditionId(event.target.value)}>
              <option value="">Neue Ausgabe</option>
              <EditionOptions editions={book.editions} />
            </select>
          </label>
          <ActionForm key={JSON.stringify([book.id, edition])} label="Ausgabe bearbeiten"
            submitLabel={edition ? 'Ausgabe speichern' : 'Ausgabe hinzufügen'}
            onSubmit={(data) => save(() => edition
              ? updateEdition(book.id, edition.id, editionData(data))
              : createEdition(book.id, editionData(data)))}>
            <EditionFields edition={edition} />
          </ActionForm>
        </>
      )}
      {message && <p role="status">{message}</p>}
    </details>
  )
}
