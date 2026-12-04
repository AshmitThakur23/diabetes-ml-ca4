import type { PredictionPayload, PredictionResponse } from './types'

const LOCAL_API_BASE_URL = 'http://127.0.0.1:8000'
const PRODUCTION_API_BASE_URL = 'https://diabetes-ml-ca4.onrender.com'
const configuredApiBaseUrl = import.meta.env.VITE_API_BASE_URL?.trim() ?? ''
const configuredApiUrl = configuredApiBaseUrl
  ? new URL(configuredApiBaseUrl, window.location.origin)
  : null
const pointsToLocalMachine =
  configuredApiUrl?.hostname === 'localhost' ||
  configuredApiUrl?.hostname === '127.0.0.1' ||
  configuredApiUrl?.hostname === '[::1]'
const needsProductionFallback =
  import.meta.env.PROD &&
  (!configuredApiBaseUrl ||
    configuredApiUrl?.origin === window.location.origin ||
    pointsToLocalMachine)

export const API_CONFIGURATION_WARNING = needsProductionFallback
  ? `The production API URL is missing or points to this frontend or the local machine. Using the paired Render backend temporarily. Set VITE_API_BASE_URL to ${PRODUCTION_API_BASE_URL} in the frontend Static Site settings.`
  : null

export const API_BASE_URL = (
  needsProductionFallback
    ? PRODUCTION_API_BASE_URL
    : configuredApiBaseUrl || LOCAL_API_BASE_URL
).replace(/\/+$/, '')

export class ApiError extends Error {
  readonly status: number
  readonly payload: unknown

  constructor(
    message: string,
    status: number,
    payload: unknown,
  ) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.payload = payload
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init)
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') throw error
    throw new Error('Unable to reach the backend API. Check that the service is available.')
  }

  const payload: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    const detail =
      typeof payload === 'object' &&
      payload !== null &&
      'detail' in payload &&
      typeof payload.detail === 'string'
        ? payload.detail
        : `The API request failed with status ${response.status}.`
    throw new ApiError(detail, response.status, payload)
  }
  if (payload === null) throw new Error('The API returned an empty or invalid response.')
  return payload as T
}

export function getJson<T>(path: string, signal?: AbortSignal): Promise<T> {
  return requestJson<T>(path, { signal })
}

export function postPrediction(
  payload: PredictionPayload,
): Promise<PredictionResponse> {
  return requestJson<PredictionResponse>('/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}
