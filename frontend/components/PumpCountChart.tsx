'use client';

import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  ReferenceLine,
} from 'recharts';

interface ChartDataPoint {
  time: string;
  flow: number;
  price: number;
  pumpCount: number;
}

interface PumpCountChartProps {
  chartData: ChartDataPoint[];
  currentTime?: string;
  /** Optional: reveal data up to this index for animation sync */
  revealUpToIndex?: number;
}

// Same shape, but pumpCount can be null while revealing
type AnimatedChartDataPoint = {
  time: string;
  flow: number;
  price: number;
  pumpCount: number | null;
};

export function PumpCountChart({ chartData, currentTime, revealUpToIndex }: PumpCountChartProps) {
  // Use revealUpToIndex if provided, otherwise show all data
  const effectiveRevealIndex =
    revealUpToIndex !== undefined ? revealUpToIndex + 1 : chartData.length;

  // Derive animated data from effectiveRevealIndex
  const animatedData: AnimatedChartDataPoint[] = chartData.map((d, idx) => ({
    time: d.time,
    flow: d.flow,
    price: d.price,
    pumpCount: idx < effectiveRevealIndex ? d.pumpCount : null,
  }));

  return (
    <div className="w-full h-[200px] md:h-[180px]" style={{ minHeight: '180px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={animatedData} margin={{ top: 10, right: 20, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
          <XAxis
            dataKey="time"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
          />
          <YAxis
            yAxisId="left"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
            domain={[0, 5]}
            label={{
              value: 'Active Pumps',
              angle: -90,
              position: 'insideLeft',
              style: { textAnchor: 'middle', fill: '#ef4444', fontSize: '12px' },
            }}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={false}
            domain={[0, 5]}
            label={{
              value: 'Active Pumps',
              angle: 90,
              position: 'insideRight',
              style: { textAnchor: 'middle', fill: '#ef4444', fontSize: '12px' },
            }}
          />
          <Tooltip
            contentStyle={{
              backgroundColor: '#1e293b',
              border: '1px solid #475569',
              borderRadius: '0.5rem',
              color: '#e2e8f0',
            }}
            cursor={{ stroke: '#475569' }}
          />
          <Line
            type="monotone"
            dataKey="pumpCount"
            yAxisId="left"
            stroke="#ef4444"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            connectNulls={false}
            name="Active Pumps"
          />
          {currentTime && (
            <ReferenceLine x={currentTime} yAxisId="left" stroke="#ffffff" strokeWidth={2} />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
