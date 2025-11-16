'use client';

import React, { useState, useEffect } from 'react';
import { WaterTank } from '@/components/WaterTank';
import { Pump } from '@/components/Pump';
import { PumpControlPanel } from '@/components/PumpControlPanel';
import { AIExplanationPanel } from '@/components/AIExplanationPanel';
import { DataChart } from '@/components/DataChart';
import { PumpCountChart } from '@/components/PumpCountChart';
import { RotateCcw, Pencil } from 'lucide-react';
import { Card, CardContent } from '@/components/ui/card';
import {
  smallPumpFlowRate,
  largePumpFlowRate,
  smallPumpBasePower,
  largePumpBasePower,
} from '@/lib/simulationConstants';
import type { PumpData, Schedule } from '@/types/simulation';
import { getInitialPumps } from '@/lib/pumpConfiguration';
import { useChartData } from '@/hooks/useChartData';
import { useWaterSimulation } from '@/hooks/useWaterSimulation';

export default function SimulationPage() {
  // State for backend schedule
  const [schedule, setSchedule] = useState<Schedule | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Pump state
  const [pumps, setPumps] = useState<PumpData[]>(getInitialPumps());

  // Use custom hooks for chart data and water simulation
  const { chartData, currentIndex, inflow, electricityPrice, setCurrentIndex } =
    useChartData(schedule);

  const { l1volume, l2volume, cumulativeMoneySaved, resetSimulation } = useWaterSimulation({
    inflow,
    pumps,
    electricityPrice,
    currentIndex,
    chartData,
    schedule,
  });

  // Load schedule from sessionStorage on mount
  useEffect(() => {
    const storedData = sessionStorage.getItem('decision24_plan');
    if (storedData) {
      try {
        const parsedSchedule = JSON.parse(storedData);
        setSchedule(parsedSchedule);
        setCurrentIndex(0);
      } catch (err) {
        setError('Failed to load simulation data');
        console.error('Error loading simulation data:', err);
      }
    } else {
      setError('No simulation data found. Please start from Zeus page.');
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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

  const handleRestart = () => {
    setCurrentIndex(0);
    resetSimulation();
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden p-4 md:p-8">
      {/* background glows */}
      <div className="pointer-events-none absolute inset-0" style={{ zIndex: -10 }}>
        <div className="absolute -top-32 -left-24 h-72 w-72 rounded-full bg-sky-500/30 blur-3xl" />
        <div className="absolute top-1/2 -right-24 h-80 w-80 rounded-full bg-indigo-600/25 blur-3xl" />
        <div className="absolute bottom-[-10rem] left-1/3 h-72 w-72 rounded-full bg-cyan-400/20 blur-3xl" />
      </div>

      {/* gradient frame around card */}
      <div className="w-full max-w-[1800px] rounded-3xl bg-gradient-to-br from-sky-500/40 via-slate-900 to-slate-950 p-[1px] shadow-xl shadow-sky-500/20">
        <Card className="rounded-3xl bg-slate-950/85 border border-white/10 backdrop-blur-xl">
          <CardContent className="pt-4 px-6 pb-6 md:pt-4 md:px-8 md:pb-8 space-y-6">
            {/* Header */}
            {/* <div className="flex flex-col gap-2"> */}
            {/* <div className="flex items-center justify-between gap-4"> */}
            {/* <div className="flex items-center gap-4"> */}
            {/* Lambda Logo */}
            {/* <svg width="48" height="48" viewBox="0 0 48 48" className="drop-shadow-lg">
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
                  </svg> */}
            {/* <h1 className="text-slate-100 text-4xl">λpump</h1> */}
            {/* </div> */}
            {/* </div> */}
            {/* <p className="text-slate-400">
                Wastewater pump network - Dashboard for real-time monitoring and system control
              </p> */}
            {/* </div> */}

            <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
              {/* Main Simulation Area */}
              <div className="xl:col-span-2 bg-slate-900/50 rounded-lg border border-white/10 pt-8 px-8 pb-2 relative">
                {/* Money Saved Indicator - Overlay */}
                <div className="absolute top-4 left-4 z-10 flex flex-col items-start border-2 border-green-400 rounded-lg p-2 md:p-4 min-w-[160px] md:min-w-[200px] bg-slate-900/90 backdrop-blur-sm">
                  <div className="text-green-400 text-xs md:text-sm font-medium mb-1">
                    Money saved (24h)
                  </div>
                  <div className="text-green-400 text-xl md:text-3xl font-bold">
                    {cumulativeMoneySaved >= 0
                      ? `${cumulativeMoneySaved.toFixed(2)} €`
                      : `-${Math.abs(cumulativeMoneySaved).toFixed(2)} €`}
                  </div>
                </div>

                {/* Action Buttons - Overlay */}
                {schedule && (
                  <div className="absolute top-20 right-4 md:top-2 md:right-4 z-10 flex flex-col md:flex-row gap-2 bg-slate-900/90 backdrop-blur-sm rounded-lg p-2">
                    <button
                      onClick={handleRestart}
                      className="flex items-center gap-1 md:gap-2 px-3 py-1.5 md:px-4 md:py-2 text-sm md:text-base bg-cyan-600 text-white rounded-lg transition-all duration-200 font-medium cursor-pointer shadow-md hover:bg-cyan-500 hover:shadow-xl hover:brightness-110 active:brightness-90"
                    >
                      <RotateCcw className="w-4 h-4" />
                      Restart
                    </button>
                    <a
                      href="/zeus"
                      className="flex items-center gap-1 md:gap-2 px-3 py-1.5 md:px-4 md:py-2 text-sm md:text-base bg-cyan-600 !text-white rounded-lg transition-all duration-200 font-medium cursor-pointer shadow-md hover:bg-cyan-500 hover:shadow-xl hover:brightness-110 active:brightness-90"
                    >
                      <Pencil className="w-4 h-4" />
                      Redraw
                    </a>
                  </div>
                )}

                {error && (
                  <div className="mb-4 p-4 bg-red-900/20 border border-red-500 rounded-lg text-red-400">
                    <div className="text-center">
                      <p className="mb-2">{error}</p>
                      <a href="/zeus" className="text-cyan-400 hover:text-cyan-300 underline">
                        Go to Zeus page
                      </a>
                    </div>
                  </div>
                )}

                {!schedule && !error && (
                  <div className="flex items-center justify-center h-96 text-slate-400">
                    <div className="text-center">
                      <RotateCcw className="w-16 h-16 mx-auto mb-4 opacity-50 animate-spin" />
                      <p>Loading simulation data...</p>
                    </div>
                  </div>
                )}

                {schedule && (
                  <>
                    {/* SVG Simulation */}
                    <div className="bg-slate-850 rounded-lg p-0 relative">
                      <svg
                        width="100%"
                        height="400"
                        viewBox="0 0 1000 500"
                        className="bg-slate-900 rounded md:h-[500px]"
                        preserveAspectRatio="xMidYMid meet"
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
                        <WaterTank
                          x={90}
                          y={220}
                          width={100}
                          height={180}
                          volume={l1volume}
                          label="L1"
                        />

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
                        <WaterTank
                          x={740}
                          y={50}
                          width={100}
                          height={150}
                          volume={l2volume}
                          label="L2"
                        />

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
                    <div className="mt-2">
                      <DataChart
                        chartData={chartData}
                        currentTime={chartData[currentIndex]?.time}
                        revealUpToIndex={currentIndex}
                      />
                    </div>
                    {/* Pump Count Chart */}
                    <div className="mt-2">
                      <PumpCountChart
                        chartData={chartData}
                        currentTime={chartData[currentIndex]?.time}
                        revealUpToIndex={currentIndex}
                      />
                    </div>
                  </>
                )}
              </div>

              {/* Right Sidebar */}
              <div className="space-y-6">
                {/* System Status */}
                <div className="bg-slate-900/50 rounded-lg border border-white/10 p-6">
                  <h2 className="text-slate-200 mb-4">System Status</h2>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-slate-400">Total Pump Flow Rate</span>
                      <span className="text-cyan-400">
                        {(
                          pumps.filter((p) => p.size === 'small' && p.active).length *
                            smallPumpFlowRate +
                          pumps.filter((p) => p.size === 'large' && p.active).length *
                            largePumpFlowRate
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

                {/* AI Decision Explanation */}
                {schedule && <AIExplanationPanel explanation={schedule.reasoning} />}

                {/* Pump Control Panel */}
                {schedule && <PumpControlPanel pumps={pumps} />}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
