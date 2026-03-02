import { useEffect, useRef, useState } from 'react'

interface PollingOptions<T> {
  fetcher: () => Promise<T>
  /** Return true to stop polling */
  isDone: (data: T) => boolean
  interval?: number
  enabled?: boolean
}

export function usePolling<T>({ fetcher, isDone, interval = 2000, enabled = true }: PollingOptions<T>) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState<Error | null>(null)
  const [stopped, setStopped] = useState(false)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    if (!enabled || stopped) return

    let cancelled = false

    async function poll() {
      try {
        const result = await fetcher()
        if (cancelled) return
        setData(result)
        if (isDone(result)) {
          setStopped(true)
          return
        }
        timerRef.current = setTimeout(poll, interval)
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err : new Error(String(err)))
      }
    }

    poll()

    return () => {
      cancelled = true
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [enabled, stopped])

  return { data, error, stopped }
}
