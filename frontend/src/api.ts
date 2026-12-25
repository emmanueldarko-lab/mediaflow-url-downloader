import axios from 'axios'

// Local dev uses the FastAPI backend on 127.0.0.1:8000 (explicit IPv4 avoids
// Windows resolving "localhost" to IPv6 ::1 first).
// On Vercel (or any hosted origin) use same-origin /api Python functions unless
// VITE_API_URL points to a dedicated backend host.
const isLocal = typeof window !== 'undefined' &&
  (window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost')
const defaultBaseURL = isLocal ? 'http://127.0.0.1:8000/api' : '/api'

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || defaultBaseURL })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
