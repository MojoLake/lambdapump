'use client';

import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';

export interface ChartDataPoint {
  time: string;
  flow: number;
  price: number;
  pumpCount: number;
}

export interface DataChartProps {
  chartData: ChartDataPoint[];
  currentTime?: string;
  /** Optional: reveal data up to this index for animation sync */
  revealUpToIndex?: number;
}

// Same shape, but numbers can be null while revealing
type AnimatedChartDataPoint = {
  time: string;
  flow: number | null;
  price: number | null;
};

export const DataChart: React.FC<DataChartProps> = ({
  chartData,
  currentTime,
  revealUpToIndex,
}) => {
  // Use revealUpToIndex if provided, otherwise show all data
  const effectiveRevealIndex =
    revealUpToIndex !== undefined ? revealUpToIndex + 1 : chartData.length;

  // Derive animated data from effectiveRevealIndex
  const animatedData: AnimatedChartDataPoint[] = chartData.map((d, idx) => ({
    time: d.time,
    flow: idx < effectiveRevealIndex ? d.flow : null,
    price: idx < effectiveRevealIndex ? d.price : null,
  }));

  const currentTimePoint = currentTime ? chartData.find((d) => d.time === currentTime) : undefined;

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
            label={{
              value: 'Inflow',
              angle: -90,
              position: 'insideLeft',
              style: { textAnchor: 'middle', fill: '#22d3ee', fontSize: '12px' },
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
              dx: 15,
              style: { textAnchor: 'middle', fill: '#ffff00', fontSize: '12px' },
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
          {currentTimePoint && (
            <ReferenceLine
              x={currentTimePoint.time}
              yAxisId="left"
              stroke="#ffffff"
              strokeWidth={2}
            />
          )}
          <Line
            type="monotone"
            dataKey="flow"
            yAxisId="left"
            stroke="#22d3ee"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            connectNulls={false}
            name="Flow Rate"
          />
          <Line
            type="monotone"
            dataKey="price"
            yAxisId="right"
            stroke="#ffff00"
            strokeWidth={2}
            dot={false}
            isAnimationActive={false}
            connectNulls={false}
            name="Price (€/kWh)"
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};
