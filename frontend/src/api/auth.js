import { request } from './client'

function submit(path, data) {
  return request(`/auth/${path}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  })
}

export const register = (data) => submit('register', data)
export const login = (data) => submit('login', data)
export const getSession = () => request('/auth/me')
export const logout = () => request('/auth/logout', { method: 'POST' })
