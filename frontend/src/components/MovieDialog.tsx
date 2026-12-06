import { useEffect, useRef, useState } from 'react'
import type { MouseEvent } from 'react'
import { getMedia } from '../lib/api.ts'
import type { MediaDetail } from '../lib/api.ts'
import { formatDuration } from '../lib/display.ts'

interface Loaded {
  mediaId: number
  movie: MediaDetail | null
  error: string | null
}

/** A pop-up with one movie's details and cast. Uses the browser's built-in <dialog>. */
export default function MovieDialog({ mediaId, onClose }: { mediaId: number; onClose: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [loaded, setLoaded] = useState<Loaded | null>(null)

  // showModal() gives us the dimmed backdrop, focus handling, and Esc-to-close for free.
  useEffect(() => {
    dialog.current?.showModal()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    getMedia(mediaId, controller.signal)
      .then((movie) => setLoaded({ mediaId, movie, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        const message = error instanceof Error ? error.message : 'Something went wrong'
        setLoaded({ mediaId, movie: null, error: message })
      })
    return () => controller.abort()
  }, [mediaId])

  const current = loaded?.mediaId === mediaId ? loaded : null

  return (
    <dialog
      ref={dialog}
      onClose={onClose} // fires for Esc, the Close button, and backdrop clicks
      onClick={(e: MouseEvent<HTMLDialogElement>) => {
        // A click on the dimmed backdrop lands on the <dialog> element itself.
        if (e.target === e.currentTarget) dialog.current?.close()
      }}
      className="m-auto w-full max-w-lg rounded-lg p-0 shadow-xl backdrop:bg-black/40"
    >
      <div className="p-6">
        {!current && <p className="text-gray-500">Loading…</p>}

        {current?.error && (
          <p role="alert" className="text-red-700">
            Couldn’t load this movie: {current.error}
          </p>
        )}

        {current?.movie && (
          <>
            <h2 className="text-xl font-bold">
              {current.movie.title}{' '}
              <span className="font-normal text-gray-500">({current.movie.release_year})</span>
            </h2>
            <p className="mt-1 text-sm text-gray-500">{formatDuration(current.movie.duration_minutes)}</p>

            <div className="mt-3 flex flex-wrap gap-2">
              {current.movie.genres.map((genre) => (
                <span key={genre} className="rounded-full bg-indigo-50 px-3 py-0.5 text-sm text-indigo-700">
                  {genre}
                </span>
              ))}
            </div>

            <h3 className="mt-5 font-semibold">Cast</h3>
            <ul className="mt-1 list-inside list-disc text-gray-700">
              {current.movie.cast.map((actor) => (
                <li key={actor.actor_id}>{actor.actor_name}</li>
              ))}
            </ul>
          </>
        )}

        <div className="mt-6 text-right">
          <button
            type="button"
            onClick={() => dialog.current?.close()}
            className="rounded-md border border-gray-300 px-4 py-1.5 hover:bg-gray-100"
          >
            Close
          </button>
        </div>
      </div>
    </dialog>
  )
}
