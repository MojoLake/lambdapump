import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import { WaterTank } from '../WaterTank';

describe('WaterTank', () => {
  it('renders tank with correct label', () => {
    const { container } = render(
      <svg>
        <WaterTank x={100} y={100} width={100} height={200} volume={50000} label="L1" />
      </svg>
    );

    const text = container.querySelector('text');
    expect(text).toBeTruthy();
    expect(text?.textContent).toContain('L1');
  });

  it('displays volume in cubic meters', () => {
    const { container } = render(
      <svg>
        <WaterTank x={100} y={100} width={100} height={200} volume={45000} label="Test" />
      </svg>
    );

    const texts = container.querySelectorAll('text');
    const volumeText = Array.from(texts).find((t) => t.textContent?.includes('m³'));
    expect(volumeText).toBeTruthy();
    expect(volumeText?.textContent).toBe('45000 m³');
  });

  it('renders water fill rect', () => {
    const { container } = render(
      <svg>
        <WaterTank x={100} y={100} width={100} height={200} volume={50000} label="Test" />
      </svg>
    );

    const rects = container.querySelectorAll('rect');
    expect(rects.length).toBeGreaterThan(0);
  });

  it('calculates water height proportionally', () => {
    const { container } = render(
      <svg>
        <WaterTank x={100} y={100} width={100} height={200} volume={66500} label="Test" />
      </svg>
    );

    // Volume is 66500, MaxL1Volume is 133000, so fill should be 50% of height
    const rects = container.querySelectorAll('rect');
    const waterFill = Array.from(rects).find((r) => r.getAttribute('opacity') === '0.6');
    expect(waterFill).toBeTruthy();

    const height = waterFill?.getAttribute('height');
    expect(height).toBeTruthy();
    // Should be approximately 100 (50% of 200)
    expect(Math.abs(parseFloat(height!) - 100)).toBeLessThan(1);
  });
});
