import { request, writeJson } from './client'

export const listCircles = () => request('/circles')
export const getCircle = (id) => request(`/circles/${id}`)
export const createCircle = (data) => writeJson('/circles', 'POST', data)
export const discoverCircles = (query) => request(`/circles/discover?q=${encodeURIComponent(query)}`)
export const getJoinOptions = (id) => request(`/circles/${encodeURIComponent(id)}/join-options`)
export const joinCircle = (id, editionId) =>
  writeJson(`/circles/${id}/memberships`, 'POST', { edition_id: editionId })
export const leaveCircle = (id) => request(`/circles/${id}/memberships/me`, { method: 'DELETE' })
export const setReadingPlan = (id, data) => writeJson(`/circles/${id}/reading-plan`, 'PUT', data)
export const setCircleVisibility = (id, isOpen) => writeJson(`/circles/${id}/visibility`, 'PUT', { is_open: isOpen })
export const removeMember = (id, memberId) => request(`/circles/${id}/memberships/${memberId}`, { method: 'DELETE' })

const threads = (id) => `/circles/${id}/threads`
export const listThreads = (id) => request(threads(id))
export const getThread = (id, threadId) => request(`${threads(id)}/${threadId}`)
export const createThread = (id, data) => writeJson(threads(id), 'POST', data)
export const createPost = (id, threadId, text) =>
  writeJson(`${threads(id)}/${threadId}/posts`, 'POST', { text })
export const closeThread = (id, threadId) =>
  request(`${threads(id)}/${threadId}/closure`, { method: 'PUT' })
export const deleteThread = (id, threadId) => request(`${threads(id)}/${threadId}`, { method: 'DELETE' })
