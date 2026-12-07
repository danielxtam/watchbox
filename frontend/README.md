# WatchBox frontend

React + TypeScript + Vite + Tailwind CSS. See the [root README](../README.md) for
what the app does and how to run everything together.

## Commands

```bash
npm install        # once
npm run dev        # dev server (proxies /api to the backend on port 8000)
npm test           # unit tests (Vitest)
npm run build      # type-check and build to dist/
npm run lint       # ESLint
```

The dev server expects the backend to be running:
`cd ../backend && uvicorn app.main:app --reload`.

## Structure

```
src/
  App.tsx            header, import/export, tabs, movie dialog
  pages/             Browse, Lists, Stats
  components/        MovieDialog
  hooks/             useWatchbox: loads, updates, and autosaves the user's data
  lib/
    format.ts        the import/export file format: types, validation, serialization
    state.ts         every way the user's data can change, as one pure reducer
    storage.ts       localStorage autosave and file import/export helpers
    api.ts           typed client for the backend
    catalog.ts       looks up many movie IDs at once
    stats.ts         small calculations for the Stats page
    display.ts       formatting helpers
```

Everything in `lib/` is plain TypeScript with no React, and it has tests.
The file format is described in [`../docs/file-format.md`](../docs/file-format.md).

## How data flows

1. `useWatchbox` loads saved lists and watch history from `localStorage` on startup.
2. Pages read that data and send changes as actions to the reducer in `state.ts`.
3. After every change the hook saves it again.
4. Lists store only movie IDs. Pages ask the API for titles and statistics when they need them.
