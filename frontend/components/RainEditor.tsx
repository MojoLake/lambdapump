'use client';

import { useRef, useState, PointerEvent } from 'react';

export interface RainEditorProps {
  onValuesChange?: (values: number[]) => void;
}

export function RainEditor({ onValuesChange }: RainEditorProps) {
  const [values, setValues] = useState<number[]>(new Array(96).fill(0));
  const [isDrawing, setIsDrawing] = useState(false);
  const svgRef = useRef<SVGSVGElement>(null);
  const lastIndexRef = useRef<number>(-1);

  const updateValue = (clientX: number, clientY: number) => {
    if (!svgRef.current) return;

    const rect = svgRef.current.getBoundingClientRect();
    const x = clientX - rect.left;
    const y = clientY - rect.top;

    // Clamp to bounds
    const clampedX = Math.max(0, Math.min(x, rect.width));
    const clampedY = Math.max(0, Math.min(y, rect.height));

    // Map x to index (0-95)
    const index = Math.floor((clampedX / rect.width) * 96);

    // Map y to intensity (0-1, inverted because SVG y starts at top)
    const intensity = 1 - clampedY / rect.height;

    setValues((prevValues) => {
      const newValues = [...prevValues];

      // Interpolate if we skipped indices
      if (lastIndexRef.current >= 0 && lastIndexRef.current !== index) {
        const startIdx = Math.min(lastIndexRef.current, index);
        const endIdx = Math.max(lastIndexRef.current, index);
        const startIntensity = prevValues[lastIndexRef.current];

        for (let i = startIdx; i <= endIdx; i++) {
          const t = (i - startIdx) / (endIdx - startIdx);
          newValues[i] = startIntensity + t * (intensity - startIntensity);
        }
      } else {
        newValues[index] = intensity;
      }

      lastIndexRef.current = index;
      onValuesChange?.(newValues);
      return newValues;
    });
  };

  const handlePointerDown = (e: PointerEvent<SVGSVGElement>) => {
    setIsDrawing(true);
    lastIndexRef.current = -1;
    updateValue(e.clientX, e.clientY);
  };

  const handlePointerMove = (e: PointerEvent<SVGSVGElement>) => {
    if (!isDrawing) return;
    updateValue(e.clientX, e.clientY);
  };

  const handlePointerUp = () => {
    setIsDrawing(false);
    lastIndexRef.current = -1;
  };

  const handlePointerLeave = () => {
    if (isDrawing) {
      setIsDrawing(false);
      lastIndexRef.current = -1;
    }
  };

  // Generate SVG path from values
  const generatePath = () => {
    const width = 800;
    const height = 400;
    const points = values.map((value, index) => {
      const x = (index / 95) * width;
      const y = height - value * height;
      return `${x},${y}`;
    });
    return `M ${points.join(' L ')}`;
  };

  // Generate grid lines for hours
  const generateGridLines = () => {
    const lines = [];
    for (let hour = 0; hour <= 24; hour++) {
      const x = (hour / 24) * 800;
      lines.push(
        <line
          key={hour}
          x1={x}
          y1={0}
          x2={x}
          y2={400}
          stroke="currentColor"
          strokeWidth="1"
          opacity="0.1"
        />
      );
    }
    return lines;
  };

  return (
    <div className="w-full">
      <div className="relative w-full bg-gray-50 dark:bg-gray-900 border-2 border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
        <svg
          ref={svgRef}
          viewBox="0 0 800 400"
          className="w-full h-auto cursor-crosshair touch-none"
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerLeave={handlePointerLeave}
          style={{ touchAction: 'none' }}
        >
          {/* Grid lines */}
          <g className="text-gray-300 dark:text-gray-700">
            {generateGridLines()}
            {/* Horizontal lines for intensity */}
            {[0, 0.25, 0.5, 0.75, 1].map((value) => (
              <line
                key={value}
                x1={0}
                y1={400 - value * 400}
                x2={800}
                y2={400 - value * 400}
                stroke="currentColor"
                strokeWidth="1"
                opacity="0.1"
              />
            ))}
          </g>

          {/* Base line at y=400 */}
          <line
            x1={0}
            y1={400}
            x2={800}
            y2={400}
            stroke="currentColor"
            strokeWidth="2"
            className="text-blue-500"
            opacity="0.3"
          />

          {/* Data path */}
          <path
            d={generatePath()}
            fill="none"
            stroke="currentColor"
            strokeWidth="3"
            strokeLinecap="round"
            strokeLinejoin="round"
            className="text-blue-600 dark:text-blue-400"
          />

          {/* Filled area under the curve */}
          <path
            d={`${generatePath()} L 800,400 L 0,400 Z`}
            fill="currentColor"
            className="text-blue-500 opacity-20"
          />
        </svg>
      </div>

      {/* Labels */}
      <div className="flex justify-between mt-2 text-xs text-gray-500">
        <span>0h</span>
        <span>6h</span>
        <span>12h</span>
        <span>18h</span>
        <span>24h</span>
      </div>
    </div>
  );
}
