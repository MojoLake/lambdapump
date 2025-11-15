import createClient from 'openapi-fetch';

import type { components, paths } from '@/types/api-schema';

const DEFAULT_API_BASE_URL = 'http://localhost:8000';

const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || DEFAULT_API_BASE_URL;

const client = createClient<paths>({
  baseUrl,
});

type Result<T> = { data?: T; error?: unknown };

const extractErrorMessage = (error: unknown): string => {
  if (!error) {
    return 'Request failed';
  }

  if (typeof error === 'string') {
    return error;
  }

  if (typeof error === 'object') {
    const maybeError = error as Record<string, unknown>;
    if (typeof maybeError.error === 'string') {
      return maybeError.error;
    }
    if (maybeError.error && typeof maybeError.error === 'object') {
      const detail = (maybeError.error as Record<string, unknown>).detail;
      if (typeof detail === 'string') {
        return detail;
      }
    }
    const detail = maybeError.detail;
    if (typeof detail === 'string') {
      return detail;
    }
  }

  return 'Request failed';
};

const unwrap = <T,>({ data, error }: Result<T>): T => {
  if (error) {
    throw new Error(extractErrorMessage(error));
  }
  if (!data) {
    throw new Error('Request succeeded but returned no data');
  }
  return data;
};

export type HealthResponse = components['schemas']['HealthResponse'];
export type Decision24RequestBody = components['schemas']['Decision24Request'];
export type Decision24ResponseBody = components['schemas']['Decision24Response'];

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await client.GET('/health', {
    next: { revalidate: 0 },
  });

  return unwrap({ data: response.data, error: response.error });
}

export async function fetchDecision24Plan(
  body: Decision24RequestBody,
): Promise<Decision24ResponseBody> {
  const response = await client.POST('/decision24', {
    body,
    next: { revalidate: 0 },
    headers: {
      'Content-Type': 'application/json',
    },
  });

  return unwrap({ data: response.data, error: response.error });
}

