import { useState, useEffect } from 'react';
import type { ChartDataPoint, Schedule } from '@/types/simulation';
import { animationSpeed } from '@/lib/simulationConstants';

interface UseChartDataReturn {
  chartData: ChartDataPoint[];
  currentIndex: number;
  inflow: number;
  electricityPrice: number;
  setCurrentIndex: React.Dispatch<React.SetStateAction<number>>;
}

export function useChartData(schedule: Schedule | null): UseChartDataReturn {
  const [chartData, setChartData] = useState<ChartDataPoint[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [electricityPrice, setElectricityPrice] = useState(50);
  const [inflow, setInflow] = useState(30); // m^3/h

  // Load chart data on mount
  useEffect(() => {
    fetch('/data/sample_time_series.json')
      .then((res) => res.json())
      .then((data) => {
        setChartData(data);
        if (data.length > 0) {
          setInflow(data[0].flow);
          setElectricityPrice(data[0].price);
        }
      })
      .catch((err) => console.error('Failed to load chart data:', err));
  }, []);

  // Chart animation logic
  useEffect(() => {
    if (!schedule || currentIndex >= chartData.length - 1) return;

    const interval = setInterval(() => {
      setCurrentIndex((prevIndex) => {
        if (prevIndex + 1 < chartData.length) {
          return prevIndex + 1;
        } else {
          clearInterval(interval);
          return prevIndex;
        }
      });
    }, animationSpeed);

    return () => clearInterval(interval);
  }, [currentIndex, chartData.length, schedule]);

  // Update inflow and electricityPrice based on current chart data
  useEffect(() => {
    if (chartData[currentIndex]) {
      setInflow(chartData[currentIndex].flow);
      setElectricityPrice(chartData[currentIndex].price);
    }
  }, [currentIndex, chartData]);

  return {
    chartData,
    currentIndex,
    inflow,
    electricityPrice,
    setCurrentIndex,
  };
}

