/** Helpers for asking the server about many movie IDs at once. */

import { lookupMedia } from './api.ts'
import type { LookupResult } from './api.ts'

const LOOKUP_LIMIT = 1000 // the API rejects more than this per request

export function chunk<T>(items: T[], size: number): T[][] {
  const parts: T[][] = []
  for (let i = 0; i < items.length; i += size) parts.push(items.slice(i, i + size))
  return parts
}

/** Resolve any number of IDs, splitting into several requests if needed. */
export async function lookupAll(ids: number[], signal?: AbortSignal): Promise<LookupResult> {
  const result: LookupResult = { items: [], missing_ids: [] }
  for (const part of chunk(ids, LOOKUP_LIMIT)) {
    const response = await lookupMedia(part, signal)
    result.items.push(...response.items)
    result.missing_ids.push(...response.missing_ids)
  }
  return result
}

export async function findMissingIds(ids: number[]): Promise<number[]> {
  return (await lookupAll(ids)).missing_ids
}
