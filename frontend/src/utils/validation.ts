export function isValidEmail(value: string): boolean {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

export function isStrongPassword(value: string): boolean {
  return value.length >= 8
}

export function getAPIError(error: unknown, fallback: string): string {
  if (typeof error !== 'object' || error === null) return fallback
  const networkError = error as { code?: string; message?: string; response?: { data?: { detail?: string; error?: string } } }
  if (!networkError.response) {
    return networkError.code === 'ERR_NETWORK'
      ? 'Cannot reach the TriageStrand API. Confirm the Render backend is running and VITE_API_BASE_URL is set correctly.'
      : networkError.message || fallback
  }
  return networkError.response.data?.detail || networkError.response.data?.error || fallback
}
