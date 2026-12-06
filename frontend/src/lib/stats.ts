/** Small calculations used by the Stats page. */

import type { Viewing } from './format.ts'

/** Bar width as a whole percentage of the largest value. */
export function percent(count: number, max: number): number {
  return max <= 0 ? 0 : Math.round((count / max) * 100)
}

/**
 * How much of a group of movies the user has watched, and how they rated it.
 * Ratings are the user's own, so this is computed in the browser.
 */
export function summarizeViewings(
  ids: number[],
  viewings: Map<number, Viewing>,
): { watched: number; averageRating: number | null } {
  let watched = 0
  let ratingTotal = 0
  let ratingCount = 0
  for (const id of ids) {
    const viewing = viewings.get(id)
    if (!viewing) continue
    watched++
    if (viewing.rating !== null) {
      ratingTotal += viewing.rating
      ratingCount++
    }
  }
  const averageRating = ratingCount === 0 ? null : Math.round((ratingTotal / ratingCount) * 10) / 10
  return { watched, averageRating }
}