import { useState } from 'react'
import { createCircle, joinCircle, listCircles } from '../api/circles'
import useResource from '../hooks/useResource'
import ActionForm from '../components/ActionForm'
import BookOptions from '../components/BookOptions'
import CircleDetails from '../components/CircleDetails'
import EditionOptions from '../components/EditionOptions'
import ResourceStatus from '../components/ResourceStatus'

export default function CirclesPage({ books, userId }) {
  const circles = useResource(listCircles)
  const [selected, setSelected] = useState('')
  const [joinBookId, setJoinBookId] = useState('')
  const joinBook = books.find((book) => book.id === joinBookId)

  function showCircle(id) {
    setSelected(id)
    circles.reload()
  }

  return (
    <section className="prototype-page">
      <h2>Lesekreise</h2>
      <div className="prototype-columns">
        <section className="prototype-panel">
          <h3>Lesekreis gründen</h3>
          <ActionForm label="Lesekreis gründen" submitLabel="Lesekreis gründen"
            onSubmit={async (data) => showCircle((await createCircle(data)).id)}>
            <label>Name <input name="name" required /></label>
            <label>Buch <select name="book_id" defaultValue="" required>
              <option value="" disabled>Buch auswählen</option>
              <BookOptions books={books} />
            </select></label>
          </ActionForm>
        </section>
        <section className="prototype-panel">
          <h3>Lesekreis beitreten</h3>
          <ActionForm label="Lesekreis beitreten" submitLabel="Beitreten" onSubmit={async (data) => {
            const id = data.circle_id.trim()
            await joinCircle(id, data.edition_id)
            setJoinBookId('')
            showCircle(id)
          }}>
            <label>Kreis-ID <input name="circle_id" required /></label>
            <label>Buch des Lesekreises
              <select value={joinBookId} onChange={(event) => setJoinBookId(event.target.value)} required>
                <option value="">Buch auswählen</option>
                <BookOptions books={books} />
              </select>
            </label>
            <label>Eigene Ausgabe <select key={joinBookId} name="edition_id" required defaultValue="">
              <option value="" disabled>Ausgabe auswählen</option>
              <EditionOptions editions={joinBook?.editions ?? []} />
            </select></label>
          </ActionForm>
        </section>
      </div>
      <h3>Meine Lesekreise</h3>
      <ResourceStatus resource={circles} />
      {circles.data?.length === 0 && <p>Du bist noch in keinem Lesekreis.</p>}
      <ul className="prototype-list">
        {circles.data?.map((circle) => (
          <li key={circle.id}>
            <button type="button" aria-pressed={selected === circle.id} onClick={() => setSelected(circle.id)}>
              {circle.name}
            </button>
          </li>
        ))}
      </ul>
      {selected && (
        <CircleDetails key={selected} id={selected} books={books} userId={userId} onLeave={() => showCircle('')} />
      )}
    </section>
  )
}
