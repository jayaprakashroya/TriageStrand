import axios from 'axios'

const productionApiBaseUrl = 'https://triagestrand-6.onrender.com/api/v1'
const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim()
const isLocalApiBaseUrl = configuredApiBaseUrl?.includes('127.0.0.1') || configuredApiBaseUrl?.includes('localhost')
const apiBaseUrl = import.meta.env.PROD
  ? (configuredApiBaseUrl && !isLocalApiBaseUrl ? configuredApiBaseUrl : productionApiBaseUrl)
  : (configuredApiBaseUrl || '/api/v1')

export const apiClient = axios.create({
  baseURL: apiBaseUrl,
  timeout: 30_000,
})

apiClient.interceptors.request.use((config) => {
  const accessToken =
    localStorage.getItem('incident_sense_access_token') ||
    localStorage.getItem('smartdesk_access_token')
  const organizationId =
    localStorage.getItem('incident_sense_organization') ||
    localStorage.getItem('smartdesk_organization')

  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`
  if (organizationId) config.headers['X-Organization-ID'] = organizationId
  return config
})

apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401) {
      for (const key of [
        'incident_sense_access_token',
        'incident_sense_refresh_token',
        'incident_sense_organization',
        'smartdesk_access_token',
        'smartdesk_refresh_token',
        'smartdesk_organization',
      ]) localStorage.removeItem(key)
      window.dispatchEvent(new Event('incident-sense-auth-changed'))
      if (window.location.pathname !== '/login') {
        window.location.assign('/login')
      }
    }
    return Promise.reject(error)
  },
)
