'use client';

import React, { useMemo } from 'react';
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
  currentIndex: number;
}

export const PumpCountChart = React.memo(function PumpCountChart({
  chartData,
  currentTime,
  currentIndex,
}: PumpCountChartProps) {
  // Calculate clip width percentage for sweep reveal effect
  const clipWidthPercent = useMemo(() => {
    if (chartData.length === 0) return 0;
    return ((currentIndex + 1) / chartData.length) * 100;
  }, [chartData.length, currentIndex]);

  const clipPathId = 'pumpCountChartClip';

  return (
    <div className="w-full" style={{ height: '180px', minHeight: '180px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={chartData} margin={{ top: 10, right: 20, left: 20, bottom: 5 }}>
          <defs>
            <clipPath id={clipPathId}>
              <rect x="0" y="0" width={`${clipWidthPercent}%`} height="100%" />
            </clipPath>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
          <XAxis
            dataKey="time"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
          />
          <YAxis
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
            domain={[0, 8]}
            label={{
              value: 'Active Pumps',
              angle: -90,
              position: 'insideLeft',
              style: { textAnchor: 'middle', fill: '#94a3b8', fontSize: '12px' },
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
            stroke="#ef4444"
            strokeWidth={2}
            dot={false}
            name="Active Pumps"
            isAnimationActive={false}
            clipPath={`url(#${clipPathId})`}
          />
          {currentTime && (
            <ReferenceLine x={currentTime} stroke="#ffffff" strokeWidth={2} />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
});

