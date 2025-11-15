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
