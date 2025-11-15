import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, vi } from 'vitest';

import { fetchDecision24Plan } from '@/lib/apiClient';
import { PumpToggleGrid } from '../PumpToggleGrid';

vi.mock('@/lib/apiClient', () => ({
  fetchDecision24Plan: vi.fn().mockResolvedValue({
    start_time: '2024-05-01T08:00:00Z',
    interval_minutes: 15,
    steps: [],
    metadata: {
      weekday: 'mon',
      timezone: 'UTC+02:00',
      heuristic_version: 'stub',
      plan_version: 'stub',
      pump_ids: [],
      assumptions: [],
      token_usage: null,
      flow_forecast_sample: [],
      electricity_price_sample: [],
      notes: null,
    },
  }),
}));

const mockFetchDecision24Plan = vi.mocked(fetchDecision24Plan);

afterEach(() => {
  vi.clearAllMocks();
});

describe('PumpToggleGrid', () => {
  it('shows eight pumps that start off', () => {
    render(<PumpToggleGrid />);

    const pumpButtons = screen.getAllByRole('button', { name: /pump/i });
    expect(pumpButtons).toHaveLength(8);
    pumpButtons.forEach((pump) => {
      expect(pump).toHaveAttribute('aria-pressed', 'false');
      expect(pump).toHaveTextContent(/off/i);
    });
  });

  it('toggles a pump when clicked without affecting others', async () => {
    const user = userEvent.setup();
    render(<PumpToggleGrid />);

    const pumpOne = screen.getByRole('button', { name: /pump 1/i });
    const pumpTwo = screen.getByRole('button', { name: /pump 2/i });

    expect(pumpOne).toHaveAttribute('aria-pressed', 'false');
    expect(pumpTwo).toHaveAttribute('aria-pressed', 'false');

    await user.click(pumpOne);

    expect(pumpOne).toHaveAttribute('aria-pressed', 'true');
    expect(pumpOne).toHaveTextContent(/on/i);
    expect(pumpTwo).toHaveAttribute('aria-pressed', 'false');
  });

  it('requests the decision24 plan when mounted', async () => {
    render(<PumpToggleGrid />);

    await waitFor(() => {
      expect(mockFetchDecision24Plan).toHaveBeenCalledTimes(1);
    });
  });
});
