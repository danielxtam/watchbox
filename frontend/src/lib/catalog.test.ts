import { afterEach, describe, expect, it } from 'vitest'
import { chunk, findMissingIds, lookupAll } from './catalog.ts'

const realFetch = globalThis.fetch
afterEach(() => {
  globalThis.fetch = realFetch
})

// Pretend server: ids above 1000000 "don't exist". Records how many ids each request carried.
function fakeServer(): number[] {
  const sizes: number[] = []
  globalThis.fetch = (async (_url: string, init?: RequestInit) => {
    const ids: number[] = JSON.parse(String(init?.body)).media_ids
    sizes.push(ids.length)
    const found = ids.filter((id) => id <= 1_000_000)
    return new Response(
      JSON.stringify({
        items: found.map((id) => ({ media_id: id, title: `M${id}`, release_year: 2000, duration_minutes: 90, genres: [] })),
        missing_ids: ids.filter((id) => id > 1_000_000),
      }),
      { status: 200 },
    )
  }) as typeof fetch
  return sizes
}

describe('chunk', () => {
  it('splits into parts of at most the given size', () => {
    expect(chunk([1, 2, 3, 4, 5], 2)).toEqual([[1, 2], [3, 4], [5]])
    expect(chunk([], 3)).toEqual([])
    expect(chunk([1, 2], 5)).toEqual([[1, 2]])
  })
})

describe('lookupAll', () => {
  it('sends nothing for an empty list', async () => {
    const sizes = fakeServer()
    expect(await lookupAll([])).toEqual({ items: [], missing_ids: [] })
    expect(sizes).toEqual([])
  })

  it('splits big lists into several requests and merges the answers', async () => {
    const sizes = fakeServer()
    const ids = Array.from({ length: 2500 }, (_, i) => i + 1)
    const result = await lookupAll(ids)
    expect(sizes).toEqual([1000, 1000, 500])
    expect(result.items.length).toBe(2500)
  })

  it('reports unknown ids', async () => {
    fakeServer()
    expect(await findMissingIds([1, 2_000_000, 3])).toEqual([2_000_000])
  })
})
