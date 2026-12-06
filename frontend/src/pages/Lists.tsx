import { useEffect, useState } from 'react'
import type { ChangeEvent, FormEvent } from 'react'
import type { MediaSummary } from '../lib/api.ts'
import { lookupAll } from '../lib/catalog.ts'
import { formatDuration, todayLocal } from '../lib/display.ts'
import { newListId } from '../lib/format.ts'
import type { WatchList } from '../lib/format.ts'
import { collectMediaIds } from '../lib/state.ts'
import type { Watchbox } from '../hooks/useWatchbox.ts'

interface Loaded {
  key: string
  byId: Record<number, MediaSummary>
}

export default function Lists({
  wb,
  onOpenMovie,
}: {
  wb: Watchbox
  onOpenMovie: (mediaId: number) => void
}) {
  const { data, dispatch, viewings } = wb
  const [newName, setNewName] = useState('')
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [lookupFailed, setLookupFailed] = useState(false)

  // The file stores only IDs, so ask the server for the titles. `key` changes
  // only when the set of movies changes, which is when we need to ask again.
  const key = collectMediaIds(data).join(',')

  useEffect(() => {
    if (!key) return
    const ids = key.split(',').map(Number)
    const controller = new AbortController()
    lookupAll(ids, controller.signal)
      .then((result) => {
        const byId: Record<number, MediaSummary> = {}
        for (const item of result.items) byId[item.media_id] = item
        setLoaded({ key, byId })
        setLookupFailed(false)
      })
      .catch(() => {
        if (!controller.signal.aborted) setLookupFailed(true)
      })
    return () => controller.abort()
  }, [key])

  const titlesLoading = key !== '' && loaded?.key !== key && !lookupFailed
  const byId = loaded?.byId ?? {}

  function onCreate(e: FormEvent) {
    e.preventDefault()
    dispatch({ type: 'createList', id: newListId(), name: newName })
    setNewName('')
  }

  return (
    <section>
      <form onSubmit={onCreate} className="flex gap-3">
        <input
          value={newName}
          onChange={(e: ChangeEvent<HTMLInputElement>) => setNewName(e.target.value)}
          placeholder="New list name…"
          aria-label="New list name"
          maxLength={100}
          className="flex-1 rounded-md border border-gray-300 px-3 py-2"
        />
        <button
          type="submit"
          disabled={newName.trim() === ''}
          className="rounded-md bg-indigo-600 px-4 py-2 text-white enabled:hover:bg-indigo-700 disabled:opacity-40"
        >
          Create list
        </button>
      </form>

      {lookupFailed && (
        <p role="alert" className="mt-4 rounded-md bg-red-50 p-3 text-red-700">
          Couldn’t load movie titles. Is the backend running?
        </p>
      )}

      {data.lists.length === 0 && (
        <p className="mt-6 text-gray-500">
          No lists yet. Create one above, or import a file from the header.
        </p>
      )}

      <div className="mt-6 space-y-6">
        {data.lists.map((list) => (
          <ListCard
            key={list.id}
            list={list}
            byId={byId}
            titlesLoading={titlesLoading}
            dispatch={dispatch}
            viewings={viewings}
            onOpenMovie={onOpenMovie}
          />
        ))}
      </div>
    </section>
  )
}

function ListCard({
  list,
  byId,
  titlesLoading,
  dispatch,
  viewings,
  onOpenMovie,
}: {
  list: WatchList
  byId: Record<number, MediaSummary>
  titlesLoading: boolean
  dispatch: Watchbox['dispatch']
  viewings: Watchbox['viewings']
  onOpenMovie: (mediaId: number) => void
}) {
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(list.name)

  function onRename(e: FormEvent) {
    e.preventDefault()
    dispatch({ type: 'renameList', id: list.id, name: draft })
    setEditing(false)
  }

  function onRating(e: ChangeEvent<HTMLSelectElement>, mediaId: number) {
    const rating = e.target.value === '' ? null : Number(e.target.value)
    dispatch({ type: 'setRating', mediaId, rating, watchedOn: todayLocal() })
  }

  function onWatched(e: ChangeEvent<HTMLInputElement>, mediaId: number) {
    dispatch(
      e.target.checked
        ? { type: 'markWatched', mediaId, watchedOn: todayLocal() }
        : { type: 'unwatch', mediaId },
    )
  }

  return (
    <article className="rounded-lg border border-gray-200 bg-white p-4">
      <header className="flex items-center justify-between gap-3">
        {editing ? (
          <form onSubmit={onRename} className="flex flex-1 gap-2">
            <input
              value={draft}
              onChange={(e: ChangeEvent<HTMLInputElement>) => setDraft(e.target.value)}
              aria-label="List name"
              maxLength={100}
              className="flex-1 rounded-md border border-gray-300 px-2 py-1"
            />
            <button type="submit" className="rounded-md bg-indigo-600 px-3 py-1 text-white">
              Save
            </button>
            <button
              type="button"
              onClick={() => {
                setDraft(list.name)
                setEditing(false)
              }}
              className="rounded-md border border-gray-300 px-3 py-1"
            >
              Cancel
            </button>
          </form>
        ) : (
          <>
            <h2 className="text-lg font-semibold">
              {list.name} <span className="text-sm font-normal text-gray-500">({list.mediaIds.length})</span>
            </h2>
            <div className="flex gap-2 text-sm">
              <button
                type="button"
                onClick={() => setEditing(true)}
                className="rounded-md border border-gray-300 px-2 py-1 hover:bg-gray-100"
              >
                Rename
              </button>
              <button
                type="button"
                onClick={() => {
                  if (window.confirm(`Delete “${list.name}”? This can’t be undone.`)) {
                    dispatch({ type: 'deleteList', id: list.id })
                  }
                }}
                className="rounded-md border border-red-300 px-2 py-1 text-red-700 hover:bg-red-50"
              >
                Delete
              </button>
            </div>
          </>
        )}
      </header>

      {list.mediaIds.length === 0 ? (
        <p className="mt-3 text-sm text-gray-500">Empty. Add movies from the Browse tab.</p>
      ) : (
        <ul className="mt-3 divide-y divide-gray-100">
          {list.mediaIds.map((mediaId) => {
            const movie = byId[mediaId]
            const viewing = viewings.get(mediaId)
            return (
              <li key={mediaId} className="flex flex-wrap items-center justify-between gap-3 py-2">
                <div>
                  {movie ? (
                    <>
                      <button
                        type="button"
                        onClick={() => onOpenMovie(mediaId)}
                        className="font-medium hover:text-indigo-600 hover:underline"
                      >
                        {movie.title}
                      </button>{' '}
                      <span className="text-sm text-gray-500">
                        ({movie.release_year}) · {formatDuration(movie.duration_minutes)}
                      </span>
                    </>
                  ) : (
                    <span className="text-gray-500">
                      {titlesLoading ? 'Loading…' : `Unknown movie (ID ${mediaId})`}
                    </span>
                  )}
                </div>
                <div className="flex items-center gap-3 text-sm">
                  <label className="flex items-center gap-1">
                    <input
                      type="checkbox"
                      checked={viewing !== undefined}
                      onChange={(e: ChangeEvent<HTMLInputElement>) => onWatched(e, mediaId)}
                    />
                    Watched
                  </label>
                  <select
                    value={viewing?.rating ?? ''}
                    onChange={(e: ChangeEvent<HTMLSelectElement>) => onRating(e, mediaId)}
                    aria-label="Rating"
                    className="rounded-md border border-gray-300 px-1 py-0.5"
                  >
                    <option value="">No rating</option>
                    {Array.from({ length: 10 }, (_, i) => i + 1).map((n) => (
                      <option key={n} value={n}>
                        {n}/10
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => dispatch({ type: 'removeFromList', listId: list.id, mediaId })}
                    className="text-gray-400 hover:text-red-600"
                    aria-label="Remove from list"
                  >
                    ✕
                  </button>
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </article>
  )
}
