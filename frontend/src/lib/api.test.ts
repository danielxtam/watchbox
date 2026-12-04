import { afterEach, describe, expect, it } from 'vitest'
import { ApiError, buildSearchQuery, lookupMedia, searchMedia } from './api.ts'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

function fakeFetch(status: number, body: unknown): { calls: { url: string; init?: RequestInit }[] } {
  const calls: { url: string; init?: RequestInit }[] = []
  globalThis.fetch = (async (url: string, init?: RequestInit) => {
    calls.push({ url, init })
    return new Response(JSON.stringify(body), { status })
  }) as typeof fetch
  return { calls }
}

describe('buildSearchQuery', () => {
  it('is empty with no filters', () => {
    expect(buildSearchQuery({})).toBe('')
  })
  it('repeats the genre parameter', () => {
    expect(buildSearchQuery({ genre: ['Horror', 'Sci-Fi'] })).toBe('?genre=Horror&genre=Sci-Fi')
  })
  it('maps camelCase options to the API names and keeps zero offsets', () => {
    const q = buildSearchQuery({ search: 'a b', yearMin: 1990, maxRuntime: 100, sort: 'duration', order: 'desc', offset: 0 })
    expect(q).toBe('?search=a+b&year_min=1990&max_runtime=100&sort=duration&order=desc&offset=0')
  })
})

describe('requests', () => {
  it('searchMedia calls GET /api/media with the query', async () => {
    const { calls } = fakeFetch(200, { items: [], total: 0, limit: 20, offset: 0 })
    await searchMedia({ search: 'moana' })
    expect(calls[0]?.url).toBe('/api/media?search=moana')
  })

  it('lookupMedia posts the ids as media_ids', async () => {
    const { calls } = fakeFetch(200, { items: [], missing_ids: [] })
    await lookupMedia([1, 2])
    expect(calls[0]?.url).toBe('/api/media/lookup')
    expect(calls[0]?.init?.method).toBe('POST')
    expect(calls[0]?.init?.body).toBe('{"media_ids":[1,2]}')
  })

  it('turns an error response into an ApiError with the server message', async () => {
    fakeFetch(404, { detail: 'Media not found' })
    try {
      await searchMedia()
      throw new Error('should have thrown')
    } catch (error) {
      expect(error instanceof ApiError).toBe(true)
      expect((error as ApiError).status).toBe(404)
      expect((error as ApiError).message).toBe('Media not found')
    }
  })

  it('falls back to a generic message for validation errors', async () => {
    fakeFetch(422, { detail: [{ msg: 'bad' }] })
    try {
      await searchMedia()
      throw new Error('should have thrown')
    } catch (error) {
      expect((error as ApiError).message).toBe('Request failed (422)')
    }
  })
})
