'use client';

import React, { useState, useEffect } from 'react';
import { WaterTank } from '@/components/WaterTank';
import { Pump } from '@/components/Pump';
import { PumpControlPanel } from '@/components/PumpControlPanel';
import { DataChart } from '@/components/DataChart';
import { RotateCcw, Zap } from 'lucide-react';
import { fetchDecision24Plan, type Decision24RequestBody } from '@/lib/apiClient';
import {
  InitialL1Volume,
  InitialL2Volume,
  animationSpeed,
  smallPumpFlowRate,
  largePumpFlowRate,
  MaxL1Volume,
  updateSpeed,
  smallPumpBasePower,
  largePumpBasePower,
} from '@/lib/simulationConstants';

interface PumpData {
  id: string;
  label: string;
  active: boolean;
  power: number;
  position: { x: number; y: number };
  stage: 1 | 2;
  size: 'small' | 'large';
}

interface ChartDataPoint {
  time: string;
  flow: number;
  price: number;
}

interface ScheduleStep {
  timestamp: string;
  pumps: Array<{ id: string; is_on: boolean; frequency?: number | null }>;
  reason: string;
}

interface Schedule {
  plan: ScheduleStep[];
}

export default function SimulationPage() {
  // State for backend schedule
  const [schedule, setSchedule] = useState<Schedule | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Chart data
  const [chartData, setChartData] = useState<ChartDataPoint[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);

  // Simulation state
  const [electricityPrice, setElectricityPrice] = useState(50);
  const [inflow, setInflow] = useState(30); // m^3/h
  const [l1volume, setl1volume] = useState(InitialL1Volume);
  const [l2volume, setl2volume] = useState(InitialL2Volume);
  const [cumulativeMoneySaved, setCumulativeMoneySaved] = useState(0);

  // Moving average data structure for L2 flow (last 4 periods)
  const [l2FlowHistory, setL2FlowHistory] = useState<number[]>([]);

  const [pumps, setPumps] = useState<PumpData[]>([
    {
      id: '1.1',
      label: '1.1',
      active: false,
      power: 0,
      position: { x: 360, y: 340 },
      stage: 1,
      size: 'small',
    },
    {
      id: '1.2',
      label: '1.2',
      active: false,
      power: 0,
      position: { x: 360, y: 280 },
      stage: 1,
      size: 'large',
    },
    {
      id: '1.3',
      label: '1.3',
      active: false,
      power: 0,
      position: { x: 360, y: 220 },
      stage: 1,
      size: 'large',
    },
    {
      id: '1.4',
      label: '1.4',
      active: false,
      power: 0,
      position: { x: 360, y: 160 },
      stage: 1,
      size: 'large',
    },
    {
      id: '2.1',
      label: '2.1',
      active: false,
      power: 0,
      position: { x: 580, y: 380 },
      stage: 2,
      size: 'small',
    },
    {
      id: '2.2',
      label: '2.2',
      active: false,
      power: 0,
      position: { x: 580, y: 320 },
      stage: 2,
      size: 'large',
    },
    {
      id: '2.3',
      label: '2.3',
      active: false,
      power: 0,
      position: { x: 580, y: 260 },
      stage: 2,
      size: 'large',
    },
    {
      id: '2.4',
      label: '2.4',
      active: false,
      power: 0,
      position: { x: 580, y: 200 },
      stage: 2,
      size: 'large',
    },
  ]);

  // Load chart data on mount
  useEffect(() => {
    fetch('/data/sample_time_series.json')
      .then((res) => res.json())
      .then((data) => {
        setChartData(data);
        if (data.length > 0) {
          setInflow(data[0].flow);
          setElectricityPrice(data[0].price);
        }
      })
      .catch((err) => console.error('Failed to load chart data:', err));
  }, []);

  // Fetch optimization from backend
  const handleStartOptimization = async () => {
    setIsLoading(true);
    setError(null);

    try {
      const request: Decision24RequestBody = {
        current_time: new Date().toISOString(),
        weekday: 'mon',
        pumps: pumps.map((p) => ({
          id: p.id,
          is_on: p.active,
          frequency: null,
        })),
        rain_forecast: [],
      };

      const response = await fetchDecision24Plan(request);
      setSchedule(response);
      setCurrentIndex(0);
      setl1volume(InitialL1Volume);
      setl2volume(InitialL2Volume);
      setL2FlowHistory([]);
      setCumulativeMoneySaved(0);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch optimization');
      console.error('Optimization error:', err);
    } finally {
      setIsLoading(false);
    }
  };

  // Update pump activation based on schedule
  useEffect(() => {
    if (!schedule || !schedule.plan || currentIndex >= schedule.plan.length) return;

    const currentStep = schedule.plan[currentIndex];
    setPumps((prevPumps) =>
      prevPumps.map((pump) => {
        const scheduledPump = currentStep.pumps.find((sp) => sp.id === pump.id);
        const isActive = scheduledPump?.is_on ?? false;
        const basePower = pump.size === 'small' ? smallPumpBasePower : largePumpBasePower;

        return {
          ...pump,
          active: isActive,
          power: isActive ? basePower + (Math.random() - 0.5) * 2 : 0,
        };
      })
    );
  }, [currentIndex, schedule]);

  // Chart animation logic
  useEffect(() => {
    if (!schedule || currentIndex >= chartData.length - 1) return;

    const interval = setInterval(() => {
      setCurrentIndex((prevIndex) => {
        if (prevIndex + 1 < chartData.length) {
          return prevIndex + 1;
        } else {
          clearInterval(interval);
          return prevIndex;
        }
      });
    }, animationSpeed);

    return () => clearInterval(interval);
  }, [currentIndex, chartData.length, schedule]);

  // Update inflow and electricityPrice based on current chart data
  useEffect(() => {
    if (chartData[currentIndex]) {
      setInflow(chartData[currentIndex].flow);
      setElectricityPrice(chartData[currentIndex].price);
    }
  }, [currentIndex, chartData]);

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
      const moneySavedPerInterval = ((2600 - totalActivePumpPower) * electricityPrice) / 4 / 2;
      setCumulativeMoneySaved((prev) => prev + moneySavedPerInterval);
    }, updateSpeed);

    return () => clearInterval(interval);
  }, [inflow, pumps, currentIndex, chartData.length, electricityPrice, l2FlowHistory, schedule]);

  const handleRestart = () => {
    setCurrentIndex(0);
    setl1volume(InitialL1Volume);
    setl2volume(InitialL2Volume);
    setL2FlowHistory([]);
    setCumulativeMoneySaved(0);
  };

  return (
    <div className="min-h-screen bg-slate-900 text-slate-100 p-8">
      {/* Header */}
      <div className="mb-8">
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between gap-4">
            <div className="flex items-center gap-4">
              {/* Lambda Logo */}
              <svg width="48" height="48" viewBox="0 0 48 48" className="drop-shadow-lg">
                <defs>
                  <linearGradient id="lambdaGradient" x1="0%" y1="0%" x2="100%" y2="100%">
                    <stop offset="0%" stopColor="#06b6d4" />
                    <stop offset="100%" stopColor="#0891b2" />
                  </linearGradient>
                </defs>
                <path
                  d="M 12 40 Q 14 38 16 34 L 22 18 Q 23 14 24 8 Q 24 6 26 6 Q 28 6 28 8 L 30 16 Q 31 22 34 30 L 36 36 Q 37 39 35 40 Q 33 41 32 39 L 28 28 L 26 32 L 22 40 Q 20 42 18 42 Q 16 42 15 40 Q 14 39 12 40 Z"
                  fill="url(#lambdaGradient)"
                  stroke="url(#lambdaGradient)"
                  strokeWidth="0.5"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  className="drop-shadow-md"
                />
              </svg>
              <h1 className="text-slate-100 text-4xl">λPump</h1>
            </div>
            {/* Money Saved Indicator */}
            <div className="flex flex-col items-end">
              <div className="text-green-400 text-sm font-medium mb-1">Money saved</div>
              <div className="text-green-400 text-3xl font-bold">
                {cumulativeMoneySaved >= 0
                  ? `${cumulativeMoneySaved.toFixed(2)} €`
                  : `-${Math.abs(cumulativeMoneySaved).toFixed(2)} €`}
              </div>
            </div>
          </div>
          <p className="text-slate-400">
            Wastewater pump network - Dashboard for real-time monitoring and system control
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Main Simulation Area */}
        <div className="xl:col-span-2 bg-slate-800 rounded-lg border border-slate-700 p-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-slate-200">System Visualization</h2>
            <div className="flex gap-2">
              {!schedule && (
                <button
                  onClick={handleStartOptimization}
                  disabled={isLoading}
                  className="flex items-center gap-2 px-4 py-2 bg-cyan-600 text-white rounded-lg transition-all duration-200 font-medium cursor-pointer shadow-md hover:bg-cyan-500 hover:shadow-xl hover:brightness-110 active:brightness-90 disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Zap className="w-4 h-4" />
                  {isLoading ? 'Optimizing...' : 'Start Optimization'}
                </button>
              )}
              {schedule && (
                <button
                  onClick={handleRestart}
                  className="flex items-center gap-2 px-4 py-2 bg-cyan-600 text-white rounded-lg transition-all duration-200 font-medium cursor-pointer shadow-md hover:bg-cyan-500 hover:shadow-xl hover:brightness-110 active:brightness-90"
                >
                  <RotateCcw className="w-4 h-4" />
                  Restart
                </button>
              )}
            </div>
          </div>

          {error && (
            <div className="mb-4 p-4 bg-red-900/20 border border-red-500 rounded-lg text-red-400">
              {error}
            </div>
          )}

          {!schedule && !isLoading && (
            <div className="flex items-center justify-center h-96 text-slate-400">
              <div className="text-center">
                <Zap className="w-16 h-16 mx-auto mb-4 opacity-50" />
                <p>Click &quot;Start Optimization&quot; to begin simulation</p>
              </div>
            </div>
          )}

          {schedule && (
            <>
              {/* SVG Simulation */}
              <div className="bg-slate-850 rounded-lg p-0 relative">
                <svg
                  width="100%"
                  height="500"
                  viewBox="0 0 1000 500"
                  className="bg-slate-900 rounded"
                >
                  {/* F1 Inlet */}
                  <defs>
                    <marker
                      id="arrowhead-in"
                      markerWidth="10"
                      markerHeight="7"
                      refX="9"
                      refY="3.5"
                      orient="auto"
                    >
                      <polygon points="0 0, 10 3.5, 0 7" fill="#22d3ee" />
                    </marker>
                    <marker
                      id="arrowhead-out"
                      markerWidth="10"
                      markerHeight="7"
                      refX="9"
                      refY="3.5"
                      orient="auto"
                    >
                      <polygon points="0 0, 10 3.5, 0 7" fill="#22d3ee" />
                    </marker>
                  </defs>

                  {/* F1 Inlet Arrow and Label */}
                  <line
                    x1="20"
                    y1="320"
                    x2="80"
                    y2="320"
                    stroke="#22d3ee"
                    strokeWidth="3"
                    markerEnd="url(#arrowhead-in)"
                  />
                  <text x="50" y="305" fill="#22d3ee" fontSize="14" textAnchor="middle">
                    F1
                  </text>
                  <text x="50" y="350" fill="#22d3ee" fontSize="16" textAnchor="middle">
                    {inflow.toFixed(0)} m³/h
                  </text>

                  {/* L1 Tank */}
                  <WaterTank x={90} y={220} width={100} height={180} volume={l1volume} label="L1" />

                  {/* Pipes from L1 to Stage 1 Pumps */}
                  <line
                    x1="190"
                    y1="380"
                    x2={(pumps.find((p) => p.id === '2.1')?.position.x ?? 390) - 60}
                    y2="380"
                    stroke="#475569"
                    strokeWidth="4"
                  />
                  <line
                    x1={(pumps.find((p) => p.id === '1.1')?.position.x ?? 330) - 60}
                    y1="160"
                    x2={(pumps.find((p) => p.id === '1.1')?.position.x ?? 330) - 60}
                    y2="380"
                    stroke="#475569"
                    strokeWidth="4"
                  />

                  {/* Stage 1 Pumps (1.1 - 1.4) */}
                  {pumps
                    .filter((p) => p.stage === 1)
                    .map((pump) => (
                      <g key={pump.id}>
                        <line
                          x1={pump.position.x - 60}
                          y1={pump.position.y}
                          x2={pump.position.x + 60}
                          y2={pump.position.y}
                          stroke="#475569"
                          strokeWidth="3"
                        />
                        <Pump
                          x={pump.position.x}
                          y={pump.position.y}
                          active={pump.active}
                          label={pump.label}
                          size={pump.size}
                        />
                      </g>
                    ))}

                  {/* Vertical pipe to L2 */}
                  <line
                    x1={(pumps.find((p) => p.id === '1.4')?.position.x ?? 390) + 60}
                    y1="160"
                    x2={(pumps.find((p) => p.id === '1.4')?.position.x ?? 390) + 60}
                    y2="341"
                    stroke="#475569"
                    strokeWidth="4"
                  />

                  {/* Stage 2 Pump vertical manifold */}
                  <line
                    x1={(pumps.find((p) => p.id === '2.4')?.position.x ?? 590) - 60}
                    y1={pumps.find((p) => p.id === '2.4')?.position.y ?? 200}
                    x2={(pumps.find((p) => p.id === '2.4')?.position.x ?? 590) - 60}
                    y2={pumps.find((p) => p.id === '2.1')?.position.y ?? 360}
                    stroke="#475569"
                    strokeWidth="4"
                  />

                  {/* Stage 2 Pumps (2.1 - 2.4) */}
                  {pumps
                    .filter((p) => p.stage === 2)
                    .map((pump) => (
                      <g key={pump.id}>
                        <line
                          x1={pump.position.x - 60}
                          y1={pump.position.y}
                          x2={pump.position.x + 60}
                          y2={pump.position.y}
                          stroke="#475569"
                          strokeWidth="3"
                        />
                        <Pump
                          x={pump.position.x}
                          y={pump.position.y}
                          active={pump.active}
                          label={pump.label}
                          size={pump.size}
                        />
                      </g>
                    ))}

                  {/* Pipe to L2 */}
                  <line
                    x1={(pumps.find((p) => p.id === '2.4')?.position.x ?? 590) + 60}
                    y1={pumps.find((p) => p.id === '1.4')?.position.y ?? 360}
                    x2={(pumps.find((p) => p.id === '2.4')?.position.x ?? 590) + 60}
                    y2={pumps.find((p) => p.id === '2.1')?.position.y ?? 360}
                    stroke="#475569"
                    strokeWidth="4"
                  />

                  <line
                    x1={(pumps.find((p) => p.id === '1.4')?.position.x ?? 390) + 60}
                    y1={pumps.find((p) => p.id === '1.4')?.position.y ?? 360}
                    x2="740"
                    y2={pumps.find((p) => p.id === '1.4')?.position.y ?? 360}
                    stroke="#475569"
                    strokeWidth="4"
                  />

                  {/* L2 Tank */}
                  <WaterTank x={740} y={50} width={100} height={150} volume={l2volume} label="L2" />

                  {/* F2 Outlet Arrow and Label */}
                  <line
                    x1="840"
                    y1="125"
                    x2="900"
                    y2="125"
                    stroke="#22d3ee"
                    strokeWidth="3"
                    markerEnd="url(#arrowhead-out)"
                  />
                  <text x="870" y="110" fill="#22d3ee" fontSize="14" textAnchor="middle">
                    F2
                  </text>
                </svg>
              </div>

              {/* Data Chart */}
              <div className="mt-6">
                <DataChart chartData={chartData} currentTime={chartData[currentIndex]?.time} />
              </div>
            </>
          )}
        </div>

        {/* Right Sidebar */}
        <div className="space-y-6">
          {/* System Status */}
          <div className="bg-slate-800 rounded-lg border border-slate-700 p-6">
            <h2 className="text-slate-200 mb-4">System Status</h2>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Total Pump Flow Rate</span>
                <span className="text-cyan-400">
                  {(
                    pumps.filter((p) => p.size === 'small' && p.active).length * smallPumpFlowRate +
                    pumps.filter((p) => p.size === 'large' && p.active).length * largePumpFlowRate
                  ).toFixed(0)}{' '}
                  m³/h
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Total Power</span>
                <span className="text-cyan-400">
                  {pumps.reduce((sum, p) => sum + p.power, 0).toFixed(1)} kW
                </span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Electricity Price</span>
                <span className="text-cyan-400">{electricityPrice.toFixed(4)} €/kWh</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-slate-400">Time Step</span>
                <span className="text-cyan-400">
                  {currentIndex + 1} / {chartData.length}
                </span>
              </div>
            </div>
          </div>

          {/* Pump Control Panel */}
          {schedule && <PumpControlPanel pumps={pumps} />}
        </div>
      </div>
    </div>
  );
}
