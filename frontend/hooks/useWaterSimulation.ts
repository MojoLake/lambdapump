import { useState, useEffect } from 'react';
import type { PumpData, ChartDataPoint, Schedule } from '@/types/simulation';
import {
  InitialL1Volume,
  InitialL2Volume,
  smallPumpFlowRate,
  largePumpFlowRate,
  MaxL1Volume,
  updateSpeed,
} from '@/lib/simulationConstants';

interface UseWaterSimulationParams {
  inflow: number;
  pumps: PumpData[];
  electricityPrice: number;
  currentIndex: number;
  chartData: ChartDataPoint[];
  schedule: Schedule | null;
}

interface UseWaterSimulationReturn {
  l1volume: number;
  l2volume: number;
  cumulativeMoneySaved: number;
  resetSimulation: () => void;
}

export function useWaterSimulation({
  inflow,
  pumps,
  electricityPrice,
  currentIndex,
  chartData,
  schedule,
}: UseWaterSimulationParams): UseWaterSimulationReturn {
  const [l1volume, setl1volume] = useState(InitialL1Volume);
  const [l2volume, setl2volume] = useState(InitialL2Volume);
  const [cumulativeMoneySaved, setCumulativeMoneySaved] = useState(0);
  const [l2FlowHistory, setL2FlowHistory] = useState<number[]>([]);

  const resetSimulation = () => {
    setl1volume(InitialL1Volume);
    setl2volume(InitialL2Volume);
    setL2FlowHistory([]);
    setCumulativeMoneySaved(0);
  };

  // Update L1 based on INFLOW
  useEffect(() => {
    if (!schedule || currentIndex >= chartData.length - 1) return;

    const flowPerInterval = inflow / 4 / 2;
    const interval = setInterval(() => {
      setl1volume((prev) => prev + flowPerInterval);
    }, updateSpeed);

    return () => clearInterval(interval);
  }, [inflow, currentIndex, chartData.length, schedule]);

  // Simulate water level changes due to PUMPS + DRAIN L2
  useEffect(() => {
    if (!schedule || currentIndex >= chartData.length - 1) return;

    const interval = setInterval(() => {
      const activeSmallPumpsSum = pumps.filter((p) => p.size === 'small' && p.active).length;
      const activeLargePumpsSum = pumps.filter((p) => p.size === 'large' && p.active).length;

      const totalFlow =
        activeSmallPumpsSum * smallPumpFlowRate + activeLargePumpsSum * largePumpFlowRate;
      const flowPerInterval = totalFlow / 4 / 2;

      setl1volume((prev) => {
        const newLevel = prev - flowPerInterval;
        return Math.max(0, Math.min(MaxL1Volume, newLevel));
      });

      setL2FlowHistory((prev) => {
        const updated = [...prev, totalFlow];
        return updated.length > 4 ? updated.slice(-4) : updated;
      });

      setl2volume((prev) => {
        const validHistory = l2FlowHistory.slice(-4);
        const movingAverage = validHistory.reduce((sum, val) => sum + val, 0) / validHistory.length;

        const drainRatePerInterval = l2FlowHistory.length > 0 ? movingAverage / 4 / 2 : 0;

        const newLevel = prev + flowPerInterval - drainRatePerInterval;
        return Math.max(0, Math.min(MaxL1Volume, newLevel));
      });

      // Calculate money saved: (2600 kW - totalActivePumpPower) * electricityPrice
      const totalActivePumpPower = pumps.reduce((sum, p) => sum + (p.active ? p.power : 0), 0);
      const moneySavedPerInterval = ((2600 - totalActivePumpPower) * electricityPrice) / 4 / 2; // / 4 / 2;
      setCumulativeMoneySaved((prev) => prev + moneySavedPerInterval);
    }, updateSpeed);

    return () => clearInterval(interval);
  }, [inflow, pumps, currentIndex, chartData.length, electricityPrice, l2FlowHistory, schedule]);

  return {
    l1volume,
    l2volume,
    cumulativeMoneySaved,
    resetSimulation,
  };
}
