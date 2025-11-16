'use client';

import { useState, useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { RainEditor } from '@/components/RainEditor';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import { SimulationOverlay } from '@/components/SimulationOverlay';
import { fetchDecision24Plan } from '@/lib/apiClient';
import type { Decision24RequestBody } from '@/lib/apiClient';

export default function ZeusPage() {
  const router = useRouter();
  const [rainValues, setRainValues] = useState<number[]>(new Array(96).fill(0));
  const [isSimulating, setIsSimulating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Check if user has drawn anything on the graph
  const hasDrawnGraph = rainValues.some((value) => value > 0);

  const handleValuesChange = (values: number[]) => {
    setRainValues(values);
  };

  const handleSimulate = useCallback(async () => {
    setIsSimulating(true);
    setError(null);

    try {
      // Prepare rain forecast data
      const rainForecast = rainValues.map((intensity, index) => ({
        timestamp_minutes_from_start: index * 15,
        intensity,
      }));

      // Get current date/time info
      const now = new Date();
      const weekdayMap = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat'] as const;

      // Prepare request
      const request: Decision24RequestBody = {
        current_time: now.toISOString(),
        weekday: weekdayMap[now.getDay()],
        pumps: [
          { id: '1.1', is_on: false },
          { id: '1.2', is_on: false },
          { id: '1.3', is_on: false },
          { id: '1.4', is_on: false },
          { id: '2.1', is_on: false },
          { id: '2.2', is_on: false },
          { id: '2.3', is_on: false },
          { id: '2.4', is_on: false },
        ],
        rain_forecast: rainForecast,
      };

      console.log('Sending simulation request:', request);

      const response = await fetchDecision24Plan(request);

      console.log('Simulation complete:', response);

      // Store in sessionStorage and redirect to simulation page
      sessionStorage.setItem('decision24_plan', JSON.stringify(response));
      router.push('/simulation');
    } catch (err) {
      console.error('Simulation error:', err);
      setError(err instanceof Error ? err.message : 'Simulation failed');
      setIsSimulating(false);
    }
  }, [rainValues, router]);

  // Listen for Enter key to trigger simulation if graph is drawn
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Enter' && hasDrawnGraph && !isSimulating) {
        handleSimulate();
      }
    };

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [hasDrawnGraph, isSimulating, handleSimulate]);

  return (
    <>
      {isSimulating && <SimulationOverlay />}

      <div className="relative min-h-screen flex items-center justify-center overflow-hidden p-4 md:p-8">
        {/* background glows */}
        <div className="pointer-events-none absolute inset-0" style={{ zIndex: -10 }}>
          <div className="absolute -top-32 -left-24 h-72 w-72 rounded-full bg-sky-500/30 blur-3xl" />
          <div className="absolute top-1/2 -right-24 h-80 w-80 rounded-full bg-indigo-600/25 blur-3xl" />
          <div className="absolute bottom-[-10rem] left-1/3 h-72 w-72 rounded-full bg-cyan-400/20 blur-3xl" />
        </div>

        {/* gradient frame around card */}
        <div className="w-full max-w-4xl rounded-3xl bg-gradient-to-br from-sky-500/40 via-slate-900 to-slate-950 p-[1px] shadow-xl shadow-sky-500/20">
          <Card className="rounded-3xl bg-slate-950/85 border border-white/10 backdrop-blur-xl">
            <CardContent className="p-6 md:p-8 lg:p-10 space-y-8">
              {/* Title */}
              <div className="text-center space-y-3">
                <h1 className="text-4xl md:text-5xl lg:text-6xl font-semibold tracking-tight bg-gradient-to-r from-sky-300 via-slate-50 to-indigo-300 bg-clip-text text-transparent">
                  Hello, Zeus.
                </h1>
              </div>

              {/* Subtitle */}
              <div className="text-center">
                <p className="text-lg md:text-2xl text-slate-200">
                  Draw the rain intensities for tomorrow.
                </p>
              </div>

              {/* Helper text */}
              <div className="text-center">
                <p className="text-xs md:text-sm text-slate-500 uppercase tracking-[0.18em]">
                  Unpredictable weather makes pump maintenance hard.
                </p>
              </div>

              {/* Rain Editor */}
              <div className="pt-2">
                <RainEditor onValuesChange={handleValuesChange} />
              </div>

              {/* Simulate Button */}
              <div className="flex justify-center pt-4">
                <Button
                  onClick={handleSimulate}
                  size="lg"
                  className="text-lg px-8 py-6 rounded-full bg-gradient-to-r from-sky-400 to-indigo-500 border border-sky-200/40 shadow-[0_0_25px_rgba(56,189,248,0.75)] hover:shadow-[0_0_35px_rgba(56,189,248,1)] hover:from-sky-300 hover:to-indigo-400 text-slate-950 font-medium transition-transform duration-200 hover:scale-[1.02]"
                >
                  Simulate
                </Button>
              </div>

              {/* Error message */}
              {error && (
                <div className="mt-4 p-4 bg-red-900/20 border border-red-500/50 rounded-lg text-red-300 text-center text-sm">
                  {error}
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>
    </>
  );
}
