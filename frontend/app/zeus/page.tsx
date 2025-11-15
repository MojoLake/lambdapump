'use client';

import { useState } from 'react';
import { RainEditor } from '@/components/RainEditor';
import Image from 'next/image';
import { Button } from '@/components/ui/button';
import { Card, CardContent } from '@/components/ui/card';

export default function ZeusPage() {
  const [rainValues, setRainValues] = useState<number[]>(new Array(96).fill(0));

  const handleValuesChange = (values: number[]) => {
    setRainValues(values);
  };

  const handleSimulate = () => {
    console.log('=== Rain Forecast Data ===');
    console.log('Raw 96-value array:', rainValues);

    const timestampedData = rainValues.map((intensity, index) => ({
      timestampMinutesFromStart: index * 15,
      intensity,
    }));

    console.log('Timestamped format:', timestampedData);
    console.log('=========================');
  };

  return (
    <div className="relative min-h-screen flex items-center justify-center overflow-hidden p-4 md:p-8">
      {/* background glows */}
      <Image
        src="/gloomy-tunner-vector.svg"
        alt="Gloomy waterpipe"
        fill
        className="object-cover"
        style={{ zIndex: -20 }}
        priority
      />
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
                Hello, Zeus
              </h1>
            </div>

            {/* Subtitle */}
            <div className="text-center">
              <p className="text-lg md:text-2xl text-slate-200">
                Choose the rain intensities for tomorrow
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

            {/* Small meta/footer line */}
            <div className="pt-2 text-center text-[0.7rem] text-slate-500">
              <span className="px-2 py-1 rounded-full border border-slate-700/70 bg-slate-900/80">
                96 points · 15 min resolution · full-day control
              </span>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
