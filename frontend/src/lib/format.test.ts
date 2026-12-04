import { describe, expect, it } from 'vitest'
import { CURRENT_VERSION, LIMITS, emptyData, exportFilename, parseImport, serialize } from './format.ts'
import type { WatchboxData } from './format.ts'

const sample: WatchboxData = {
  lists: [
    { id: 'a1', name: 'Christmas', mediaIds: [37, 38, 39] },
    { id: 'b2', name: 'Someday', mediaIds: [] },
  ],
  viewings: [
    { mediaId: 37, watchedOn: '2026-12-01', rating: 9 },
    { mediaId: 38, watchedOn: '2026-12-02', rating: null },
  ],
}

function file(overrides: Record<string, unknown>): string {
  return JSON.stringify({ format: 'watchbox', version: 1, lists: [], viewings: [], ...overrides })
}

function errorOf(text: string): string {
  const result = parseImport(text)
  if (result.ok) throw new Error('expected the import to fail')
  return result.error
}

describe('round trip', () => {
  it('exports and re-imports the same data', () => {
    const result = parseImport(serialize(sample))
    expect(result).toEqual({ ok: true, data: sample })
  })

  it('round-trips empty data', () => {
    expect(parseImport(serialize(emptyData()))).toEqual({ ok: true, data: emptyData() })
  })

  it('writes the header fields', () => {
    const written = JSON.parse(serialize(sample, new Date('2026-12-03T10:00:00Z')))
    expect(written.format).toBe('watchbox')
    expect(written.version).toBe(CURRENT_VERSION)
    expect(written.exportedAt).toBe('2026-12-03T10:00:00.000Z')
  })

  it('names the file after the date', () => {
    expect(exportFilename(new Date('2026-12-03T10:00:00Z'))).toBe('watchbox-2026-12-03.json')
  })
})

describe('rejects bad files', () => {
  it('not JSON', () => expect(errorOf('hello')).toBe('This file is not valid JSON.'))
  it('wrong format marker', () => expect(errorOf('{"format":"other","version":1}')).toBe('This is not a WatchBox file.'))
  it('a plain array', () => expect(errorOf('[]')).toBe('This is not a WatchBox file.'))
  it('missing version', () => expect(errorOf('{"format":"watchbox"}')).toMatch(/version/))
  it('version zero', () => expect(errorOf(file({ version: 0 }))).toMatch(/version/))
  it('newer version than supported', () => expect(errorOf(file({ version: 2 }))).toMatch(/version 2/))
  it('lists not an array', () => expect(errorOf(file({ lists: {} }))).toBe('"lists" must be an array.'))

  it('list with a blank name', () => {
    expect(errorOf(file({ lists: [{ id: 'x', name: '   ', mediaIds: [] }] }))).toMatch(/lists\[0\]\.name/)
  })
  it('list with an over-long name', () => {
    const name = 'x'.repeat(LIMITS.nameLength + 1)
    expect(errorOf(file({ lists: [{ id: 'x', name, mediaIds: [] }] }))).toMatch(/lists\[0\]\.name/)
  })
  it('duplicate list ids', () => {
    const lists = [{ id: 'x', name: 'A', mediaIds: [] }, { id: 'x', name: 'B', mediaIds: [] }]
    expect(errorOf(file({ lists }))).toMatch(/lists\[1\]\.id/)
  })
  it('non-numeric media id, with its position in the message', () => {
    expect(errorOf(file({ lists: [{ id: 'x', name: 'A', mediaIds: [1, 'two'] }] }))).toMatch(/mediaIds\[1\]/)
  })
  it('zero, negative and fractional media ids', () => {
    for (const bad of [0, -3, 1.5]) {
      expect(errorOf(file({ lists: [{ id: 'x', name: 'A', mediaIds: [bad] }] }))).toMatch(/mediaIds\[0\]/)
    }
  })
  it('too many lists', () => {
    const lists = Array.from({ length: LIMITS.lists + 1 }, (_, i) => ({ id: `id${i}`, name: 'L', mediaIds: [] }))
    expect(errorOf(file({ lists }))).toMatch(/Too many lists/)
  })
  it('too many movies in one list', () => {
    const mediaIds = Array.from({ length: LIMITS.itemsPerList + 1 }, (_, i) => i + 1)
    expect(errorOf(file({ lists: [{ id: 'x', name: 'A', mediaIds }] }))).toMatch(/too many movies/)
  })

  it('impossible dates', () => {
    for (const watchedOn of ['2026-02-31', '2026-13-01', '12/01/2026', 'yesterday', 20261201]) {
      expect(errorOf(file({ viewings: [{ mediaId: 1, watchedOn, rating: null }] }))).toMatch(/watchedOn/)
    }
  })
  it('ratings outside 1-10 or not whole numbers', () => {
    for (const rating of [0, 11, 7.5, '8']) {
      expect(errorOf(file({ viewings: [{ mediaId: 1, watchedOn: '2026-01-01', rating }] }))).toMatch(/rating/)
    }
  })
  it('the same movie viewed twice', () => {
    const viewings = [
      { mediaId: 1, watchedOn: '2026-01-01', rating: null },
      { mediaId: 1, watchedOn: '2026-01-02', rating: 5 },
    ]
    expect(errorOf(file({ viewings }))).toMatch(/appears more than once/)
  })
})

describe('accepts and cleans good files', () => {
  it('treats a missing rating as null', () => {
    const result = parseImport(file({ viewings: [{ mediaId: 5, watchedOn: '2026-01-01' }] }))
    expect(result).toEqual({ ok: true, data: { lists: [], viewings: [{ mediaId: 5, watchedOn: '2026-01-01', rating: null }] } })
  })
  it('accepts a leap day and rejects a non-leap one', () => {
    const ok = parseImport(file({ viewings: [{ mediaId: 1, watchedOn: '2028-02-29', rating: 1 }] }))
    expect(ok.ok).toBe(true)
    expect(errorOf(file({ viewings: [{ mediaId: 1, watchedOn: '2027-02-29', rating: 1 }] }))).toMatch(/watchedOn/)
  })
  it('trims names and removes duplicate ids within a list', () => {
    const result = parseImport(file({ lists: [{ id: 'x', name: '  Horror  ', mediaIds: [3, 4, 3] }] }))
    expect(result).toEqual({ ok: true, data: { lists: [{ id: 'x', name: 'Horror', mediaIds: [3, 4] }], viewings: [] } })
  })
  it('ignores unknown fields instead of keeping them', () => {
    const result = parseImport(file({ hacked: true, lists: [{ id: 'x', name: 'A', mediaIds: [], evil: '<script>' }] }))
    expect(result).toEqual({ ok: true, data: { lists: [{ id: 'x', name: 'A', mediaIds: [] }], viewings: [] } })
  })
})
