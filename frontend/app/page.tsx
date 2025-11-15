import { Button, GetStartedButton } from '@/components/Button';

export default function HomePage() {
  return (
    <main className="main-shell">
      <section className="hero-card">
        <p className="hero-eyebrow">Stage 1 / Frontend scaffold</p>
        <h1>GoboBarrel control room</h1>
        <p>
          This starter UI keeps the focus on simulation tooling. Use it as a clean foundation for the
          dashboards, map overlays, and agent controls that arrive in later phases.
        </p>

        <div className="hero-actions">
          <GetStartedButton />
          <Button
            href="https://github.com/mojolake/GoboBarrel/blob/main/frontend/planning/stage1_frontend_scaffold.md"
            variant="ghost"
            target="_blank"
            rel="noreferrer noopener"
            aria-label="Open the stage 1 plan file"
          >
            View plan
          </Button>
        </div>
      </section>
    </main>
  );
}
