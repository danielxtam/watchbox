import { describe, expect, it } from 'vitest'
import { formatDuration, todayLocal } from './display.ts'

describe('formatDuration', () => {
  it('formats hours and minutes', () => {
    expect(formatDuration(142)).toBe('2h 22m')
    expect(formatDuration(180)).toBe('3h')
    expect(formatDuration(81)).toBe('1h 21m')
    expect(formatDuration(45)).toBe('45m')
  })
  it('handles unknown', () => {
    expect(formatDuration(null)).toBe('Unknown length')
  })
})

describe('todayLocal', () => {
  it('pads month and day using local time', () => {
    expect(todayLocal(new Date(2026, 0, 5, 23, 59))).toBe('2026-01-05')
    expect(todayLocal(new Date(2026, 11, 31, 0, 0))).toBe('2026-12-31')
  })
})
