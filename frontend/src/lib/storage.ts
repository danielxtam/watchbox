/** Browser-side persistence: autosave in localStorage, plus file import/export. */

import { emptyData, exportFilename, parseImport, serialize } from './format.ts'
import type { ParseResult, WatchboxData } from './format.ts'

const STORAGE_KEY = 'watchbox:data'
const CORRUPT_KEY = 'watchbox:data:corrupt'
export const MAX_IMPORT_BYTES = 1_000_000

/** Load the autosaved data. Never throws: worst case you get an empty start. */
export function loadSaved(): WatchboxData {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw === null) return emptyData()

    const result = parseImport(raw)
    if (result.ok) return result.data

    // Unreadable data: keep a copy instead of letting the next save erase it.
    localStorage.setItem(CORRUPT_KEY, raw)
  } catch {
    // localStorage can be unavailable (private mode, blocked, full).
  }
  return emptyData()
}

// A tiny store so the UI can show a warning when saving fails. React reads it
// with useSyncExternalStore (see hooks/useWatchbox.ts).
let lastSaveFailed = false
const listeners = new Set<() => void>()

function setSaveFailed(failed: boolean): void {
  if (failed === lastSaveFailed) return
  lastSaveFailed = failed
  listeners.forEach((listener) => listener())
}

export function subscribeToSaveStatus(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

export function getSaveFailed(): boolean {
  return lastSaveFailed
}

/** Autosave. Returns false if the browser refused, and records that for the UI. */
export function save(data: WatchboxData): boolean {
  try {
    localStorage.setItem(STORAGE_KEY, serialize(data))
    setSaveFailed(false)
    return true
  } catch {
    setSaveFailed(true)
    return false
  }
}

/** Trigger a browser download of the data as a .json file. */
export function downloadExport(data: WatchboxData): void {
  const blob = new Blob([serialize(data)], { type: 'application/json' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = exportFilename()
  link.click()
  URL.revokeObjectURL(url)
}

/** Read and validate a file the user picked. */
export async function readImportFile(file: File): Promise<ParseResult> {
  if (file.size > MAX_IMPORT_BYTES) {
    return { ok: false, error: 'This file is too large (maximum 1 MB).' }
  }
  return parseImport(await file.text())
}
