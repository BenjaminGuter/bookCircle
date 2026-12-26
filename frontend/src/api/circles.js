import { request, writeJson } from './client'

export const listCircles = () => request('/circles')
export const getCircle = (id) => request(`/circles/${id}`)
export const createCircle = (data) => writeJson('/circles', 'POST', data)
export const joinCircle = (id, editionId) =>
  writeJson(`/circles/${id}/memberships`, 'POST', { edition_id: editionId })
export const leaveCircle = (id) => request(`/circles/${id}/memberships/me`, { method: 'DELETE' })
export const setReadingPlan = (id, data) => writeJson(`/circles/${id}/reading-plan`, 'PUT', data)

const threads = (id) => `/circles/${id}/threads`
export const listThreads = (id) => request(threads(id))
export const getThread = (id, threadId) => request(`${threads(id)}/${threadId}`)
export const createThread = (id, data) => writeJson(threads(id), 'POST', data)
export const createPost = (id, threadId, text) =>
  writeJson(`${threads(id)}/${threadId}/posts`, 'POST', { text })
