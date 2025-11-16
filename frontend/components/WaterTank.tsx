import { MaxL1Volume } from '@/lib/simulationConstants';

interface WaterTankProps {
  x: number;
  y: number;
  width: number;
  height: number;
  volume: number;
  label: string;
}

export function WaterTank({ x, y, width, height, volume, label }: WaterTankProps) {
  const waterHeight = (volume / MaxL1Volume) * height;
  const waterY = y + height - waterHeight;

  // Color based on volume
  const getWaterColor = () => {
    if (volume / MaxL1Volume > 0.8) return '#ef4444'; // red
    if (volume / MaxL1Volume > 0.6) return '#eab308'; // yellow
    return '#06b6d4'; // cyan
  };

  return (
    <g>
      {/* Tank outline */}
      <rect
        x={x}
        y={y}
        width={width}
        height={height}
        fill="none"
        stroke="#475569"
        strokeWidth="3"
      />

      {/* Water fill */}
      <rect
        x={x}
        y={waterY}
        width={width}
        height={waterHeight}
        fill={getWaterColor()}
        opacity="0.6"
      />

      {/* Water surface */}
      <line
        x1={x}
        y1={waterY}
        x2={x + width}
        y2={waterY}
        stroke={getWaterColor()}
        strokeWidth="2"
      />

      {/* Label with volume */}
      <text x={x + width / 2} y={y + height + 25} fill="#94a3b8" fontSize="14" textAnchor="middle">
        {label}
      </text>
      <text
        x={x + width / 2}
        y={y + height + 45}
        fill={getWaterColor()}
        fontSize="16"
        textAnchor="middle"
      >
        {volume.toFixed(0)} m³
      </text>
    </g>
  );
}
