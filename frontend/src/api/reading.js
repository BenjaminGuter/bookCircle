import { request } from './client'

export const getProgress = (editionId, signal) =>
  request(`/editions/${editionId}/progress`, { signal })

export const updateProgress = (editionId, page, correction) =>
  request(`/editions/${editionId}/progress`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ page, correction }),
  })
