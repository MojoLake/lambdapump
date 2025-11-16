'use client';

import { useEffect, useCallback } from 'react';
import { useRouter } from 'next/navigation';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';
import UnicornScene from 'unicornstudio-react/next';

export default function LandingPage() {
  const router = useRouter();

  const handleEnterSimulation = useCallback(() => {
    router.push('/zeus');
  }, [router]);

  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Enter') {
        handleEnterSimulation();
      }
    };

    window.addEventListener('keydown', handleKeyDown);

    return () => {
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, [handleEnterSimulation]);

  return (
    <>
      <UnicornScene jsonFilePath="/opening.json" width="100%" height="100%" />
      <div className="relative min-h-screen flex items-center justify-center overflow-hidden p-4 md:p-8">
        {/* background glows with animation */}
        <div className="pointer-events-none absolute inset-0" style={{ zIndex: -10 }}>
          <div className="absolute -top-32 -left-24 h-96 w-96 rounded-full bg-sky-500/40 blur-3xl animate-pulse" />
          <div
            className="absolute top-1/2 -right-24 h-[32rem] w-[32rem] rounded-full bg-indigo-600/30 blur-3xl animate-pulse"
            style={{ animationDelay: '1s' }}
          />
          <div
            className="absolute bottom-[-10rem] left-1/3 h-96 w-96 rounded-full bg-cyan-400/30 blur-3xl animate-pulse"
            style={{ animationDelay: '2s' }}
          />
        </div>

        {/* gradient frame around card */}
        <div className="w-full max-w-6xl rounded-3xl bg-gradient-to-br from-sky-500/50 via-slate-900 to-slate-950 p-[2px] shadow-2xl shadow-sky-500/30 animate-[pulse_4s_ease-in-out_infinite]">
          <Card className="rounded-3xl bg-slate-950/90 border border-white/10 backdrop-blur-xl">
            <CardContent className="p-12 md:p-16 lg:p-24 space-y-16">
              {/* Title with glow effect */}
              <div className="text-center space-y-6">
                <h1 className="text-7xl md:text-8xl lg:text-9xl font-bold tracking-tight bg-gradient-to-r from-sky-300 via-slate-50 to-indigo-300 bg-clip-text text-transparent drop-shadow-[0_0_30px_rgba(56,189,248,0.5)] animate-[pulse_3s_ease-in-out_infinite]">
                  λPump
                </h1>
              </div>

              {/* Subtitle */}
              <div className="text-center">
                <p className="text-2xl md:text-3xl lg:text-4xl text-slate-200 font-light tracking-wide">
                  Intelligent pump control for urban stormwater management
                </p>
              </div>

              {/* Enter Simulation Button */}
              <div className="flex justify-center pt-12">
                <Button
                  onClick={handleEnterSimulation}
                  size="lg"
                  className="text-2xl px-16 py-8 rounded-full bg-gradient-to-r from-sky-400 to-indigo-500 border-2 border-sky-200/50 shadow-[0_0_40px_rgba(56,189,248,0.9)] hover:shadow-[0_0_60px_rgba(56,189,248,1)] hover:from-sky-300 hover:to-indigo-400 text-slate-950 font-semibold transition-all duration-300 hover:scale-110 active:scale-105"
                >
                  Enter simulation
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </>
  );
}
