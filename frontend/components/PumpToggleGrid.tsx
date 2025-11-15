'use client';

import { useEffect, useRef, useState } from 'react';

import {
  fetchDecision24Plan,
  type Decision24RequestBody,
  type Decision24ResponseBody,
} from '@/lib/apiClient';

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
  const [planData, setPlanData] = useState<Decision24ResponseBody | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const hasFetchedPlanRef = useRef(false);

  const togglePump = (index: number) => {
    setPumpStates((prev) => prev.map((isOn, idx) => (idx === index ? !isOn : isOn)));
  };

  // Update pump states based on a specific step from the plan
  const updatePumpStatesFromStep = (stepIndex: number) => {
    if (!planData || !planData.steps[stepIndex]) {
      return;
    }

    const step = planData.steps[stepIndex];
    const newStates = pumpLabels.map((label, idx) => {
      // Map pump label to pump ID (e.g., "Pump 1" -> "pump_1")
      const pumpId = `pump_${idx + 1}`;
      const command = step.pump_commands.find((cmd) => cmd.id === pumpId);
      return command?.is_on ?? false;
    });

    setPumpStates(newStates);
  };

  // Control handlers
  const handlePlay = () => {
    if (planData && currentStepIndex < planData.steps.length) {
      setIsPlaying(true);
    }
  };

  const handlePause = () => {
    setIsPlaying(false);
  };

  const handleReset = () => {
    setIsPlaying(false);
    setCurrentStepIndex(0);
    if (planData) {
      updatePumpStatesFromStep(0);
    }
  };

  // Fetch plan data on mount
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
        setPlanData(plan);
        // Initialize pump states from first step
        if (plan.steps.length > 0) {
          const firstStep = plan.steps[0];
          const initialStates = pumpLabels.map((label, idx) => {
            const pumpId = `pump_${idx + 1}`;
            const command = firstStep.pump_commands.find((cmd) => cmd.id === pumpId);
            return command?.is_on ?? false;
          });
          setPumpStates(initialStates);
        }
      } catch (error) {
        console.error('[ui] Decision24 plan request failed', error);
      }
    };

    void fetchPlan();
  }, []);

  // Simulation interval - advance through steps every 1 second
  useEffect(() => {
    if (!isPlaying || !planData) {
      return;
    }

    const interval = setInterval(() => {
      setCurrentStepIndex((prevIndex) => {
        const nextIndex = prevIndex + 1;

        // Stop at the end of the plan
        if (nextIndex >= planData.steps.length) {
          setIsPlaying(false);
          return prevIndex;
        }

        // Update pump states for the next step
        const step = planData.steps[nextIndex];
        const newStates = pumpLabels.map((label, idx) => {
          const pumpId = `pump_${idx + 1}`;
          const command = step.pump_commands.find((cmd) => cmd.id === pumpId);
          return command?.is_on ?? false;
        });
        setPumpStates(newStates);

        return nextIndex;
      });
    }, 1000);

    return () => clearInterval(interval);
  }, [isPlaying, planData]);

  // Derived state for UI
  const isPlanLoaded = planData !== null;
  const isAtEnd = isPlanLoaded && currentStepIndex >= planData.steps.length - 1;
  const currentStep = isPlanLoaded ? planData.steps[currentStepIndex] : null;
  const simulationStatus = isPlaying ? 'Playing' : isAtEnd ? 'Stopped' : 'Paused';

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
              Step {currentStepIndex + 1} of {planData.steps.length}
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
