import { describe, expect, it } from 'vitest'
import type { Viewing } from './format.ts'
import { percent, summarizeViewings } from './stats.ts'

const viewings = new Map<number, Viewing>([
  [1, { mediaId: 1, watchedOn: '2026-01-01', rating: 8 }],
  [2, { mediaId: 2, watchedOn: '2026-01-02', rating: 5 }],
  [3, { mediaId: 3, watchedOn: '2026-01-03', rating: null }],
])

describe('percent', () => {
  it('scales to the largest value', () => {
    expect(percent(5, 10)).toBe(50)
    expect(percent(10, 10)).toBe(100)
    expect(percent(1, 3)).toBe(33)
  })
  it('never divides by zero', () => {
    expect(percent(0, 0)).toBe(0)
    expect(percent(5, 0)).toBe(0)
  })
})

describe('summarizeViewings', () => {
  it('counts watched movies and averages only the rated ones', () => {
    expect(summarizeViewings([1, 2, 3, 99], viewings)).toEqual({ watched: 3, averageRating: 6.5 })
  })
  it('rounds to one decimal', () => {
    const v = new Map<number, Viewing>([
      [1, { mediaId: 1, watchedOn: '2026-01-01', rating: 7 }],
      [2, { mediaId: 2, watchedOn: '2026-01-01', rating: 7 }],
      [3, { mediaId: 3, watchedOn: '2026-01-01', rating: 8 }],
    ])
    expect(summarizeViewings([1, 2, 3], v).averageRating).toBe(7.3)
  })
  it('has no average when nothing is rated or watched', () => {
    expect(summarizeViewings([3], viewings)).toEqual({ watched: 1, averageRating: null })
    expect(summarizeViewings([99], viewings)).toEqual({ watched: 0, averageRating: null })
    expect(summarizeViewings([], viewings)).toEqual({ watched: 0, averageRating: null })
  })
})