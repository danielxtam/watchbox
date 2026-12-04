/** Typed client for the FastAPI backend. In dev, Vite proxies /api to it. */

const BASE = '/api'

export interface MediaSummary {
  media_id: number
  title: string
  release_year: number
  duration_minutes: number | null
  genres: string[]
}

export interface ActorRef {
  actor_id: number
  actor_name: string
}

export interface MediaDetail extends MediaSummary {
  cast: ActorRef[]
}

export interface MediaPage {
  items: MediaSummary[]
  total: number
  limit: number
  offset: number
}

export interface Genre {
  genre_id: number
  genre_name: string
  media_count: number
}

export interface LookupResult {
  items: MediaSummary[]
  missing_ids: number[]
}

export interface Stats {
  media_count: number
  missing_ids: number[]
  total_runtime_minutes: number
  average_runtime_minutes: number | null
  unknown_runtime_count: number
  average_release_year: number | null
  longest: MediaSummary | null
  shortest: MediaSummary | null
  genres: { genre: string; count: number }[]
  top_actors: (ActorRef & { count: number })[]
  decades: { decade: number; count: number }[]
}

export interface SearchParams {
  search?: string
  genre?: string[]
  actor?: string
  yearMin?: number
  yearMax?: number
  maxRuntime?: number
  sort?: 'title' | 'release_year' | 'duration'
  order?: 'asc' | 'desc'
  limit?: number
  offset?: number
}

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(BASE + path, init)
  if (!response.ok) {
    let message = `Request failed (${response.status})`
    try {
      const body = await response.json()
      if (typeof body?.detail === 'string') message = body.detail // FastAPI's error shape
    } catch {
      // body wasn't JSON; keep the generic message
    }
    throw new ApiError(response.status, message)
  }
  return (await response.json()) as T
}

function postJson<T>(path: string, body: unknown, signal?: AbortSignal): Promise<T> {
  return request<T>(path, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal,
  })
}

export function buildSearchQuery(p: SearchParams): string {
  const q = new URLSearchParams()
  if (p.search) q.set('search', p.search)
  for (const genre of p.genre ?? []) q.append('genre', genre) // repeated: ?genre=A&genre=B
  if (p.actor) q.set('actor', p.actor)
  if (p.yearMin !== undefined) q.set('year_min', String(p.yearMin))
  if (p.yearMax !== undefined) q.set('year_max', String(p.yearMax))
  if (p.maxRuntime !== undefined) q.set('max_runtime', String(p.maxRuntime))
  if (p.sort) q.set('sort', p.sort)
  if (p.order) q.set('order', p.order)
  if (p.limit !== undefined) q.set('limit', String(p.limit))
  if (p.offset !== undefined) q.set('offset', String(p.offset))
  const text = q.toString()
  return text ? `?${text}` : ''
}

/** Pass an AbortSignal so a newer search can cancel an older, slower one. */
export function searchMedia(params: SearchParams = {}, signal?: AbortSignal): Promise<MediaPage> {
  return request<MediaPage>(`/media${buildSearchQuery(params)}`, { signal })
}

export function getMedia(id: number, signal?: AbortSignal): Promise<MediaDetail> {
  return request<MediaDetail>(`/media/${id}`, { signal })
}

export function lookupMedia(mediaIds: number[], signal?: AbortSignal): Promise<LookupResult> {
  return postJson<LookupResult>('/media/lookup', { media_ids: mediaIds }, signal)
}

export function listGenres(signal?: AbortSignal): Promise<Genre[]> {
  return request<Genre[]>('/genres', { signal })
}

export function getStats(mediaIds: number[], signal?: AbortSignal): Promise<Stats> {
  return postJson<Stats>('/stats', { media_ids: mediaIds }, signal)
}
