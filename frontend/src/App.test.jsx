import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import App from './App.jsx'

vi.mock('./components/RadarDisplay', () => ({
  default: () => <div data-testid="radar" />,
}))

vi.mock('./components/FlightList', () => ({
  default: () => <div data-testid="flight-list" />,
}))

vi.mock('./components/ConflictPanel', () => ({
  default: () => <div data-testid="conflict-panel" />,
}))

vi.mock('./components/Header', () => ({
  default: () => <div data-testid="header" />,
}))

vi.mock('./components/Footer', () => ({
  default: () => <div data-testid="footer" />,
}))

const baseState = {
  timestamp: 1234,
  flights: {
    TEST123: {
      callsign: 'TEST123',
      current_lat: 40.7,
      current_lon: -73.7,
      current_alt_m: 3000,
      speed_knots: 240,
      heading_deg: 90,
      vertical_rate_mps: 0,
      phase: 'APPROACH',
      route_fix: 'CAMRN',
      origin: 'Boston',
      destination: 'JFK',
      aircraft_type: 'A320',
      squawk: '1200',
      airline: 'Test Air',
    },
  },
  conflicts: [],
  flight_count: 1,
  conflict_count: 0,
  paused: false,
  speed: 1,
}

describe('App initialization flow', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.spyOn(globalThis, 'fetch').mockResolvedValue({
      ok: true,
      json: async () => baseState,
    })
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('renders the dashboard after the first successful state fetch', async () => {
    render(<App />)

    expect(screen.getByText(/Initializing ATC Radar/i)).toBeInTheDocument()

    await waitFor(() => {
      expect(screen.getByTestId('header')).toBeInTheDocument()
      expect(screen.getByTestId('radar')).toBeInTheDocument()
    })

    expect(globalThis.fetch).toHaveBeenCalledWith('/api/state', expect.objectContaining({
      signal: expect.any(AbortSignal),
    }))
  })

  it('shows a recoverable error screen when the first fetch fails', async () => {
    globalThis.fetch.mockRejectedValueOnce(new Error('offline'))

    render(<App />)

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/unable to load the simulation state/i)
    })
  })
})