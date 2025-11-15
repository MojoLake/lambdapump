# GoboBarrel Frontend

Stage 1 introduces a minimal Next.js 16 shell so we can iterate on the simulation UI without carrying extra boilerplate.

## Requirements

- Node.js 20 LTS (`.nvmrc` pins 20.18.0)
- npm 10+

Use `nvm use` (or your preferred version manager) inside `frontend/` to match the expected Node version before installing dependencies.

## Setup

```bash
npm install
npm run dev
```

Visit http://localhost:3000 to load the placeholder landing page. The Get Started action simply logs to the browser console for now, proving client interactions work end-to-end.

## Scripts

- `npm run dev` – start the Next.js dev server
- `npm run build` – create a production build
- `npm run lint` – run ESLint with the project rules
- `npm run typecheck` – run `tsc --noEmit`
- `npm run test` – execute Vitest in run mode (currently no suites)
- `npm run api:schema` – export the FastAPI OpenAPI document via `uv run` (writes `types/openapi.json`)
- `npm run api:types` – regenerate the schema and TypeScript client types (`types/api-schema.ts`)

## Project Structure

```
frontend/
├── app/             # Next.js app router entries
├── components/      # Reusable UI primitives (e.g., Button)
├── lib/             # Future shared utilities
├── styles/          # Global styles + design tokens
├── types/           # Shared TypeScript interfaces
└── planning/        # Stage plans (source of this scaffold)
```

Use `components/Button.tsx` for new CTAs and follow the conventions in `styles/globals.css` when adding design tokens or layout primitives.

## Backend API typing

The frontend consumes the FastAPI schema directly so request/response shapes stay in sync:

1. Install the backend dependencies via `uv sync` (from `backend/`) so FastAPI is available.
2. Run `npm run api:types` inside `frontend/` any time backend schemas change. This command exports `/openapi.json` and regenerates `types/api-schema.ts`.
3. Use the helpers in `lib/apiClient.ts` for typed calls. `fetchHealth` powers the landing page badge and `fetchDecision24Plan` wraps `/decision24`.

Configure the backend origin with `NEXT_PUBLIC_API_BASE_URL` (defaults to `http://localhost:8000`). The landing page gracefully degrades if the backend is offline.
