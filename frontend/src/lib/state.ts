/**
 * All the ways the user's data can change, as one pure function.
 * No React in here: easy to read, and easy to test.
 *
 * Rule of thumb: an action that can't apply (unknown list, duplicate movie,
 * invalid rating) returns the SAME state object, so React skips the update.
 */

import { LIMITS } from './format.ts'
import type { Viewing, WatchboxData } from './format.ts'

export type Action =
  | { type: 'replaceAll'; data: WatchboxData }
  | { type: 'createList'; id: string; name: string }
  | { type: 'renameList'; id: string; name: string }
  | { type: 'deleteList'; id: string }
  | { type: 'addToList'; listId: string; mediaId: number }
  | { type: 'removeFromList'; listId: string; mediaId: number }
  | { type: 'markWatched'; mediaId: number; watchedOn: string }
  | { type: 'unwatch'; mediaId: number }
  // Rating a movie you haven't marked as watched also marks it watched on `watchedOn`.
  | { type: 'setRating'; mediaId: number; rating: number | null; watchedOn: string }

function validName(raw: string): string | null {
  const name = raw.trim()
  return name.length >= 1 && name.length <= LIMITS.nameLength ? name : null
}

export function reducer(state: WatchboxData, action: Action): WatchboxData {
  switch (action.type) {
    case 'replaceAll':
      return action.data

    case 'createList': {
      const name = validName(action.name)
      if (name === null || state.lists.length >= LIMITS.lists) return state
      return { ...state, lists: [...state.lists, { id: action.id, name, mediaIds: [] }] }
    }

    case 'renameList': {
      const name = validName(action.name)
      if (name === null || !state.lists.some((l) => l.id === action.id)) return state
      return { ...state, lists: state.lists.map((l) => (l.id === action.id ? { ...l, name } : l)) }
    }

    case 'deleteList':
      if (!state.lists.some((l) => l.id === action.id)) return state
      return { ...state, lists: state.lists.filter((l) => l.id !== action.id) }

    case 'addToList': {
      const list = state.lists.find((l) => l.id === action.listId)
      if (!list || list.mediaIds.includes(action.mediaId) || list.mediaIds.length >= LIMITS.itemsPerList) {
        return state
      }
      const mediaIds = [...list.mediaIds, action.mediaId]
      return { ...state, lists: state.lists.map((l) => (l === list ? { ...l, mediaIds } : l)) }
    }

    case 'removeFromList': {
      const list = state.lists.find((l) => l.id === action.listId)
      if (!list || !list.mediaIds.includes(action.mediaId)) return state
      const mediaIds = list.mediaIds.filter((m) => m !== action.mediaId)
      return { ...state, lists: state.lists.map((l) => (l === list ? { ...l, mediaIds } : l)) }
    }

    case 'markWatched':
      if (state.viewings.some((v) => v.mediaId === action.mediaId)) return state
      if (state.viewings.length >= LIMITS.viewings) return state
      return {
        ...state,
        viewings: [...state.viewings, { mediaId: action.mediaId, watchedOn: action.watchedOn, rating: null }],
      }

    case 'unwatch':
      if (!state.viewings.some((v) => v.mediaId === action.mediaId)) return state
      return { ...state, viewings: state.viewings.filter((v) => v.mediaId !== action.mediaId) }

    case 'setRating': {
      const { rating } = action
      if (rating !== null && !(Number.isInteger(rating) && rating >= 1 && rating <= 10)) return state

      const existing = state.viewings.find((v) => v.mediaId === action.mediaId)
      if (existing) {
        if (existing.rating === rating) return state
        return {
          ...state,
          viewings: state.viewings.map((v) => (v === existing ? { ...v, rating } : v)),
        }
      }
      if (rating === null || state.viewings.length >= LIMITS.viewings) return state
      const created: Viewing = { mediaId: action.mediaId, watchedOn: action.watchedOn, rating }
      return { ...state, viewings: [...state.viewings, created] }
    }
  }
}

/** Every movie ID the user's data refers to, sorted and without duplicates. */
export function collectMediaIds(data: WatchboxData): number[] {
  const ids = new Set<number>()
  for (const list of data.lists) for (const id of list.mediaIds) ids.add(id)
  for (const viewing of data.viewings) ids.add(viewing.mediaId)
  return [...ids].sort((a, b) => a - b)
}
