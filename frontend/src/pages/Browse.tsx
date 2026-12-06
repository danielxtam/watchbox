import { useEffect, useMemo, useState } from 'react'
import type { ChangeEvent } from 'react'
import { listGenres, searchMedia } from '../lib/api.ts'
import type { Genre, MediaPage, SearchParams } from '../lib/api.ts'
import { formatDuration } from '../lib/display.ts'
import type { Watchbox } from '../hooks/useWatchbox.ts'

const PAGE_SIZE = 20

type SortField = NonNullable<SearchParams['sort']>

const SORT_OPTIONS: { value: SortField; label: string }[] = [
  { value: 'title', label: 'Title' },
  { value: 'release_year', label: 'Release year' },
  { value: 'duration', label: 'Runtime' },
]

// What the latest finished request was for, so we can tell when a newer one is still loading.
interface Finished {
  query: SearchParams
  page: MediaPage | null
  error: string | null
}

export default function Browse({
  wb,
  onOpenMovie,
}: {
  wb: Watchbox
  onOpenMovie: (mediaId: number) => void
}) {
  const { data, dispatch, viewings } = wb

  const [text, setText] = useState('')
  const [search, setSearch] = useState('') // `text`, but only after the user pauses typing
  const [genre, setGenre] = useState('')
  const [sort, setSort] = useState<SortField>('title')
  const [order, setOrder] = useState<'asc' | 'desc'>('asc')
  const [pageNumber, setPageNumber] = useState(0)

  const [genres, setGenres] = useState<Genre[]>([])
  const [finished, setFinished] = useState<Finished | null>(null)

  // Wait 300 ms after the last keystroke before searching.
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(text.trim())
      setPageNumber(0)
    }, 300)
    return () => clearTimeout(timer)
  }, [text])

  // Load the genre dropdown once.
  useEffect(() => {
    const controller = new AbortController()
    listGenres(controller.signal)
      .then(setGenres)
      .catch(() => {}) // the dropdown just stays empty; the search itself shows errors
    return () => controller.abort()
  }, [])

  // A new object only when something about the search actually changed.
  const query = useMemo<SearchParams>(
    () => ({
      search,
      genre: genre ? [genre] : undefined,
      sort,
      order,
      limit: PAGE_SIZE,
      offset: pageNumber * PAGE_SIZE,
    }),
    [search, genre, sort, order, pageNumber],
  )

  // Run the search. The cleanup cancels the previous request if a newer one starts,
  // so a slow old response can never overwrite a newer one.
  useEffect(() => {
    const controller = new AbortController()
    searchMedia(query, controller.signal)
      .then((page) => setFinished({ query, page, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        const message = error instanceof Error ? error.message : 'Something went wrong'
        setFinished({ query, page: null, error: message })
      })
    return () => controller.abort()
  }, [query])

  const loading = finished?.query !== query
  const page = finished?.page ?? null
  const first = page && page.total > 0 ? page.offset + 1 : 0
  const last = page ? page.offset + page.items.length : 0

  function onSort(e: ChangeEvent<HTMLSelectElement>) {
    setSort(e.target.value as SortField) // the <option> values above are the only possibilities
    setPageNumber(0)
  }

  function onGenre(e: ChangeEvent<HTMLSelectElement>) {
    setGenre(e.target.value)
    setPageNumber(0)
  }

  function onAddToList(e: ChangeEvent<HTMLSelectElement>, mediaId: number) {
    if (e.target.value) dispatch({ type: 'addToList', listId: e.target.value, mediaId })
  }

  return (
    <section>
      <div className="flex flex-wrap gap-3">
        <input
          type="search"
          value={text}
          onChange={(e: ChangeEvent<HTMLInputElement>) => setText(e.target.value)}
          placeholder="Search titles…"
          aria-label="Search titles"
          className="min-w-48 flex-1 rounded-md border border-gray-300 px-3 py-2"
        />
        <select
          value={genre}
          onChange={onGenre}
          aria-label="Genre"
          className="rounded-md border border-gray-300 px-3 py-2"
        >
          <option value="">All genres</option>
          {genres.map((g) => (
            <option key={g.genre_id} value={g.genre_name}>
              {g.genre_name} ({g.media_count})
            </option>
          ))}
        </select>
        <select
          value={sort}
          onChange={onSort}
          aria-label="Sort by"
          className="rounded-md border border-gray-300 px-3 py-2"
        >
          {SORT_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>
              Sort: {o.label}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => {
            setOrder(order === 'asc' ? 'desc' : 'asc')
            setPageNumber(0)
          }}
          className="rounded-md border border-gray-300 px-3 py-2 hover:bg-gray-100"
        >
          {order === 'asc' ? '↑ Ascending' : '↓ Descending'}
        </button>
      </div>

      {finished?.error && (
        <p role="alert" className="mt-4 rounded-md bg-red-50 p-3 text-red-700">
          Couldn’t load movies: {finished.error}. Is the backend running?
        </p>
      )}

      {page && (
        <>
          <p className="mt-4 text-sm text-gray-500">
            {page.total === 0 ? 'No movies match.' : `Showing ${first}–${last} of ${page.total}`}
            {loading && ' · Updating…'}
          </p>

          <ul className={`mt-2 space-y-3 ${loading ? 'opacity-60' : ''}`}>
            {page.items.map((movie) => {
              const viewing = viewings.get(movie.media_id)
              return (
                <li
                  key={movie.media_id}
                  className="flex items-start justify-between gap-4 rounded-lg border border-gray-200 bg-white p-4"
                >
                  <div>
                    <h3 className="font-semibold">
                      <button
                        type="button"
                        onClick={() => onOpenMovie(movie.media_id)}
                        className="text-left hover:text-indigo-600 hover:underline"
                      >
                        {movie.title}
                      </button>{' '}
                      <span className="font-normal text-gray-500">({movie.release_year})</span>
                    </h3>
                    <p className="text-sm text-gray-500">
                      {formatDuration(movie.duration_minutes)} · {movie.genres.join(', ')}
                    </p>
                    {viewing && (
                      <span className="mt-1 inline-block rounded bg-green-100 px-2 py-0.5 text-xs text-green-800">
                        Watched{viewing.rating !== null && ` · ${viewing.rating}/10`}
                      </span>
                    )}
                  </div>

                  {data.lists.length === 0 ? (
                    <span className="text-sm text-gray-400">Create a list first</span>
                  ) : (
                    <select
                      value=""
                      onChange={(e: ChangeEvent<HTMLSelectElement>) => onAddToList(e, movie.media_id)}
                      aria-label={`Add ${movie.title} to a list`}
                      className="rounded-md border border-gray-300 px-2 py-1 text-sm"
                    >
                      <option value="">Add to list…</option>
                      {data.lists.map((list) => {
                        const already = list.mediaIds.includes(movie.media_id)
                        return (
                          <option key={list.id} value={list.id} disabled={already}>
                            {already ? '✓ ' : ''}
                            {list.name}
                          </option>
                        )
                      })}
                    </select>
                  )}
                </li>
              )
            })}
          </ul>

          <div className="mt-4 flex items-center justify-between">
            <button
              type="button"
              disabled={page.offset === 0}
              onClick={() => setPageNumber(pageNumber - 1)}
              className="rounded-md border border-gray-300 px-3 py-1.5 enabled:hover:bg-gray-100 disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={page.offset + page.items.length >= page.total}
              onClick={() => setPageNumber(pageNumber + 1)}
              className="rounded-md border border-gray-300 px-3 py-1.5 enabled:hover:bg-gray-100 disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </>
      )}

      {!page && !finished?.error && <p className="mt-4 text-gray-500">Loading…</p>}
    </section>
  )
}
