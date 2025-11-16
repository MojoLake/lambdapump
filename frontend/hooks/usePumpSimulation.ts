import { useEffect, useRef, useState } from 'react';

import {
  fetchDecision24Plan,
  type Decision24RequestBody,
  type Decision24ResponseBody,
} from '@/lib/apiClient';

const PUMP_COUNT = 8;
const SIMULATION_INTERVAL_MS = 1000;
const WEEKDAY_CODES: readonly Decision24RequestBody['weekday'][] = [
  'sun',
  'mon',
  'tue',
  'wed',
  'thu',
  'fri',
  'sat',
] as const;

export interface UsePumpSimulationReturn {
  // State
  pumpStates: boolean[];
  planData: Decision24ResponseBody | null;
  currentStepIndex: number;
  isPlaying: boolean;
  isLoading: boolean;
  error: string | null;

  // Derived state
  isPlanLoaded: boolean;
  isAtEnd: boolean;
  currentStep: Decision24ResponseBody['plan'][number] | null;
  simulationStatus: 'Playing' | 'Paused' | 'Stopped';

  // Controls
  handlePlay: () => void;
  handlePause: () => void;
  handleReset: () => void;
  togglePump: (index: number) => void;
}

/**
 * Custom hook that manages pump simulation state and logic.
 * Handles API fetching, state management, and simulation controls.
 *
 * @returns Object containing pump states, plan data, control handlers, and derived state
 */
export function usePumpSimulation(): UsePumpSimulationReturn {
  const [pumpStates, setPumpStates] = useState<boolean[]>(() =>
    Array.from({ length: PUMP_COUNT }, () => false)
  );
  const [planData, setPlanData] = useState<Decision24ResponseBody | null>(null);
  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
  const [isPlaying, setIsPlaying] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const hasFetchedPlanRef = useRef(false);

  /**
   * Updates pump states based on a specific step from the plan
   */
  const updatePumpStatesFromStep = (stepIndex: number) => {
    if (!planData || !planData.plan[stepIndex]) {
      return;
    }

    const step = planData.plan[stepIndex];
    const newStates = Array.from({ length: PUMP_COUNT }, (_, idx) => {
      const pumpId = `pump_${idx + 1}`;
      const command = step.pumps.find((cmd) => cmd.id === pumpId);
      return command?.is_on ?? false;
    });

    setPumpStates(newStates);
  };

  /**
   * Toggle a specific pump on/off (manual control)
   */
  const togglePump = (index: number) => {
    setPumpStates((prev) => prev.map((isOn, idx) => (idx === index ? !isOn : isOn)));
  };

  /**
   * Start or resume the simulation
   */
  const handlePlay = () => {
    if (planData && currentStepIndex < planData.plan.length) {
      setIsPlaying(true);
    }
  };

  /**
   * Pause the simulation
   */
  const handlePause = () => {
    setIsPlaying(false);
  };

  /**
   * Reset the simulation to the first step
   */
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
      setIsLoading(true);
      setError(null);

      // Check sessionStorage first for plan from Zeus page
      const storedPlan = sessionStorage.getItem('decision24_plan');
      if (storedPlan) {
        try {
          sessionStorage.removeItem('decision24_plan');
          const plan = JSON.parse(storedPlan) as Decision24ResponseBody;
          console.log('[usePumpSimulation] Loaded plan from sessionStorage', plan);
          setPlanData(plan);

          // Initialize pump states from first step
          if (plan.plan.length > 0) {
            const firstStep = plan.plan[0];
            const initialStates = Array.from({ length: PUMP_COUNT }, (_, idx) => {
              const pumpId = `pump_${idx + 1}`;
              const command = firstStep.pumps.find((cmd) => cmd.id === pumpId);
              return command?.is_on ?? false;
            });
            setPumpStates(initialStates);
          }

          setIsLoading(false);
          return;
        } catch (err) {
          console.error(
            '[usePumpSimulation] Failed to parse stored plan, falling back to fetch',
            err
          );
          // Fall through to fetch logic
        }
      }

      // Fallback: fetch plan from API
      const now = new Date();
      const weekday = WEEKDAY_CODES[now.getUTCDay()] ?? 'mon';
      const payload: Decision24RequestBody = {
        current_time: now.toISOString(),
        weekday,
        pumps: Array.from({ length: PUMP_COUNT }, (_, idx) => ({
          id: `pump_${idx + 1}`,
          is_on: false,
          frequency: null,
        })),
        rain_forecast: [],
      };

      try {
        const plan = await fetchDecision24Plan(payload);
        console.log('[usePumpSimulation] Received Decision24 plan response', plan);
        setPlanData(plan);

        // Initialize pump states from first step
        if (plan.plan.length > 0) {
          const firstStep = plan.plan[0];
          const initialStates = Array.from({ length: PUMP_COUNT }, (_, idx) => {
            const pumpId = `pump_${idx + 1}`;
            const command = firstStep.pumps.find((cmd) => cmd.id === pumpId);
            return command?.is_on ?? false;
          });
          setPumpStates(initialStates);
        }
      } catch (err) {
        const errorMessage = err instanceof Error ? err.message : 'Failed to fetch plan';
        console.error('[usePumpSimulation] Decision24 plan request failed', err);
        setError(errorMessage);
      } finally {
        setIsLoading(false);
      }
    };

    void fetchPlan();
  }, []);

  // Simulation interval - advance through steps automatically
  useEffect(() => {
    if (!isPlaying || !planData) {
      return;
    }

    const interval = setInterval(() => {
      setCurrentStepIndex((prevIndex) => {
        const nextIndex = prevIndex + 1;

        // Stop at the end of the plan
        if (nextIndex >= planData.plan.length) {
          setIsPlaying(false);
          return prevIndex;
        }

        // Update pump states for the next step
        const step = planData.plan[nextIndex];
        const newStates = Array.from({ length: PUMP_COUNT }, (_, idx) => {
          const pumpId = `pump_${idx + 1}`;
          const command = step.pumps.find((cmd) => cmd.id === pumpId);
          return command?.is_on ?? false;
        });
        setPumpStates(newStates);

        return nextIndex;
      });
    }, SIMULATION_INTERVAL_MS);

    return () => clearInterval(interval);
  }, [isPlaying, planData]);

  // Derived state
  const isPlanLoaded = planData !== null;
  const isAtEnd = isPlanLoaded && currentStepIndex >= planData.plan.length - 1;
  const currentStep = isPlanLoaded ? planData.plan[currentStepIndex] : null;
  const simulationStatus = isPlaying ? 'Playing' : isAtEnd ? 'Stopped' : 'Paused';

  return {
    // State
    pumpStates,
    planData,
    currentStepIndex,
    isPlaying,
    isLoading,
    error,

    // Derived state
    isPlanLoaded,
    isAtEnd,
    currentStep,
    simulationStatus,

    // Controls
    handlePlay,
    handlePause,
    handleReset,
    togglePump,
  };
}
