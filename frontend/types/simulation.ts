export interface PumpData {
  id: string;
  label: string;
  active: boolean;
  power: number;
  position: { x: number; y: number };
  stage: 1 | 2;
  size: 'small' | 'large';
}

export interface ChartDataPoint {
  time: string;
  flow: number;
  price: number;
  pumpCount: number;
}

export interface ScheduleStep {
  timestamp: string;
  pumps: Array<{ id: string; is_on: boolean; frequency?: number | null }>;
}

export interface Schedule {
  plan: ScheduleStep[];
  flow_data: Array<{ timestamp: string; flow: number }>;
  price_data: Array<{ timestamp: string; price: number }>;
  reasoning: string;
}
