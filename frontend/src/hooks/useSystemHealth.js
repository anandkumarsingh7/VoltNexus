import { useCallback, useEffect, useState } from 'react'
import { fetchSystemHealth } from '../api/health.js'

const INITIAL_STATE = {
  loading: true,
  liveness: { state: 'checking', service: null, phase: null, credentialsConfigured: null, error: null },
  readiness: { state: 'checking', databaseStatus: null, statusCode: 0, error: null },
  checkedAt: null,
}

export function useSystemHealth() {
  const [state, setState] = useState(INITIAL_STATE)
  const [refreshTick, setRefreshTick] = useState(0)

  const refresh = useCallback(() => {
    setState((prev) => ({
      ...prev,
      loading: true,
    }))
    setRefreshTick((tick) => tick + 1)
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    let active = true

    fetchSystemHealth({ signal: controller.signal })
      .then((result) => {
        if (!active) return
        setState({
          loading: false,
          liveness: result.liveness,
          readiness: result.readiness,
          checkedAt: result.checkedAt,
        })
      })
      .catch((err) => {
        if (!active || err?.name === 'AbortError') return
        setState({
          loading: false,
          liveness: {
            state: 'unreachable',
            service: null,
            phase: null,
            credentialsConfigured: null,
            error: 'Unable to complete health check.',
          },
          readiness: {
            state: 'unreachable',
            databaseStatus: 'unavailable',
            statusCode: 0,
            error: 'Unable to complete readiness check.',
          },
          checkedAt: new Date(),
        })
      })

    return () => {
      active = false
      controller.abort()
    }
  }, [refreshTick])

  return { ...state, refresh }
}
