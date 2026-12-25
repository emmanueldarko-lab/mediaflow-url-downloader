import axios from 'axios'
// Use 127.0.0.1 explicitly: the backend binds to 127.0.0.1 and Windows may resolve
// "localhost" to IPv6 ::1 first, causing connection failures in some browsers.
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api' })
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})
