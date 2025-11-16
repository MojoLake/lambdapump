import type { PumpData } from '@/types/simulation';

export function getInitialPumps(): PumpData[] {
  return [
    {
      id: '1.1',
      label: '1.1',
      active: false,
      power: 0,
      position: { x: 360, y: 340 },
      stage: 1,
      size: 'small',
    },
    {
      id: '1.2',
      label: '1.2',
      active: false,
      power: 0,
      position: { x: 360, y: 280 },
      stage: 1,
      size: 'large',
    },
    {
      id: '1.3',
      label: '1.3',
      active: false,
      power: 0,
      position: { x: 360, y: 220 },
      stage: 1,
      size: 'large',
    },
    {
      id: '1.4',
      label: '1.4',
      active: false,
      power: 0,
      position: { x: 360, y: 160 },
      stage: 1,
      size: 'large',
    },
    {
      id: '2.1',
      label: '2.1',
      active: false,
      power: 0,
      position: { x: 580, y: 380 },
      stage: 2,
      size: 'small',
    },
    {
      id: '2.2',
      label: '2.2',
      active: false,
      power: 0,
      position: { x: 580, y: 320 },
      stage: 2,
      size: 'large',
    },
    {
      id: '2.3',
      label: '2.3',
      active: false,
      power: 0,
      position: { x: 580, y: 260 },
      stage: 2,
      size: 'large',
    },
    {
      id: '2.4',
      label: '2.4',
      active: false,
      power: 0,
      position: { x: 580, y: 200 },
      stage: 2,
      size: 'large',
    },
  ];
}

