'use client';

import { useEffect, useState } from 'react';

interface SimulationOverlayProps {
  onCancel?: () => void;
}

export function SimulationOverlay({ onCancel }: SimulationOverlayProps) {
  const [lightningFlash, setLightningFlash] = useState(false);
  const [dots, setDots] = useState('');

  useEffect(() => {
    // Random lightning flashes
    const flashInterval = setInterval(() => {
      if (Math.random() > 0.7) {
        setLightningFlash(true);
        setTimeout(() => setLightningFlash(false), 150);
      }
    }, 2000);

    // Animated dots
    const dotsInterval = setInterval(() => {
      setDots((prev) => (prev.length >= 3 ? '' : prev + '.'));
    }, 500);

    return () => {
      clearInterval(flashInterval);
      clearInterval(dotsInterval);
    };
  }, []);

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/95 backdrop-blur-md">
      {/* Lightning flash effect */}
      {lightningFlash && (
        <div className="absolute inset-0 bg-sky-300/30 pointer-events-none animate-pulse" />
      )}

      {/* Animated background glows */}
      <div className="pointer-events-none absolute inset-0">
        <div className="absolute top-1/4 left-1/4 h-96 w-96 rounded-full bg-sky-500/20 blur-3xl animate-pulse" />
        <div
          className="absolute bottom-1/4 right-1/4 h-96 w-96 rounded-full bg-indigo-600/20 blur-3xl animate-pulse"
          style={{ animationDelay: '1s' }}
        />
      </div>

      {/* Content */}
      <div className="relative z-10 text-center space-y-8 max-w-lg px-8">
        {/* Title */}
        <div className="space-y-2">
          <h2 className="text-5xl font-bold bg-gradient-to-r from-sky-300 via-slate-50 to-indigo-300 bg-clip-text text-transparent">
            λPump is Thinking{dots}
          </h2>
          <p className="text-slate-400 text-lg">Calculating optimal pumping schedule</p>
        </div>

        {/* Animated lightning icon */}
        <div className="flex justify-center">
          <div className="text-8xl animate-bounce">⚡</div>
        </div>

        {/* Loading spinner */}
        <div className="flex justify-center">
          <div className="w-16 h-16 border-4 border-sky-500/30 border-t-sky-400 rounded-full animate-spin" />
        </div>

        {/* Status message */}
        <div className="text-slate-400 text-sm">
          This may take a few minutes as we plan all 24 hours...
        </div>

        {/* Optional cancel button */}
        {onCancel && (
          <button
            onClick={onCancel}
            className="mt-4 px-6 py-2 text-slate-400 hover:text-slate-200 border border-slate-700 hover:border-slate-500 rounded-full transition-colors"
          >
            Cancel
          </button>
        )}
      </div>
    </div>
  );
}
