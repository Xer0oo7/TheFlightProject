import { useState, useEffect, useCallback, useRef } from 'react'
import RadarDisplay from './components/RadarDisplay'
import FlightList from './components/FlightList'
import ConflictPanel from './components/ConflictPanel'
import Header from './components/Header'
import Footer from './components/Footer'
import { requestJson } from './lib/api'

const POLL_INTERVAL = 800 // ms
const CACHE_KEY = 'flight-conflict-state'

function loadCachedState() {
  try {
    const raw = sessionStorage.getItem(CACHE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function saveCachedState(nextState) {
  try {
    sessionStorage.setItem(CACHE_KEY, JSON.stringify(nextState))
  } catch {
    // Ignore cache failures; live polling remains the source of truth.
  }
}

function App() {
  const initialState = loadCachedState()
  const [state, setState] = useState(initialState)
  const [loadStatus, setLoadStatus] = useState(initialState ? 'ready' : 'loading')
  const [selectedFlight, setSelectedFlight] = useState(null)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState(null)
  const pollRef = useRef(null)
  const stateRef = useRef(initialState)

  useEffect(() => {
    stateRef.current = state
  }, [state])

  const fetchState = useCallback(async () => {
    try {
      const data = await requestJson('/state', { timeoutMs: 6000 })
      setState(data)
      stateRef.current = data
      saveCachedState(data)
      setConnected(true)
      setError(null)
      setLoadStatus('ready')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach the flight engine')
      setConnected(false)
      if (!stateRef.current) {
        setLoadStatus('error')
      }
    }
  }, [])

  useEffect(() => {
    const initialFetchTimer = window.setTimeout(() => {
      void fetchState()
    }, 0)
    pollRef.current = setInterval(fetchState, POLL_INTERVAL)
    return () => {
      window.clearTimeout(initialFetchTimer)
      if (pollRef.current) clearInterval(pollRef.current)
    }
  }, [fetchState])

  const handlePause = async () => {
    try {
      await requestJson('/pause', { method: 'POST' })
      fetchState()
    } catch { /* ignore */ }
  }

  const handleSpeedChange = async (speed) => {
    try {
      await requestJson('/speed', {
        method: 'POST',
        body: JSON.stringify({ speed }),
      })
      fetchState()
    } catch { /* ignore */ }
  }

  const handleReset = async () => {
    try {
      await requestJson('/reset', { method: 'POST' })
      setSelectedFlight(null)
      fetchState()
    } catch { /* ignore */ }
  }

  if (loadStatus === 'loading' && !state) {
    return (
      <div className="loading-screen">
        <div className="loading-radar" />
        <div className="loading-text">Initializing ATC Radar</div>
        <div className="loading-subtext">Connecting to the simulation engine…</div>
      </div>
    )
  }

  if (loadStatus === 'error' && !state) {
    return (
      <div className="loading-screen error-screen" role="alert">
        <div className="loading-radar" />
        <div className="loading-text">Unable to load the simulation state.</div>
        <div className="loading-subtext">{error || 'The backend is not responding.'}</div>
        <button className="ctrl-btn danger" onClick={fetchState} type="button">
          Retry Connection
        </button>
      </div>
    )
  }

  const flights = state.flights || {}
  const conflicts = state.conflicts || []

  // Find which flights are in conflict
  const conflictingFlights = new Set()
  const flightSeverities = {}
  conflicts.forEach(c => {
    conflictingFlights.add(c.flight_a)
    conflictingFlights.add(c.flight_b)
    // Track worst severity per flight
    const sevOrder = { critical: 3, warning: 2, caution: 1, none: 0 }
    const sev = c.severity || 'none'
    ;[c.flight_a, c.flight_b].forEach(f => {
      if (!flightSeverities[f] || sevOrder[sev] > sevOrder[flightSeverities[f]]) {
        flightSeverities[f] = sev
      }
    })
  })

  return (
    <div className="app-container">
      <Header
        flightCount={state.flight_count}
        conflictCount={state.conflict_count}
        paused={state.paused}
        speed={state.speed}
        onPause={handlePause}
        onSpeedChange={handleSpeedChange}
        onReset={handleReset}
      />

      <FlightList
        flights={flights}
        selectedFlight={selectedFlight}
        onSelectFlight={setSelectedFlight}
        conflictingFlights={conflictingFlights}
        flightSeverities={flightSeverities}
      />

      <RadarDisplay
        flights={flights}
        conflicts={conflicts}
        selectedFlight={selectedFlight}
        onSelectFlight={setSelectedFlight}
      />

      <ConflictPanel
        conflicts={conflicts}
        flights={flights}
        selectedFlight={selectedFlight}
        onSelectFlight={setSelectedFlight}
      />

      <Footer
        connected={connected}
        error={error}
        paused={state.paused}
        timestamp={state.timestamp}
        flightCount={state.flight_count}
      />
    </div>
  )
}

export default App
