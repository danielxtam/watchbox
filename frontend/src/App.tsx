import { useRef, useState } from 'react'
import type { ChangeEvent } from 'react'
import { useWatchbox } from './hooks/useWatchbox.ts'
import { findMissingIds } from './lib/catalog.ts'
import { collectMediaIds } from './lib/state.ts'
import { downloadExport, readImportFile } from './lib/storage.ts'
import MovieDialog from './components/MovieDialog.tsx'
import Browse from './pages/Browse.tsx'
import Lists from './pages/Lists.tsx'
import StatsPage from './pages/Stats.tsx'

type Tab = 'browse' | 'lists' | 'stats'
interface Notice {
  kind: 'success' | 'error'
  text: string
}

const TABS: { id: Tab; label: string }[] = [
  { id: 'browse', label: 'Browse' },
  { id: 'lists', label: 'My lists' },
  { id: 'stats', label: 'Stats' },
]

export default function App() {
  const wb = useWatchbox()
  const [tab, setTab] = useState<Tab>('browse')
  const [notice, setNotice] = useState<Notice | null>(null)
  const [openMovieId, setOpenMovieId] = useState<number | null>(null)
  const fileInput = useRef<HTMLInputElement>(null)

  async function onImport(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0]
    e.target.value = '' // so picking the same file again still triggers onChange
    if (!file) return

    const result = await readImportFile(file)
    if (!result.ok) {
      setNotice({ kind: 'error', text: `Import failed: ${result.error}` })
      return
    }

    const hasData = wb.data.lists.length > 0 || wb.data.viewings.length > 0
    if (
      hasData &&
      !window.confirm('Importing replaces your current lists and watch history. Export first if you want a backup. Continue?')
    ) {
      return
    }
    wb.dispatch({ type: 'replaceAll', data: result.data })

    // Tell the user about movies the server doesn't know (e.g. a file from a newer catalog).
    try {
      const missing = await findMissingIds(collectMediaIds(result.data))
      setNotice(
        missing.length === 0
          ? { kind: 'success', text: 'Import complete.' }
          : {
              kind: 'error',
              text: `Imported, but ${missing.length} movie${missing.length === 1 ? ' isn’t' : 's aren’t'} in the catalog (IDs: ${missing.join(', ')}).`,
            },
      )
    } catch {
      setNotice({ kind: 'success', text: 'Imported. (Couldn’t check the catalog. Is the backend running?)' })
    }
  }

  return (
    <div className="mx-auto max-w-3xl p-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-indigo-600">WatchBox</h1>
        <div className="flex gap-2 text-sm">
          <button
            type="button"
            onClick={() => fileInput.current?.click()}
            className="rounded-md border border-gray-300 px-3 py-1.5 hover:bg-gray-100"
          >
            Import
          </button>
          <button
            type="button"
            onClick={() => downloadExport(wb.data)}
            className="rounded-md border border-gray-300 px-3 py-1.5 hover:bg-gray-100"
          >
            Export
          </button>
          <input ref={fileInput} type="file" accept="application/json,.json" onChange={onImport} className="hidden" />
        </div>
      </header>

      {wb.saveFailed && (
        <p role="alert" className="mt-4 rounded-md bg-amber-50 p-3 text-amber-800">
          Your browser blocked automatic saving. Use Export to keep your changes.
        </p>
      )}

      {notice && (
        <p
          role="status"
          className={`mt-4 flex items-start justify-between gap-3 rounded-md p-3 ${
            notice.kind === 'success' ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-700'
          }`}
        >
          <span>{notice.text}</span>
          <button type="button" onClick={() => setNotice(null)} aria-label="Dismiss">
            ✕
          </button>
        </p>
      )}

      <nav className="mt-6 flex gap-1 border-b border-gray-200">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            onClick={() => setTab(t.id)}
            className={`-mb-px border-b-2 px-4 py-2 ${
              tab === t.id
                ? 'border-indigo-600 font-medium text-indigo-600'
                : 'border-transparent text-gray-500 hover:text-gray-800'
            }`}
          >
            {t.label}
          </button>
        ))}
      </nav>

      {/* All three pages stay mounted and the inactive ones are hidden, so
          Browse keeps its search and filters when you switch tabs. */}
      <main className="mt-6">
        <div className={tab === 'browse' ? '' : 'hidden'}>
          <Browse wb={wb} onOpenMovie={setOpenMovieId} />
        </div>
        <div className={tab === 'lists' ? '' : 'hidden'}>
          <Lists wb={wb} onOpenMovie={setOpenMovieId} />
        </div>
        <div className={tab === 'stats' ? '' : 'hidden'}>
          <StatsPage wb={wb} />
        </div>
      </main>

      {openMovieId !== null && (
        <MovieDialog key={openMovieId} mediaId={openMovieId} onClose={() => setOpenMovieId(null)} />
      )}

      <footer className="mt-10 border-t border-gray-200 pt-4 text-xs text-gray-500">
        This product uses the TMDB API but is not endorsed or certified by TMDB.
      </footer>
    </div>
  )
}
