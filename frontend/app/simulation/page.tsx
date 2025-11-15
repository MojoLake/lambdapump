import { Button, GetStartedButton } from '@/components/Button';
import { PumpToggleGrid } from '@/components/PumpToggleGrid';
import { fetchHealth, type HealthResponse } from '@/lib/apiClient';

async function getHealthSnapshot(): Promise<HealthResponse | null> {
  try {
    return await fetchHealth();
  } catch (error) {
    console.warn('[ui] Failed to reach backend health endpoint', error);
    return null;
  }
}

export default async function HomePage() {
  const health = await getHealthSnapshot();

  return (
    <main className="main-shell">
      <section className="hero-card">
        <p className="hero-eyebrow">Stage 1 / Frontend scaffold</p>
        <h1>GoboBarrel control room</h1>
        <p>
          This starter UI keeps the focus on simulation tooling. Use it as a clean foundation for the
          dashboards, map overlays, and agent controls that arrive in later phases.
        </p>

        <dl className="health-summary" aria-live="polite">
          <div>
            <dt>API status</dt>
            <dd data-state={health ? 'connected' : 'offline'}>
              {health ? 'Connected' : 'Offline'}
            </dd>
          </div>
          <div>
            <dt>Version</dt>
            <dd>{health ? health.version : '—'}</dd>
          </div>
          <div>
            <dt>Detail</dt>
            <dd>{health ? health.detail : 'Backend not reachable'}</dd>
          </div>
        </dl>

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
        <PumpToggleGrid />
      </section>
    </main>
  );
}
