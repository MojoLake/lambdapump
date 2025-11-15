'use client';

import { useEffect, useRef, useState } from 'react';

import { fetchDecision24Plan, fetchHealth, type Decision24RequestBody } from '@/lib/apiClient';

import styles from './PumpToggleGrid.module.css';

const pumpLabels = Array.from({ length: 8 }, (_, index) => `Pump ${index + 1}`);
const DEFAULT_DECISION24_TIMEZONE: Decision24RequestBody['timezone'] = 'UTC+02:00';
const WEEKDAY_CODES: readonly Decision24RequestBody['weekday'][] = [
  'sun',
  'mon',
  'tue',
  'wed',
  'thu',
  'fri',
  'sat',
] as const;

export function PumpToggleGrid() {
  const [pumpStates, setPumpStates] = useState<boolean[]>(() => pumpLabels.map(() => false));
  const hasFetchedPlanRef = useRef(false);

  const togglePump = (index: number) => {
    setPumpStates((prev) => prev.map((isOn, idx) => (idx === index ? !isOn : isOn)));
  };

  useEffect(() => {
    if (hasFetchedPlanRef.current) {
      return;
    }

    hasFetchedPlanRef.current = true;

    const fetchPlan = async () => {
      const now = new Date();
      const weekday = WEEKDAY_CODES[now.getUTCDay()] ?? 'mon';
      const payload: Decision24RequestBody = {
        current_time: now.toISOString(),
        weekday,
        timezone: DEFAULT_DECISION24_TIMEZONE,
      };

      try {
        const plan = await fetchDecision24Plan(payload);
        console.log('[ui] Received Decision24 plan response', plan);
      } catch (error) {
        console.error('[ui] Decision24 plan request failed', error);
      }
    };

    void fetchPlan();
  }, []);

  return (
    <section className={styles.panel} aria-label="Manual pump overrides">
      <header className={styles.header}>
        <div>
          <p className={styles.title}>Pump overrides</p>
          <p className={styles.subtitle}>Click a pump to switch it on or off.</p>
        </div>
        <dl className={styles.legend}>
          <div className={styles.legendItem}>
            <dt className={styles.legendSwatch} data-state="on" aria-hidden="true" />
            <dd>On</dd>
          </div>
          <div className={styles.legendItem}>
            <dt className={styles.legendSwatch} data-state="off" aria-hidden="true" />
            <dd>Off</dd>
          </div>
        </dl>
      </header>

      <div className={styles.grid}>
        {pumpLabels.map((label, index) => {
          const isOn = pumpStates[index];

          return (
            <button
              key={label}
              type="button"
              className={styles.pump}
              data-state={isOn ? 'on' : 'off'}
              aria-pressed={isOn}
              onClick={() => togglePump(index)}
            >
              <span className={styles.icon} aria-hidden="true">
                <span className={styles.iconInner} />
              </span>
              <span className={styles.name}>{label}</span>
              <span className={styles.state} data-state={isOn ? 'on' : 'off'}>
                {isOn ? 'On' : 'Off'}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
