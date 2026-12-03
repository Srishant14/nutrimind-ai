import axios from 'axios'

// In production (Vercel), VITE_API_URL points to the Railway backend.
// In development, the Vite proxy forwards /api → localhost:8001.
const BASE = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL}/api`
  : '/api'

const api = axios.create({
  baseURL: BASE,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

export default api

// User endpoints
export const usersApi = {
  create: (data: object) => api.post('/users', data),
  get: (userId: string) => api.get(`/users/${userId}`),
  update: (userId: string, data: object) => api.put(`/users/${userId}`, data),
}

// Chat endpoints
export const chatApi = {
  send: (data: object) => api.post('/chat', data),
  history: (userId: string) => api.get(`/chat/history/${userId}`),
}

// Food endpoints
export const foodApi = {
  analyze: (data: object) => api.post('/food/analyze', data),
  analyzeUpload: (formData: FormData) =>
    api.post('/food/analyze/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
  search: (q: string) => api.get(`/food/search?q=${encodeURIComponent(q)}`),
  get: (name: string, qty: number = 100) =>
    api.get(`/food/${encodeURIComponent(name)}?quantity_g=${qty}`),
}

// Meals endpoints
export const mealsApi = {
  log: (data: object) => api.post('/meals', data),
  list: (userId: string, date?: string) =>
    api.get(`/meals?user_id=${userId}${date ? `&date_str=${date}` : ''}`),
  get: (mealId: string) => api.get(`/meals/${mealId}`),
  delete: (mealId: string) => api.delete(`/meals/${mealId}`),
}

// Dashboard
export const dashboardApi = {
  get: (userId: string, date?: string) =>
    api.get(`/dashboard?user_id=${userId}${date ? `&date_str=${date}` : ''}`),
}

// Diet plan
export const dietApi = {
  generate: (userId: string, days: number = 1, instructions: string = '') =>
    api.post(`/diet/generate?user_id=${userId}&days=${days}&custom_instructions=${encodeURIComponent(instructions)}`),
  list: (userId: string) => api.get(`/diet/${userId}`),
}

// Health insights
export const healthApi = {
  insights: (userId: string, days: number = 7) =>
    api.get(`/health/insights?user_id=${userId}&days=${days}`),
}
