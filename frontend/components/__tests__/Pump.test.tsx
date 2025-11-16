import { describe, it, expect } from 'vitest';
import { render } from '@testing-library/react';
import { Pump } from '../Pump';

describe('Pump', () => {
  it('renders pump with label', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.1" size="small" />
      </svg>
    );

    const text = container.querySelector('text');
    expect(text).toBeTruthy();
    expect(text?.textContent).toBe('1.1');
  });

  it('renders active pump with green color', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={true} label="1.1" size="small" />
      </svg>
    );

    const circles = container.querySelectorAll('circle');
    const bodyCircle = Array.from(circles).find((c) => c.getAttribute('fill') === '#064e3b');
    expect(bodyCircle).toBeTruthy();
  });

  it('renders inactive pump with gray color', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.1" size="small" />
      </svg>
    );

    const circles = container.querySelectorAll('circle');
    const bodyCircle = Array.from(circles).find((c) => c.getAttribute('fill') === '#1e293b');
    expect(bodyCircle).toBeTruthy();
  });

  it('renders small pump with correct size', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.1" size="small" />
      </svg>
    );

    const circles = container.querySelectorAll('circle');
    const bodyCircle = Array.from(circles).find((c) => c.getAttribute('r') === '12');
    expect(bodyCircle).toBeTruthy();
  });

  it('renders large pump with correct size', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.2" size="large" />
      </svg>
    );

    const circles = container.querySelectorAll('circle');
    const bodyCircle = Array.from(circles).find((c) => c.getAttribute('r') === '18');
    expect(bodyCircle).toBeTruthy();
  });

  it('renders impeller blades', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.1" size="small" />
      </svg>
    );

    const lines = container.querySelectorAll('line');
    expect(lines.length).toBeGreaterThanOrEqual(4); // 4 blade lines
  });

  it('includes animation for active pump', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={true} label="1.1" size="small" />
      </svg>
    );

    const animateTransform = container.querySelector('animateTransform');
    expect(animateTransform).toBeTruthy();
    expect(animateTransform?.getAttribute('attributeName')).toBe('transform');
  });

  it('does not include animation for inactive pump', () => {
    const { container } = render(
      <svg>
        <Pump x={100} y={100} active={false} label="1.1" size="small" />
      </svg>
    );

    const animateTransform = container.querySelector('animateTransform');
    expect(animateTransform).toBeFalsy();
  });
});
