# Stage 1 — Next.js 16 Frontend Scaffold Plan

## 1. Goals

- Stand up a clean, minimal Next.js 16 app using React + TypeScript.
- Keep the scaffold opinionated toward clarity and small surface area.
- Produce an initial template page that proves the stack works end‑to‑end without adding business logic yet.

## 2. Assumptions & Guardrails

- Node.js 20 LTS (Next 16 requirement) installed via Volta or nvm.
- Package manager: `npm` (project standard). Contributors can use other tooling locally but scripts should target `npm`.
- Next.js `app` directory routing with server components by default.
- Use the repo’s existing lint/test expectations: ESLint + Prettier + Vitest (or Jest) if/when needed.
- No API integration in this stage; focus only on shell UI and project hygiene.

## 3. Deliverables

1. Fresh Next.js 16 project inside `frontend/`.
2. TypeScript + ESLint + Prettier configured (accept Next defaults, then align rules with backend style if needed).
3. Base folder layout (`app/`, `components/`, `styles/`, `lib/`, `types/`).
4. Minimal landing page that:
   - Uses `<main>` layout with a simple headline + placeholder copy.
   - Proves CSS module import works.
   - Includes a shared UI primitive (e.g., `Button` component) for future reuse.
5. NPM scripts for dev server, build, lint, type-check, and tests.
6. Documentation snippet in `frontend/README.md` covering setup/run instructions.

## 4. Implementation Steps

### 4.1 Workspace Prep

1. Ensure `frontend/` is empty (aside from planning docs).
2. Verify Node 20+ and `npm` availability (`node -v`, `npm -v`).
3. Add `.nvmrc` or `.node-version` mirroring backend Python versioning style (optional but helpful).

### 4.2 Create the Next.js App

1. Run `npm create next-app@latest frontend-app -- --ts --eslint --tailwind no --src-dir no --app`.
2. Rename/move generated folder contents into `frontend/`.
3. Remove sample assets (fonts, api route, etc.) we don’t need to keep surface area small.

### 4.3 Configure Project Hygiene

1. Update `package.json` metadata (name, scripts, engines, lint-staged if desired).
2. Add `.editorconfig` if missing; align with backend formatting.
3. Configure ESLint rules to stay consistent (e.g., prefer `semi`, `singleQuote`).
4. Add `tsconfig.json` path aliases (`@/components`, `@/lib`).
5. Add Prettier (`.prettierrc`, `.prettierignore`) matching backend style.

### 4.4 Minimal UI Template

1. Create `app/layout.tsx` with base metadata and shared styles.
2. Build `app/page.tsx` that renders:
   - Project title + short description of the simulation concept.
   - A “Get Started” button wired to `onClick` placeholder (console log).
3. Add `components/Button.tsx` as a simple client component.
4. Create `styles/globals.css` with CSS reset + CSS variables for colors/spacing.

### 4.5 Developer Experience

1. Confirm `npm run dev`, `npm run build`, `npm run lint`, `npm run typecheck` all run.
2. Add `npm run test` placeholder (e.g., `vitest` setup) even if no tests yet.
3. Document commands and Node version in `frontend/README.md`.

### 4.6 Future Hooks (Defer)

- Data fetching helpers aligned with backend API.
- Component library + design tokens.
- Storybook or Ladle for isolated component dev.
- E2E coverage (Playwright) once flows exist.

## 5. Acceptance Criteria

- Repository remains clean: no unused boilerplate files.
- README explains how to run the frontend locally.
- Linting/type-checking integrated into package scripts.
- Page renders in dev server with the placeholder UI without runtime errors.
