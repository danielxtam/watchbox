import { useEffect, useMemo, useReducer, useSyncExternalStore } from 'react'
import type { Viewing } from '../lib/format.ts'
import { getSaveFailed, loadSaved, save, subscribeToSaveStatus } from '../lib/storage.ts'
import { reducer } from '../lib/state.ts'

/**
 * The app's single source of truth: the user's lists and watch history.
 * Loads the autosave on startup and saves again after every change.
 */
export function useWatchbox() {
  // Third argument = initializer: loadSaved runs once, on the first render only.
  const [data, dispatch] = useReducer(reducer, undefined, loadSaved)

  useEffect(() => {
    save(data)
  }, [data])

  // True when the browser refused the last save (storage full or blocked).
  const saveFailed = useSyncExternalStore(subscribeToSaveStatus, getSaveFailed)

  // Look a movie's viewing up by ID without scanning the array each time.
  const viewings = useMemo(
    () => new Map<number, Viewing>(data.viewings.map((v) => [v.mediaId, v])),
    [data.viewings],
  )

  return { data, dispatch, viewings, saveFailed }
}

export type Watchbox = ReturnType<typeof useWatchbox>
