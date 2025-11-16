import React from 'react';

interface PumpProps {
  x: number;
  y: number;
  active: boolean;
  label: string;
  size: 'small' | 'large';
}

export function Pump({ x, y, active, label, size }: PumpProps) {
  const color = active ? '#10b981' : '#475569';
  const glowColor = active ? '#10b981' : 'none';

  // Size-based dimensions
  const bodyRadius = size === 'large' ? 18 : 12;
  const glowRadius = size === 'large' ? 22 : 15;
  const glowRadiusMax = size === 'large' ? 26 : 18;
  const bladeLength = size === 'large' ? 10 : 7;
  const bladeOffset = size === 'large' ? 7 : 5;
  const strokeWidth = size === 'large' ? 3 : 2;
  const glowStrokeWidth = size === 'large' ? 2 : 1.5;

  return (
    <g>
      {/* Pump circle with glow effect */}
      {active && (
        <circle
          cx={x}
          cy={y}
          r={glowRadius}
          fill="none"
          stroke={glowColor}
          strokeWidth={glowStrokeWidth}
          opacity="0.3"
        >
          <animate
            attributeName="r"
            values={`${glowRadius};${glowRadiusMax};${glowRadius}`}
            dur="2s"
            repeatCount="indefinite"
          />
          <animate attributeName="opacity" values="0.3;0.1;0.3" dur="2s" repeatCount="indefinite" />
        </circle>
      )}

      {/* Pump body */}
      <circle
        cx={x}
        cy={y}
        r={bodyRadius}
        fill={active ? '#064e3b' : '#1e293b'}
        stroke={color}
        strokeWidth={strokeWidth}
      />

      {/* Pump impeller blades */}
      <g opacity={active ? '1' : '0.3'}>
        {active && (
          <animateTransform
            attributeName="transform"
            attributeType="XML"
            type="rotate"
            from={`0 ${x} ${y}`}
            to={`360 ${x} ${y}`}
            dur="2s"
            repeatCount="indefinite"
          />
        )}
        <line
          x1={x}
          y1={y - bladeLength}
          x2={x}
          y2={y + bladeLength}
          stroke={color}
          strokeWidth={strokeWidth}
        />
        <line
          x1={x - bladeLength}
          y1={y}
          x2={x + bladeLength}
          y2={y}
          stroke={color}
          strokeWidth={strokeWidth}
        />
        <line
          x1={x - bladeOffset}
          y1={y - bladeOffset}
          x2={x + bladeOffset}
          y2={y + bladeOffset}
          stroke={color}
          strokeWidth={strokeWidth}
        />
        <line
          x1={x - bladeOffset}
          y1={y + bladeOffset}
          x2={x + bladeOffset}
          y2={y - bladeOffset}
          stroke={color}
          strokeWidth={strokeWidth}
        />
      </g>

      {/* Label */}
      <text
        x={x + (size === 'large' ? 29 : 22)}
        y={y - (size === 'large' ? 15 : 12)}
        fill="#94a3b8"
        fontSize="12"
        textAnchor="middle"
      >
        {label}
      </text>
    </g>
  );
}
