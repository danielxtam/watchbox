import { useEffect, useMemo, useState } from 'react'
import type { ChangeEvent } from 'react'
import { getStats } from '../lib/api.ts'
import type { Stats } from '../lib/api.ts'
import { formatDuration } from '../lib/display.ts'
import { percent, summarizeViewings } from '../lib/stats.ts'
import type { Watchbox } from '../hooks/useWatchbox.ts'

interface Source {
  id: string
  label: string
  ids: number[]
}

interface Finished {
  key: string
  stats: Stats | null
  error: string | null
}

const WATCHED = 'watched'

export default function StatsPage({ wb }: { wb: Watchbox }) {
  const { data, viewings } = wb
  const [selected, setSelected] = useState(WATCHED)
  const [finished, setFinished] = useState<Finished | null>(null)

  // What the user can ask about: everything watched, or any one list.
  const watchedSource: Source = useMemo(
    () => ({ id: WATCHED, label: 'Everything I’ve watched', ids: data.viewings.map((v) => v.mediaId) }),
    [data.viewings],
  )
  const sources: Source[] = useMemo(
    () => [watchedSource, ...data.lists.map((l) => ({ id: l.id, label: l.name, ids: l.mediaIds }))],
    [watchedSource, data.lists],
  )
  // If the selected list was deleted, fall back to "watched".
  const source = sources.find((s) => s.id === selected) ?? watchedSource

  const key = [...source.ids].sort((a, b) => a - b).join(',')

  useEffect(() => {
    if (!key) return
    const ids = key.split(',').map(Number)
    const controller = new AbortController()
    getStats(ids, controller.signal)
      .then((stats) => setFinished({ key, stats, error: null }))
      .catch((error: unknown) => {
        if (controller.signal.aborted) return
        const message = error instanceof Error ? error.message : 'Something went wrong'
        setFinished({ key, stats: null, error: message })
      })
    return () => controller.abort()
  }, [key])

  const current = finished?.key === key ? finished : null
  const stats = current?.stats ?? null
  const mine = summarizeViewings(source.ids, viewings)

  return (
    <section>
      <label className="flex items-center gap-3">
        <span className="text-sm text-gray-600">Show stats for</span>
        <select
          value={source.id}
          onChange={(e: ChangeEvent<HTMLSelectElement>) => setSelected(e.target.value)}
          className="rounded-md border border-gray-300 px-3 py-2"
        >
          {sources.map((s) => (
            <option key={s.id} value={s.id}>
              {s.label} ({s.ids.length})
            </option>
          ))}
        </select>
      </label>

      {key === '' && (
        <p className="mt-6 text-gray-500">
          Nothing to show yet. Add movies to a list, or mark movies as watched, and the numbers appear here.
        </p>
      )}

      {key !== '' && !current && <p className="mt-6 text-gray-500">Loading…</p>}

      {current?.error && (
        <p role="alert" className="mt-6 rounded-md bg-red-50 p-3 text-red-700">
          Couldn’t load stats: {current.error}. Is the backend running?
        </p>
      )}

      {stats && (
        <div className="mt-6 space-y-8">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
            <Card label="Movies" value={String(stats.media_count)} />
            <Card label="Total runtime" value={formatDuration(stats.total_runtime_minutes)} />
            <Card
              label="Average runtime"
              value={stats.average_runtime_minutes === null ? '—' : formatDuration(Math.round(stats.average_runtime_minutes))}
            />
            <Card
              label="Average release year"
              value={stats.average_release_year === null ? '—' : String(Math.round(stats.average_release_year))}
            />
            <Card label="Watched" value={`${mine.watched} of ${source.ids.length}`} />
            <Card label="Your average rating" value={mine.averageRating === null ? '—' : `${mine.averageRating}/10`} />
          </div>

          {(stats.longest || stats.shortest) && (
            <div className="grid gap-3 sm:grid-cols-2">
              {stats.longest && (
                <Card label="Longest" value={stats.longest.title} sub={formatDuration(stats.longest.duration_minutes)} />
              )}
              {stats.shortest && (
                <Card label="Shortest" value={stats.shortest.title} sub={formatDuration(stats.shortest.duration_minutes)} />
              )}
            </div>
          )}

          <Bars title="Genres" rows={stats.genres.slice(0, 8).map((g) => ({ label: g.genre, count: g.count }))} />
          <Bars title="Decades" rows={stats.decades.map((d) => ({ label: `${d.decade}s`, count: d.count }))} />

          <div>
            <h2 className="font-semibold">Most common actors</h2>
            <ol className="mt-2 list-inside list-decimal text-gray-700">
              {stats.top_actors.slice(0, 5).map((a) => (
                <li key={a.actor_id}>
                  {a.actor_name} <span className="text-gray-500">· {a.count} {a.count === 1 ? 'movie' : 'movies'}</span>
                </li>
              ))}
            </ol>
          </div>

          {stats.missing_ids.length > 0 && (
            <p className="text-sm text-amber-700">
              {stats.missing_ids.length} movie{stats.missing_ids.length === 1 ? ' isn’t' : 's aren’t'} in the
              catalog and {stats.missing_ids.length === 1 ? 'was' : 'were'} left out.
            </p>
          )}
        </div>
      )}
    </section>
  )
}

function Card({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-gray-200 bg-white p-4">
      <p className="text-sm text-gray-500">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
      {sub && <p className="text-sm text-gray-500">{sub}</p>}
    </div>
  )
}

/** A horizontal bar chart made of plain divs: no chart library needed. */
function Bars({ title, rows }: { title: string; rows: { label: string; count: number }[] }) {
  const max = Math.max(0, ...rows.map((r) => r.count))
  return (
    <div>
      <h2 className="font-semibold">{title}</h2>
      <ul className="mt-2 space-y-1.5">
        {rows.map((row) => (
          <li key={row.label} className="flex items-center gap-3 text-sm">
            <span className="w-24 shrink-0 text-gray-600">{row.label}</span>
            <div className="h-4 flex-1 rounded bg-gray-100">
              <div className="h-4 rounded bg-indigo-500" style={{ width: `${percent(row.count, max)}%` }} />
            </div>
            <span className="w-6 text-right text-gray-500">{row.count}</span>
          </li>
        ))}
      </ul>
    </div>
  )
}
