import { useCallback, useState } from 'react'
import { Alert, Button, FormControl, InputLabel, NativeSelect, Paper, TextField } from '@mui/material'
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
      <section className="content-page catalog-page">
        <header className="catalog-hero" style={{ '--hero-image': `url(${heroImage})` }}>
          <h1>Dein nächstes<br /> Buch wartet.</h1>
          <p>Entdecke Bücher und finde die Ausgabe, die zu dir passt.</p>
          <Button variant="contained" className="hero-action" onClick={() => {
            document.getElementById('katalog')?.scrollIntoView()
          }}>Katalog entdecken</Button>
        </header>
        <div className="page-heading" id="katalog">
          <h2>Bücher entdecken</h2>
          {(!filter || results.data) && !loadError && <p>{visibleBooks.length} {visibleBooks.length === 1 ? 'Werk' : 'Werke'}</p>}
        </div>
        <Paper variant="outlined" component="form" className="catalog-search" onSubmit={search}>
          <TextField name="q" type="search" label="Titel oder Autor" slotProps={{ htmlInput: { maxLength: 200 } }} />
          <FormControl variant="standard" className="format-filter">
            <InputLabel htmlFor="catalog-format" shrink>Format</InputLabel>
            <NativeSelect inputProps={{ id: 'catalog-format', name: 'format' }} defaultValue="">
              <option value="">Alle Formate</option>
              <FormatOptions />
            </NativeSelect>
          </FormControl>
          <Button type="submit" variant="contained">Suchen</Button>
          {filter && <Button type="reset" onClick={() => setFilter(null)}>Zurücksetzen</Button>}
        </Paper>
        {user.admin && <CatalogEditor books={books} onChanged={refresh} />}
        {loadError && <Alert severity="error">Bücher konnten nicht geladen werden: {loadError}</Alert>}
        {filter && <ResourceStatus resource={results} />}
        {filter && results.data?.length === 0 && <Paper className="empty-panel" variant="outlined">Keine passenden Bücher gefunden.</Paper>}
        <div className="grid">
          {visibleBooks.map((book) => (
            <BookCard key={book.id} book={book} userId={user.id} isAdmin={user.admin} onChanged={refresh} />
          ))}
        </div>
      </section>
    </>
  )
}
