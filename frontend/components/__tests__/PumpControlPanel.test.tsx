import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { PumpControlPanel } from '../PumpControlPanel';

describe('PumpControlPanel', () => {
  const mockPumps = [
    { id: '1.1', label: '1.1', active: true, power: 190.5 },
    { id: '1.2', label: '1.2', active: false, power: 0 },
    { id: '2.1', label: '2.1', active: true, power: 370.2 },
  ];

  it('renders panel title', () => {
    render(<PumpControlPanel pumps={mockPumps} />);
    expect(screen.getByText('Pump Control Panel')).toBeTruthy();
  });

  it('renders all pumps', () => {
    render(<PumpControlPanel pumps={mockPumps} />);
    expect(screen.getByText('1.1')).toBeTruthy();
    expect(screen.getByText('1.2')).toBeTruthy();
    expect(screen.getByText('2.1')).toBeTruthy();
  });

  it('displays power values correctly', () => {
    render(<PumpControlPanel pumps={mockPumps} />);
    expect(screen.getByText('190.5 kW')).toBeTruthy();
    expect(screen.getByText('0.0 kW')).toBeTruthy();
    expect(screen.getByText('370.2 kW')).toBeTruthy();
  });

  it('shows active status for active pumps', () => {
    render(<PumpControlPanel pumps={mockPumps} />);
    const activeStatuses = screen.getAllByText('Active');
    expect(activeStatuses.length).toBeGreaterThan(0);
  });

  it('shows standby status for inactive pumps', () => {
    render(<PumpControlPanel pumps={mockPumps} />);
    const standbyStatuses = screen.getAllByText('Standby');
    expect(standbyStatuses.length).toBeGreaterThan(0);
  });

  it('applies different styling for active and inactive pumps', () => {
    const { container } = render(<PumpControlPanel pumps={mockPumps} />);

    const pumpCards = container.querySelectorAll('[class*="border-green-600"]');
    expect(pumpCards.length).toBeGreaterThan(0); // At least one active pump with green border

    const inactivePumpCards = container.querySelectorAll('[class*="border-slate-600"]');
    expect(inactivePumpCards.length).toBeGreaterThan(0); // At least one inactive pump with slate border
  });
});
