import { useCallback, useState } from 'react'
import { listBooks } from '../api/books'
import BookCard from '../components/BookCard'
import CatalogEditor from '../components/CatalogEditor'
import { FormatOptions } from '../components/EditionOptions'
import ResourceStatus from '../components/ResourceStatus'
import useResource from '../hooks/useResource'
import heroImage from '../../../img/mohammadreza-charkhgard-UolPvs1rBk8-unsplash.jpg'

export default function CatalogPage({ books, user, onChanged, loadError }) {
  const [filter, setFilter] = useState(null)
  const loadResults = useCallback(
    () => filter ? listBooks(filter.q, filter.format) : Promise.resolve([]),
    [filter],
  )
  const results = useResource(loadResults)
  const visibleBooks = filter ? results.data ?? [] : books

  function search(event) {
    event.preventDefault()
    const form = Object.fromEntries(new FormData(event.currentTarget))
    setFilter(form.q.trim() || form.format ? { q: form.q.trim(), format: form.format } : null)
  }

  async function refresh() {
    await onChanged()
    if (filter) results.reload()
  }

  return (
    <>
      <section className="hero" style={{ backgroundImage: `url(${heroImage})` }}>
        <h2 className="hero-title">Willkommen bei BookCircle</h2>
      </section>
      <section className="prototype-page">
        <h2>Aktuelle Bücher</h2>
        <form className="prototype-form" onSubmit={search}>
          <fieldset>
            <label>Titel oder Autor <input name="q" type="search" maxLength={200} /></label>
            <label>Formatfilter
              <select name="format"><option value="">Alle Formate</option><FormatOptions /></select>
            </label>
            <button type="submit">Suchen</button>
            <button type="reset" onClick={() => setFilter(null)}>Filter zurücksetzen</button>
          </fieldset>
        </form>
        {user.admin && <CatalogEditor books={books} onChanged={refresh} />}
        {loadError && <p className="error" role="alert">Bücher konnten nicht geladen werden: {loadError}</p>}
        {filter && <ResourceStatus resource={results} />}
        {filter && results.data?.length === 0 && <p>Keine passenden Bücher gefunden.</p>}
        <div className="grid">
          {visibleBooks.map((book) => (
            <BookCard key={book.id} book={book} userId={user.id} isAdmin={user.admin} onChanged={refresh} />
          ))}
        </div>
      </section>
    </>
  )
}
