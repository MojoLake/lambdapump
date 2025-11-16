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
  // Only show data up to current index (progressive reveal)
  const visibleData = useMemo(() => {
    return chartData.slice(0, currentIndex + 1);
  }, [chartData, currentIndex]);

  // Get the full time range for fixed domain
  const timeRange = useMemo(() => {
    if (chartData.length === 0) return undefined;
    return [chartData[0].time, chartData[chartData.length - 1].time];
  }, [chartData]);

  return (
    <div className="w-full" style={{ height: '180px', minHeight: '180px' }}>
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={visibleData} margin={{ top: 10, right: 20, left: 20, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#475569" />
          <XAxis
            dataKey="time"
            stroke="#94a3b8"
            style={{ fontSize: '12px' }}
            tick={{ fill: '#94a3b8' }}
            domain={timeRange}
            type="category"
            allowDataOverflow={true}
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
          />
          {currentTime && (
            <ReferenceLine x={currentTime} yAxisId="left" stroke="#ffffff" strokeWidth={2} />
          )}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
});
