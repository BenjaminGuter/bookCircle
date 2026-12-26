import { API_BASE, request, writeJson } from './client'

export const getHealth = () => request('/health/db')

// Werke mit ihren Ausgaben: [{ id, title, authors, editions: [{ id, format, page_count, cover_url, ... }] }]
export function listBooks(query = '', format = '') {
  const search = new URLSearchParams()
  if (query) search.set('q', query)
  if (format) search.set('format', format)
  return request(search.size ? `/books?${search}` : '/books')
}

export const createBook = (data) => writeJson('/books', 'POST', data)
export const updateBook = (id, data) => writeJson(`/books/${id}`, 'PUT', data)
export const createEdition = (id, data) => writeJson(`/books/${id}/editions`, 'POST', data)
export const updateEdition = (id, editionId, data) =>
  writeJson(`/books/${id}/editions/${editionId}`, 'PUT', data)

// Cover gehören zur Ausgabe (nicht zum Werk). version erzwingt ein Neuladen nach Upload/Löschen.
export const coverSrc = (editionId, version = 0) => `${API_BASE}/editions/${editionId}/cover?v=${version}`

// Nur Admin. Hinzufügen und Ändern sind dieselbe Operation.
export function uploadCover(editionId, file) {
  const form = new FormData()
  form.append('file', file)
  return request(`/editions/${editionId}/cover`, { method: 'PUT', body: form })
}

// Nur Admin
export const deleteCover = (editionId) => request(`/editions/${editionId}/cover`, { method: 'DELETE' })
