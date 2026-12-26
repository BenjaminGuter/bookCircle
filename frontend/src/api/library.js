import { request, writeJson } from './client'

export const listShelves = () => request('/shelves')
export const getShelf = (id) => request(`/shelves/${id}`)
export const createShelf = (name) => writeJson('/shelves', 'POST', { name })
export const putShelfBook = (id, bookId, status) =>
  writeJson(`/shelves/${id}/books/${bookId}`, 'PUT', { status })
export const removeShelfBook = (id, bookId) =>
  request(`/shelves/${id}/books/${bookId}`, { method: 'DELETE' })
