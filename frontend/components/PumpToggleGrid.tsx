'use client';

import { useState } from 'react';
import styles from './PumpToggleGrid.module.css';

const pumpLabels = Array.from({ length: 8 }, (_, index) => `Pump ${index + 1}`);

export function PumpToggleGrid() {
  const [pumpStates, setPumpStates] = useState<boolean[]>(() => pumpLabels.map(() => false));

  const togglePump = (index: number) => {
    setPumpStates((prev) => prev.map((isOn, idx) => (idx === index ? !isOn : isOn)));
  };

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
