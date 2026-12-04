import { beforeEach, describe, expect, it } from 'vitest'
import { emptyData } from './format.ts'
import { loadSaved, save } from './storage.ts'

// A tiny in-memory stand-in for the browser's localStorage.
function installFakeStorage(failWrites = false): Map<string, string> {
  const store = new Map<string, string>()
  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => {
        if (failWrites) throw new Error('QuotaExceededError')
        store.set(k, v)
      },
    },
  })
  return store
}

describe('storage', () => {
  let store: Map<string, string>
  beforeEach(() => {
    store = installFakeStorage()
  })

  it('starts empty when nothing is saved', () => {
    expect(loadSaved()).toEqual(emptyData())
  })

  it('saves and loads', () => {
    const data = { lists: [{ id: 'a', name: 'Mine', mediaIds: [1, 2] }], viewings: [] }
    expect(save(data)).toBe(true)
    expect(loadSaved()).toEqual(data)
  })

  it('keeps a backup copy of unreadable data instead of silently losing it', () => {
    store.set('watchbox:data', '{broken')
    expect(loadSaved()).toEqual(emptyData())
    expect(store.get('watchbox:data:corrupt')).toBe('{broken')
  })

  it('reports a failed save instead of throwing', () => {
    installFakeStorage(true)
    expect(save(emptyData())).toBe(false)
  })
})
