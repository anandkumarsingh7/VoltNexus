const rawBaseUrl = import.meta.env.VITE_API_BASE_URL ?? ''
const API_BASE_URL = rawBaseUrl.trim().replace(/\/+$/, '')

const DEFAULT_TIMEOUT_MS = 8000

export class ApiError extends Error {
  constructor(message, { status = 0, code = 'network_error', details = [] } = {}) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.details = details
  }
}

export async function apiRequest(path, options = {}) {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, signal: externalSignal, headers, ...rest } = options
  const controller = new AbortController()
  let timedOut = false

  const timeoutId = setTimeout(() => {
    timedOut = true
    controller.abort()
  }, timeoutMs)

  const handleExternalAbort = () => controller.abort()
  if (externalSignal) {
    if (externalSignal.aborted) {
      clearTimeout(timeoutId)
      controller.abort()
    } else {
      externalSignal.addEventListener('abort', handleExternalAbort, { once: true })
    }
  }

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      ...rest,
      headers: {
        Accept: 'application/json',
        ...headers,
      },
      signal: controller.signal,
    })

    const contentType = response.headers.get('content-type') ?? ''
    const isJson = contentType.includes('application/json')
    const body = isJson ? await response.json() : null

    if (!response.ok) {
      const apiErr = body?.error
      throw new ApiError(
        apiErr?.message ?? `Request failed with status ${response.status}.`,
        {
          status: response.status,
          code: apiErr?.code ?? 'http_error',
          details: apiErr?.details ?? [],
        },
      )
    }

    return body
  } catch (err) {
    if (err instanceof ApiError) {
      throw err
    }
    if (err?.name === 'AbortError') {
      if (timedOut) {
        throw new ApiError('Request timed out.', { code: 'timeout' })
      }
      throw err
    }
    throw new ApiError('Unable to reach the backend API.', { code: 'network_error' })
  } finally {
    clearTimeout(timeoutId)
    if (externalSignal) {
      externalSignal.removeEventListener('abort', handleExternalAbort)
    }
  }
}
