import { describe, expect, it } from 'vitest'
import { LIMITS, emptyData } from './format.ts'
import type { WatchboxData } from './format.ts'
import { collectMediaIds, reducer } from './state.ts'

const withList: WatchboxData = {
  lists: [{ id: 'L1', name: 'Horror', mediaIds: [5, 17] }],
  viewings: [{ mediaId: 5, watchedOn: '2026-01-01', rating: 7 }],
}

describe('lists', () => {
  it('creates a list with a trimmed name', () => {
    const next = reducer(emptyData(), { type: 'createList', id: 'a', name: '  Comfort  ' })
    expect(next.lists).toEqual([{ id: 'a', name: 'Comfort', mediaIds: [] }])
  })

  it('ignores blank or over-long names', () => {
    const state = emptyData()
    expect(reducer(state, { type: 'createList', id: 'a', name: '   ' }) === state).toBe(true)
    expect(reducer(state, { type: 'createList', id: 'a', name: 'x'.repeat(LIMITS.nameLength + 1) }) === state).toBe(true)
  })

  it('stops at the list limit', () => {
    const full: WatchboxData = {
      lists: Array.from({ length: LIMITS.lists }, (_, i) => ({ id: `id${i}`, name: 'L', mediaIds: [] })),
      viewings: [],
    }
    expect(reducer(full, { type: 'createList', id: 'extra', name: 'One more' }) === full).toBe(true)
  })

  it('renames and deletes', () => {
    expect(reducer(withList, { type: 'renameList', id: 'L1', name: 'Scary' }).lists[0]?.name).toBe('Scary')
    expect(reducer(withList, { type: 'deleteList', id: 'L1' }).lists).toEqual([])
  })

  it('does nothing for an unknown list', () => {
    expect(reducer(withList, { type: 'renameList', id: 'nope', name: 'X' }) === withList).toBe(true)
    expect(reducer(withList, { type: 'deleteList', id: 'nope' }) === withList).toBe(true)
  })

  it('deleting a list keeps the watch history', () => {
    expect(reducer(withList, { type: 'deleteList', id: 'L1' }).viewings).toEqual(withList.viewings)
  })
})

describe('list contents', () => {
  it('adds a movie once', () => {
    const added = reducer(withList, { type: 'addToList', listId: 'L1', mediaId: 18 })
    expect(added.lists[0]?.mediaIds).toEqual([5, 17, 18])
    expect(reducer(added, { type: 'addToList', listId: 'L1', mediaId: 18 }) === added).toBe(true)
  })

  it('ignores adding to a missing list', () => {
    expect(reducer(withList, { type: 'addToList', listId: 'nope', mediaId: 1 }) === withList).toBe(true)
  })

  it('removes a movie', () => {
    expect(reducer(withList, { type: 'removeFromList', listId: 'L1', mediaId: 5 }).lists[0]?.mediaIds).toEqual([17])
    expect(reducer(withList, { type: 'removeFromList', listId: 'L1', mediaId: 99 }) === withList).toBe(true)
  })

  it('does not change other lists', () => {
    const two: WatchboxData = {
      lists: [...withList.lists, { id: 'L2', name: 'Other', mediaIds: [1] }],
      viewings: [],
    }
    const next = reducer(two, { type: 'addToList', listId: 'L1', mediaId: 18 })
    expect(next.lists[1] === two.lists[1]).toBe(true)
  })

  it('stops at the per-list limit', () => {
    const big: WatchboxData = {
      lists: [{ id: 'L', name: 'Big', mediaIds: Array.from({ length: LIMITS.itemsPerList }, (_, i) => i + 1) }],
      viewings: [],
    }
    expect(reducer(big, { type: 'addToList', listId: 'L', mediaId: 99999 }) === big).toBe(true)
  })
})

describe('viewings', () => {
  it('marks watched with no rating, and not twice', () => {
    const next = reducer(emptyData(), { type: 'markWatched', mediaId: 3, watchedOn: '2026-02-02' })
    expect(next.viewings).toEqual([{ mediaId: 3, watchedOn: '2026-02-02', rating: null }])
    expect(reducer(next, { type: 'markWatched', mediaId: 3, watchedOn: '2026-03-03' }) === next).toBe(true)
  })

  it('unwatching removes the rating too', () => {
    expect(reducer(withList, { type: 'unwatch', mediaId: 5 }).viewings).toEqual([])
    expect(reducer(withList, { type: 'unwatch', mediaId: 99 }) === withList).toBe(true)
  })

  it('updates the rating of a watched movie and keeps its date', () => {
    const next = reducer(withList, { type: 'setRating', mediaId: 5, rating: 9, watchedOn: '2030-01-01' })
    expect(next.viewings).toEqual([{ mediaId: 5, watchedOn: '2026-01-01', rating: 9 }])
  })

  it('rating an unwatched movie marks it watched', () => {
    const next = reducer(emptyData(), { type: 'setRating', mediaId: 8, rating: 4, watchedOn: '2026-05-05' })
    expect(next.viewings).toEqual([{ mediaId: 8, watchedOn: '2026-05-05', rating: 4 }])
  })

  it('clears a rating without unwatching', () => {
    const next = reducer(withList, { type: 'setRating', mediaId: 5, rating: null, watchedOn: '2030-01-01' })
    expect(next.viewings).toEqual([{ mediaId: 5, watchedOn: '2026-01-01', rating: null }])
  })

  it('clearing the rating of an unwatched movie does nothing', () => {
    const state = emptyData()
    expect(reducer(state, { type: 'setRating', mediaId: 8, rating: null, watchedOn: '2026-05-05' }) === state).toBe(true)
  })

  it('rejects invalid ratings', () => {
    for (const rating of [0, 11, 5.5]) {
      expect(reducer(withList, { type: 'setRating', mediaId: 5, rating, watchedOn: '2026-05-05' }) === withList).toBe(true)
    }
  })
})

describe('replaceAll and collectMediaIds', () => {
  it('replaces everything', () => {
    expect(reducer(withList, { type: 'replaceAll', data: emptyData() })).toEqual(emptyData())
  })

  it('collects ids from lists and viewings, sorted without duplicates', () => {
    const data: WatchboxData = {
      lists: [
        { id: 'a', name: 'A', mediaIds: [9, 3] },
        { id: 'b', name: 'B', mediaIds: [3, 1] },
      ],
      viewings: [{ mediaId: 20, watchedOn: '2026-01-01', rating: null }],
    }
    expect(collectMediaIds(data)).toEqual([1, 3, 9, 20])
    expect(collectMediaIds(emptyData())).toEqual([])
  })
})
