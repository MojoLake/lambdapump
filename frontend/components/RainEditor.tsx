'use client';

import { useRef, useState, useEffect, PointerEvent } from 'react';

export interface RainEditorProps {
  onValuesChange?: (values: number[]) => void;
}

export function RainEditor({ onValuesChange }: RainEditorProps) {
  const [values, setValues] = useState<number[]>(new Array(96).fill(0));
  const [isDrawing, setIsDrawing] = useState(false);
  const [hasDrawn, setHasDrawn] = useState(false);
  const svgRef = useRef<SVGSVGElement>(null);
  const lastIndexRef = useRef<number>(-1);

  // Notify parent of value changes after state updates complete
  useEffect(() => {
    onValuesChange?.(values);
  }, [values, onValuesChange]);

  const VIEWBOX_WIDTH = 800;
  const VIEWBOX_HEIGHT = 400;
  const NUM_POINTS = 96;
  const MAX_INDEX = NUM_POINTS - 1;

  const updateValue = (e: PointerEvent<SVGSVGElement>) => {
    if (!svgRef.current) return;

    const rect = svgRef.current.getBoundingClientRect();

    // Compute the actual drawn area inside the SVG rect (handles letterboxing)
    const scale = Math.min(rect.width / VIEWBOX_WIDTH, rect.height / VIEWBOX_HEIGHT);
    const drawWidth = VIEWBOX_WIDTH * scale;
    const drawHeight = VIEWBOX_HEIGHT * scale;

    const offsetX = (rect.width - drawWidth) / 2;
    const offsetY = (rect.height - drawHeight) / 2;

    const x = e.clientX - rect.left - offsetX;
    const y = e.clientY - rect.top - offsetY;

    // If outside the actual drawn area, ignore
    if (x < 0 || x > drawWidth || y < 0 || y > drawHeight) return;

    const normX = x / drawWidth;
    const normY = y / drawHeight;

    const index = Math.min(MAX_INDEX, Math.floor(normX * NUM_POINTS));

    // 0 at bottom, 1 at top
    const rawIntensity = 1 - normY;
    const intensity = Math.max(0, Math.min(1, rawIntensity));

    setValues((prevValues) => {
      const newValues = [...prevValues];

      if (lastIndexRef.current >= 0 && lastIndexRef.current !== index) {
        const startIdx = Math.min(lastIndexRef.current, index);
        const endIdx = Math.max(lastIndexRef.current, index);
        const startIntensity = prevValues[lastIndexRef.current];

        for (let i = startIdx; i <= endIdx; i++) {
          const t = (i - startIdx) / (endIdx - startIdx || 1);
          newValues[i] = startIntensity + t * (intensity - startIntensity);
        }
      } else {
        newValues[index] = intensity;
      }

      lastIndexRef.current = index;
      return newValues;
    });
  };

  const handlePointerDown = (e: PointerEvent<SVGSVGElement>) => {
    setIsDrawing(true);
    setHasDrawn(true);
    lastIndexRef.current = -1;
    if (svgRef.current) {
      svgRef.current.setPointerCapture(e.pointerId);
    }
    updateValue(e);
  };

  const handlePointerMove = (e: PointerEvent<SVGSVGElement>) => {
    if (!isDrawing) return;
    updateValue(e);
  };

  const handlePointerUp = (e: PointerEvent<SVGSVGElement>) => {
    setIsDrawing(false);
    lastIndexRef.current = -1;
    if (svgRef.current) {
      svgRef.current.releasePointerCapture(e.pointerId);
    }
  };

  const handlePointerLeave = (e: PointerEvent<SVGSVGElement>) => {
    // This is mostly redundant with pointer capture but harmless
    if (isDrawing) {
      setIsDrawing(false);
      lastIndexRef.current = -1;
      if (svgRef.current) {
        svgRef.current.releasePointerCapture(e.pointerId);
      }
    }
  };

  const generatePath = () => {
    const points = values.map((value, index) => {
      const x = (index / MAX_INDEX) * VIEWBOX_WIDTH;
      const y = VIEWBOX_HEIGHT - value * VIEWBOX_HEIGHT;
      return `${x},${y}`;
    });
    return `M ${points.join(' L ')}`;
  };

  const generateGridLines = () => {
    const lines = [];
    for (let hour = 0; hour <= 24; hour++) {
      const x = (hour / 24) * VIEWBOX_WIDTH;
      lines.push(
        <line
          key={hour}
          x1={x}
          y1={0}
          x2={x}
          y2={VIEWBOX_HEIGHT}
          stroke="currentColor"
          strokeWidth="1"
          opacity="0.06"
        />
      );
    }
    return lines;
  };

  const generateHintPath = () => {
    // Create a wavy sample path showing varied rain intensity
    const points: string[] = [];
    const segments = 96;

    for (let i = 0; i <= segments; i++) {
      const t = i / segments;
      const x = t * VIEWBOX_WIDTH;

      // Create an interesting rain pattern with multiple peaks
      const wave1 = Math.sin(t * Math.PI * 2) * 0.15;
      const wave2 = Math.sin(t * Math.PI * 4 + 1) * 0.1;
      const wave3 = Math.sin(t * Math.PI * 1.5) * 0.2;

      // Base intensity around 0.4-0.5 with variations
      const intensity = 0.45 + wave1 + wave2 + wave3;
      const clampedIntensity = Math.max(0.1, Math.min(0.8, intensity));

      const y = VIEWBOX_HEIGHT - clampedIntensity * VIEWBOX_HEIGHT;
      points.push(`${x},${y}`);
    }

    return `M ${points.join(' L ')}`;
  };

  return (
    <div className="w-full">
      <div className="relative w-full rounded-2xl bg-gradient-to-br from-sky-500/40 via-slate-900 to-slate-950 p-[1px] shadow-xl shadow-sky-500/20 transition-transform duration-300 hover:scale-[1.01]">
        <div className="relative rounded-2xl bg-slate-950/80 border border-white/10 backdrop-blur-sm overflow-hidden group">
          <svg
            ref={svgRef}
            viewBox={`0 0 ${VIEWBOX_WIDTH} ${VIEWBOX_HEIGHT}`}
            className="w-full aspect-[2/1] max-h-80 cursor-crosshair touch-none text-slate-500"
            onPointerDown={handlePointerDown}
            onPointerMove={handlePointerMove}
            onPointerUp={handlePointerUp}
            onPointerLeave={handlePointerLeave}
            style={{ touchAction: 'none' }}
          >
            <defs>
              <linearGradient id="rainStroke" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#38bdf8" />
                <stop offset="100%" stopColor="#6366f1" />
              </linearGradient>
              <linearGradient id="rainFill" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="rgba(56,189,248,0.35)" />
                <stop offset="100%" stopColor="rgba(15,23,42,0.2)" />
              </linearGradient>
              <linearGradient id="hintTextGradient" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0%" stopColor="#7dd3fc" />
                <stop offset="50%" stopColor="#e0f2fe" />
                <stop offset="100%" stopColor="#a5b4fc" />
              </linearGradient>
              <style>
                {`
                  @keyframes dashAnimation {
                    to {
                      stroke-dashoffset: -100;
                    }
                  }
                `}
              </style>
            </defs>

            {/* Grid */}
            <g className="text-slate-600">
              {generateGridLines()}
              {[0, 0.25, 0.5, 0.75, 1].map((value) => (
                <line
                  key={value}
                  x1={0}
                  y1={VIEWBOX_HEIGHT - value * VIEWBOX_HEIGHT}
                  x2={VIEWBOX_WIDTH}
                  y2={VIEWBOX_HEIGHT - value * VIEWBOX_HEIGHT}
                  stroke="currentColor"
                  strokeWidth="1"
                  opacity="0.08"
                />
              ))}
            </g>

            {/* Base line */}
            <line
              x1={0}
              y1={VIEWBOX_HEIGHT}
              x2={VIEWBOX_WIDTH}
              y2={VIEWBOX_HEIGHT}
              stroke="currentColor"
              strokeWidth="2"
              className="text-slate-700"
              opacity="0.8"
            />

            {/* Hint overlay - fades out after first draw */}
            <g
              opacity={hasDrawn ? 0 : 0.5}
              style={{
                transition: 'opacity 600ms ease-out',
                pointerEvents: 'none',
              }}
            >
              {/* Animated dotted hint path */}
              <path
                d={generateHintPath()}
                fill="none"
                stroke="#94a3b8"
                strokeWidth="2.5"
                strokeDasharray="8 6"
                strokeLinecap="round"
                strokeLinejoin="round"
                style={{
                  animation: 'dashAnimation 3s linear infinite',
                }}
              />

              {/* "Draw your own" text */}
              <text
                x={VIEWBOX_WIDTH / 2}
                y={50}
                textAnchor="middle"
                dominantBaseline="middle"
                style={{
                  fontSize: '32px',
                  fontWeight: '600',
                  fill: 'url(#hintTextGradient)',
                  letterSpacing: '0.05em',
                }}
              >
                Draw your own
              </text>
            </g>

            {/* Data path */}
            <path
              d={generatePath()}
              fill="none"
              stroke="url(#rainStroke)"
              strokeWidth="3"
              strokeLinecap="round"
              strokeLinejoin="round"
              className="transition-[filter,stroke-width] duration-300 [filter:drop-shadow(0_0_8px_rgba(56,189,248,0.8))] group-hover:[filter:drop-shadow(0_0_16px_rgba(56,189,248,1))]"
            />

            {/* Filled area */}
            <path
              d={`${generatePath()} L ${VIEWBOX_WIDTH},${VIEWBOX_HEIGHT} L 0,${VIEWBOX_HEIGHT} Z`}
              fill="url(#rainFill)"
            />
          </svg>
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between text-[0.7rem] text-slate-400">
        <span className="px-2 py-0.5 rounded-full bg-slate-950 border border-slate-700/70 text-slate-100">
          Rain intensity over 24h
        </span>
      </div>
    </div>
  );
}
