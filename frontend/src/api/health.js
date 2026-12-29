import { apiRequest } from './client.js'

function isAbortError(err) {
  return err?.name === 'AbortError' && err?.code !== 'timeout'
}

export async function fetchSystemHealth({ signal } = {}) {
  const [livenessResult, readinessResult] = await Promise.allSettled([
    apiRequest('/health', { signal }),
    apiRequest('/health/ready', { signal }),
  ])

  if (
    (livenessResult.status === 'rejected' && isAbortError(livenessResult.reason)) ||
    (readinessResult.status === 'rejected' && isAbortError(readinessResult.reason))
  ) {
    const abortErr = new Error('Health check aborted.')
    abortErr.name = 'AbortError'
    throw abortErr
  }

  const liveness =
    livenessResult.status === 'fulfilled'
      ? {
          state: 'ok',
          service: livenessResult.value?.service ?? 'voltnexus-api',
          phase: livenessResult.value?.phase ?? null,
          credentialsConfigured:
            typeof livenessResult.value?.database?.credentials_configured === 'boolean'
              ? livenessResult.value.database.credentials_configured
              : null,
          error: null,
        }
      : {
          state: 'unreachable',
          service: null,
          phase: null,
          credentialsConfigured: null,
          error: livenessResult.reason?.message ?? 'API liveness check failed.',
        }

  const readiness =
    readinessResult.status === 'fulfilled'
      ? {
          state: 'ready',
          databaseStatus: readinessResult.value?.database?.status ?? 'ok',
          statusCode: 200,
          error: null,
        }
      : {
          state: readinessResult.reason?.status === 503 ? 'not_ready' : 'unreachable',
          databaseStatus: 'unavailable',
          statusCode: readinessResult.reason?.status ?? 0,
          error: readinessResult.reason?.message ?? 'Database readiness check failed.',
        }

  return {
    liveness,
    readiness,
    checkedAt: new Date(),
  }
}
