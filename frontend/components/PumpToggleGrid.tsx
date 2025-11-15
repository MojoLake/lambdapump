'use client';

import { usePumpSimulation } from '@/hooks/usePumpSimulation';

import styles from './PumpToggleGrid.module.css';

const pumpLabels = Array.from({ length: 8 }, (_, index) => `Pump ${index + 1}`);

export function PumpToggleGrid() {
  const {
    pumpStates,
    planData,
    currentStepIndex,
    isPlaying,
    isPlanLoaded,
    isAtEnd,
    currentStep,
    simulationStatus,
    handlePlay,
    handlePause,
    handleReset,
    togglePump,
  } = usePumpSimulation();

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

      {/* Simulation controls */}
      {isPlanLoaded && (
        <div className={styles.controls}>
          <div className={styles.controlButtons}>
            <button
              type="button"
              onClick={handlePlay}
              disabled={!isPlanLoaded || isAtEnd || isPlaying}
              className={styles.controlButton}
              aria-label="Play simulation"
            >
              Play
            </button>
            <button
              type="button"
              onClick={handlePause}
              disabled={!isPlaying}
              className={styles.controlButton}
              aria-label="Pause simulation"
            >
              Pause
            </button>
            <button
              type="button"
              onClick={handleReset}
              disabled={!isPlanLoaded}
              className={styles.controlButton}
              aria-label="Reset simulation"
            >
              Reset
            </button>
          </div>

          <div className={styles.stepInfo}>
            <div className={styles.stepNumber}>
              Step {currentStepIndex + 1} of {planData!.plan.length}
            </div>
            {currentStep && (
              <div className={styles.stepTimestamp}>
                {new Date(currentStep.timestamp).toLocaleTimeString()}
              </div>
            )}
            <div className={styles.stepStatus} data-status={simulationStatus.toLowerCase()}>
              {simulationStatus}
            </div>
          </div>
        </div>
      )}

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
              disabled={isPlaying}
              title={isPlaying ? 'Manual control disabled during simulation' : undefined}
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
