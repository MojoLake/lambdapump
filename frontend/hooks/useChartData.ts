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

  // Extract chart data from schedule
  useEffect(() => {
    if (!schedule || !schedule.flow_data || !schedule.price_data) {
      setChartData([]);
      return;
    }

    const converted = schedule.flow_data.map((flowItem, idx) => {
      const priceItem = schedule.price_data[idx];
      const planItem = schedule.plan?.[idx];
      const timestamp = new Date(flowItem.timestamp);
      const timeStr = timestamp.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit',
        hour12: false,
      });

      // Count active pumps at this timestep
      const pumpCount = planItem?.pumps?.filter((pump) => pump.is_on).length ?? 0;

      return {
        time: timeStr,
        flow: flowItem.flow,
        price: priceItem?.price ?? 0,
        pumpCount,
      };
    });

    setChartData(converted);
    if (converted.length > 0) {
      setInflow(converted[0].flow);
      setElectricityPrice(converted[0].price);
    }
  }, [schedule]);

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
