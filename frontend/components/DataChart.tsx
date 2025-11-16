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

interface DataChartProps {
  chartData: ChartDataPoint[];
  currentTime?: string;
  currentIndex: number;
}

export const DataChart = React.memo(function DataChart({
  chartData,
  currentTime,
  currentIndex,
}: DataChartProps) {
  // Calculate clip width percentage for sweep reveal effect
  const clipWidthPercent = useMemo(() => {
    if (chartData.length === 0) return 0;
    return ((currentIndex + 1) / chartData.length) * 100;
  }, [chartData.length, currentIndex]);

  const clipPathId = 'dataChartClip';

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
            yAxisId="left"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
            label={{
              value: 'Inflow',
              angle: -90,
              position: 'insideLeft',
              style: { textAnchor: 'middle', fill: '#94a3b8', fontSize: '12px' },
            }}
          />
          <YAxis
            yAxisId="right"
            orientation="right"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
            label={{
              value: 'Price (€/kWh)',
              angle: 90,
              position: 'insideRight',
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
            dataKey="flow"
            yAxisId="left"
            stroke="#22d3ee"
            strokeWidth={2}
            dot={false}
            name="Flow Rate"
            isAnimationActive={false}
            clipPath={`url(#${clipPathId})`}
          />
          <Line
            type="monotone"
            dataKey="price"
            yAxisId="right"
            stroke="#ffff00"
            strokeWidth={2}
            dot={false}
            name="Price (€/kWh)"
            isAnimationActive={false}
            clipPath={`url(#${clipPathId})`}
          />
          {currentTime && (
            <ReferenceLine x={currentTime} yAxisId="left" stroke="#ffffff" strokeWidth={2} />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
});
