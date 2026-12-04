/**
 * The WatchBox file format: what "export" writes and "import" reads.
 * The same format is used for autosave in localStorage.
 * Human-readable description: docs/file-format.md
 */

export const FORMAT_NAME = 'watchbox'
export const CURRENT_VERSION = 1

/** Upper bounds, so a huge or hostile file can't freeze the app. */
export const LIMITS = {
  lists: 100,
  itemsPerList: 1000, // matches the API's limit for /media/lookup and /stats
  viewings: 10000,
  nameLength: 100,
  idLength: 64,
} as const

export interface WatchList {
  id: string // generated in the browser; names can change, IDs don't
  name: string
  mediaIds: number[] // media_id values from the server's catalog
}

export interface Viewing {
  mediaId: number
  watchedOn: string // YYYY-MM-DD
  rating: number | null // 1-10, or null for "watched, not rated"
}

/** Everything the user owns. This is what the app keeps in memory. */
export interface WatchboxData {
  lists: WatchList[]
  viewings: Viewing[]
}

/** What actually gets written to a file. */
export interface WatchboxFile extends WatchboxData {
  format: typeof FORMAT_NAME
  version: number
  exportedAt: string // ISO timestamp, informational only
}

export type ParseResult = { ok: true; data: WatchboxData } | { ok: false; error: string }

export function emptyData(): WatchboxData {
  return { lists: [], viewings: [] }
}

export function newListId(): string {
  return crypto.randomUUID()
}

// ---------------------------------------------------------------- writing

export function serialize(data: WatchboxData, now: Date = new Date()): string {
  const file: WatchboxFile = {
    format: FORMAT_NAME,
    version: CURRENT_VERSION,
    exportedAt: now.toISOString(),
    lists: data.lists,
    viewings: data.viewings,
  }
  return JSON.stringify(file, null, 2)
}

export function exportFilename(now: Date = new Date()): string {
  return `watchbox-${now.toISOString().slice(0, 10)}.json`
}

// ---------------------------------------------------------------- reading
// Imported files are untrusted input: check every field, and rebuild clean
// objects instead of passing through whatever the file contained.

class FormatError extends Error {}

function fail(message: string): never {
  throw new FormatError(message)
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isPositiveInt(value: unknown): value is number {
  return typeof value === 'number' && Number.isInteger(value) && value >= 1
}

function isRealDate(text: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(text)) return false
  const year = Number(text.slice(0, 4))
  const month = Number(text.slice(5, 7))
  const day = Number(text.slice(8, 10))
  const date = new Date(Date.UTC(year, month - 1, day))
  // Rejects dates like 2026-02-31, which JavaScript would silently roll over.
  return (
    date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day
  )
}

function validateLists(raw: unknown): WatchList[] {
  if (!Array.isArray(raw)) fail('"lists" must be an array.')
  if (raw.length > LIMITS.lists) fail(`Too many lists (maximum ${LIMITS.lists}).`)

  const seenIds = new Set<string>()
  return raw.map((item: unknown, i: number) => {
    if (!isRecord(item)) fail(`lists[${i}] must be an object.`)

    const id = item.id
    if (typeof id !== 'string' || id.length < 1 || id.length > LIMITS.idLength) {
      fail(`lists[${i}].id must be text of 1-${LIMITS.idLength} characters.`)
    }
    if (seenIds.has(id)) fail(`lists[${i}].id "${id}" appears more than once.`)
    seenIds.add(id)

    const name = typeof item.name === 'string' ? item.name.trim() : ''
    if (name.length < 1 || name.length > LIMITS.nameLength) {
      fail(`lists[${i}].name must be 1-${LIMITS.nameLength} characters.`)
    }

    const mediaIds = item.mediaIds
    if (!Array.isArray(mediaIds)) fail(`lists[${i}].mediaIds must be an array.`)
    if (mediaIds.length > LIMITS.itemsPerList) {
      fail(`lists[${i}] has too many movies (maximum ${LIMITS.itemsPerList}).`)
    }
    mediaIds.forEach((m: unknown, j: number) => {
      if (!isPositiveInt(m)) fail(`lists[${i}].mediaIds[${j}] must be a positive whole number.`)
    })

    // Duplicates in one list make no sense, so drop them quietly.
    return { id, name, mediaIds: [...new Set(mediaIds as number[])] }
  })
}

function validateViewings(raw: unknown): Viewing[] {
  if (!Array.isArray(raw)) fail('"viewings" must be an array.')
  if (raw.length > LIMITS.viewings) fail(`Too many viewings (maximum ${LIMITS.viewings}).`)

  const seen = new Set<number>()
  return raw.map((item: unknown, i: number) => {
    if (!isRecord(item)) fail(`viewings[${i}] must be an object.`)

    const mediaId = item.mediaId
    if (!isPositiveInt(mediaId)) fail(`viewings[${i}].mediaId must be a positive whole number.`)
    if (seen.has(mediaId)) fail(`viewings[${i}]: movie ${mediaId} appears more than once.`)
    seen.add(mediaId)

    const watchedOn = item.watchedOn
    if (typeof watchedOn !== 'string' || !isRealDate(watchedOn)) {
      fail(`viewings[${i}].watchedOn must be a real date written YYYY-MM-DD.`)
    }

    const rating = item.rating ?? null // a missing rating means "not rated"
    if (rating !== null && !(typeof rating === 'number' && Number.isInteger(rating) && rating >= 1 && rating <= 10)) {
      fail(`viewings[${i}].rating must be a whole number from 1 to 10, or null.`)
    }

    return { mediaId, watchedOn, rating }
  })
}

function validate(raw: unknown): WatchboxData {
  if (!isRecord(raw) || raw.format !== FORMAT_NAME) fail('This is not a WatchBox file.')

  const version = raw.version
  if (typeof version !== 'number' || !Number.isInteger(version) || version < 1) {
    fail('The file has a missing or invalid "version".')
  }
  if (version > CURRENT_VERSION) {
    fail(`This file is version ${version}, but this app only understands up to version ${CURRENT_VERSION}.`)
  }
  // When a version 2 exists, upgrade older files here before validating.

  return { lists: validateLists(raw.lists), viewings: validateViewings(raw.viewings) }
}

export function parseImport(text: string): ParseResult {
  let raw: unknown
  try {
    raw = JSON.parse(text)
  } catch {
    return { ok: false, error: 'This file is not valid JSON.' }
  }
  try {
    return { ok: true, data: validate(raw) }
  } catch (error) {
    if (error instanceof FormatError) return { ok: false, error: error.message }
    throw error
  }
}
