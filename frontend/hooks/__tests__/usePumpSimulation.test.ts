import { renderHook, waitFor, act } from '@testing-library/react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { fetchDecision24Plan } from '@/lib/apiClient';
import { usePumpSimulation } from '../usePumpSimulation';

vi.mock('@/lib/apiClient', () => ({
  fetchDecision24Plan: vi.fn(),
}));

const mockFetchDecision24Plan = vi.mocked(fetchDecision24Plan);

const createMockPlan = () => ({
  plan: [
    {
      timestamp: '2024-05-01T08:00:00Z',
      pumps: [
        { id: 'pump_1', is_on: true, frequency: null },
        { id: 'pump_2', is_on: false, frequency: null },
        { id: 'pump_3', is_on: true, frequency: null },
        { id: 'pump_4', is_on: false, frequency: null },
        { id: 'pump_5', is_on: false, frequency: null },
        { id: 'pump_6', is_on: false, frequency: null },
        { id: 'pump_7', is_on: false, frequency: null },
        { id: 'pump_8', is_on: false, frequency: null },
      ],
      reason: 'Test reason 1',
    },
    {
      timestamp: '2024-05-01T08:15:00Z',
      pumps: [
        { id: 'pump_1', is_on: false, frequency: null },
        { id: 'pump_2', is_on: true, frequency: null },
        { id: 'pump_3', is_on: false, frequency: null },
        { id: 'pump_4', is_on: true, frequency: null },
        { id: 'pump_5', is_on: false, frequency: null },
        { id: 'pump_6', is_on: false, frequency: null },
        { id: 'pump_7', is_on: false, frequency: null },
        { id: 'pump_8', is_on: false, frequency: null },
      ],
      reason: 'Test reason 2',
    },
    {
      timestamp: '2024-05-01T08:30:00Z',
      pumps: [
        { id: 'pump_1', is_on: false, frequency: null },
        { id: 'pump_2', is_on: false, frequency: null },
        { id: 'pump_3', is_on: false, frequency: null },
        { id: 'pump_4', is_on: false, frequency: null },
        { id: 'pump_5', is_on: true, frequency: null },
        { id: 'pump_6', is_on: true, frequency: null },
        { id: 'pump_7', is_on: false, frequency: null },
        { id: 'pump_8', is_on: false, frequency: null },
      ],
      reason: 'Test reason 3',
    },
  ],
  flow_data: [
    { timestamp: '2024-05-01T08:00:00Z', flow: 1500 },
    { timestamp: '2024-05-01T08:15:00Z', flow: 1600 },
    { timestamp: '2024-05-01T08:30:00Z', flow: 1550 },
  ],
  price_data: [
    { timestamp: '2024-05-01T08:00:00Z', price: 0.05 },
    { timestamp: '2024-05-01T08:15:00Z', price: 0.06 },
    { timestamp: '2024-05-01T08:30:00Z', price: 0.055 },
  ],
});

afterEach(() => {
  vi.clearAllMocks();
  vi.clearAllTimers();
  vi.useRealTimers();
});

describe('usePumpSimulation', () => {
  describe('initialization', () => {
    it('starts with all pumps off and loading state', () => {
      mockFetchDecision24Plan.mockResolvedValue(createMockPlan());
      const { result } = renderHook(() => usePumpSimulation());

      expect(result.current.pumpStates).toEqual([
        false,
        false,
        false,
        false,
        false,
        false,
        false,
        false,
      ]);
      expect(result.current.isLoading).toBe(true);
      expect(result.current.isPlanLoaded).toBe(false);
      expect(result.current.error).toBe(null);
    });

    it('fetches plan data on mount', async () => {
      const mockPlan = createMockPlan();
      mockFetchDecision24Plan.mockResolvedValue(mockPlan);

      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(mockFetchDecision24Plan).toHaveBeenCalledTimes(1);
      });

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      expect(result.current.planData).toEqual(mockPlan);
      expect(result.current.isLoading).toBe(false);
    });

    it('initializes pump states from first step of plan', async () => {
      const mockPlan = createMockPlan();
      mockFetchDecision24Plan.mockResolvedValue(mockPlan);

      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      // First step has pump_1 and pump_3 on
      expect(result.current.pumpStates).toEqual([
        true, // pump_1
        false, // pump_2
        true, // pump_3
        false,
        false,
        false,
        false,
        false,
      ]);
    });

    it('handles API errors gracefully', async () => {
      const errorMessage = 'Network error';
      mockFetchDecision24Plan.mockRejectedValue(new Error(errorMessage));

      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isLoading).toBe(false);
      });

      expect(result.current.error).toBe(errorMessage);
      expect(result.current.isPlanLoaded).toBe(false);
    });
  });

  describe('manual pump control', () => {
    it('toggles a pump on and off', async () => {
      mockFetchDecision24Plan.mockResolvedValue(createMockPlan());
      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      const initialState = [...result.current.pumpStates];

      act(() => {
        result.current.togglePump(0);
      });

      expect(result.current.pumpStates[0]).toBe(!initialState[0]);
      // Other pumps should remain unchanged
      for (let i = 1; i < 8; i++) {
        expect(result.current.pumpStates[i]).toBe(initialState[i]);
      }

      // Toggle again
      act(() => {
        result.current.togglePump(0);
      });

      expect(result.current.pumpStates[0]).toBe(initialState[0]);
    });
  });

  describe('simulation controls', () => {
    it('starts and stops playing', async () => {
      mockFetchDecision24Plan.mockResolvedValue(createMockPlan());
      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      expect(result.current.isPlaying).toBe(false);
      expect(result.current.simulationStatus).toBe('Paused');

      // Start playing
      act(() => {
        result.current.handlePlay();
      });

      expect(result.current.isPlaying).toBe(true);
      expect(result.current.simulationStatus).toBe('Playing');

      // Pause
      act(() => {
        result.current.handlePause();
      });

      expect(result.current.isPlaying).toBe(false);
      expect(result.current.simulationStatus).toBe('Paused');
    });

    it('resets to first step', async () => {
      mockFetchDecision24Plan.mockResolvedValue(createMockPlan());
      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      const initialPumpStates = [...result.current.pumpStates];
      const initialStepIndex = result.current.currentStepIndex;

      // Reset should restore initial state
      act(() => {
        result.current.handleReset();
      });

      expect(result.current.currentStepIndex).toBe(0);
      expect(result.current.isPlaying).toBe(false);
      expect(result.current.pumpStates).toEqual(initialPumpStates);
    });
  });

  describe('derived state', () => {
    it('provides correct current step and isAtEnd', async () => {
      mockFetchDecision24Plan.mockResolvedValue(createMockPlan());
      const { result } = renderHook(() => usePumpSimulation());

      await waitFor(() => {
        expect(result.current.isPlanLoaded).toBe(true);
      });

      expect(result.current.currentStep).toEqual(result.current.planData!.plan[0]);
      expect(result.current.isAtEnd).toBe(false);
    });
  });
});
