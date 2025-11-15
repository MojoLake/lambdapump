'use client';

import { useState } from 'react';
import { RainEditor } from '@/components/RainEditor';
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

    // Derive timestamped objects
    const timestampedData = rainValues.map((intensity, index) => ({
      timestampMinutesFromStart: index * 15, // Each index is 15 minutes
      intensity,
    }));

    console.log('Timestamped format:', timestampedData);
    console.log('=========================');
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 md:p-8">
      <Card className="w-full max-w-4xl shadow-2xl bg-white/10 dark:bg-black/10 backdrop-blur-xl border-white/20">
        <CardContent className="p-6 md:p-8 lg:p-12 space-y-6">
          {/* Title */}
          <div className="text-center space-y-2">
            <h1 className="text-4xl md:text-5xl lg:text-6xl font-bold tracking-tight">
              You are Zeus
            </h1>
          </div>

          {/* Subtitle */}
          <div className="text-center">
            <p className="text-xl md:text-2xl text-gray-700 dark:text-gray-300">
              Choose the rain intensity for tomorrow
            </p>
          </div>

          {/* Helper text */}
          <div className="text-center">
            <p className="text-sm text-gray-500 dark:text-gray-400">
              unpredictable weather makes pump maintenance hard
            </p>
          </div>

          {/* Rain Editor */}
          <div className="pt-4">
            <RainEditor onValuesChange={handleValuesChange} />
          </div>

          {/* Simulate Button */}
          <div className="flex justify-center pt-4">
            <Button onClick={handleSimulate} size="lg" className="text-lg px-8 py-6">
              Simulate
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
