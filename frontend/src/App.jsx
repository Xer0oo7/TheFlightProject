import { useState, useEffect, useCallback, useRef } from 'react'
import RadarDisplay from './components/RadarDisplay'
import FlightList from './components/FlightList'
import ConflictPanel from './components/ConflictPanel'
import Header from './components/Header'
import Footer from './components/Footer'

const API_BASE = 'http://localhost:5000/api'
const POLL_INTERVAL = 800 // ms

function App() {
  const [state, setState] = useState(null)
  const [selectedFlight, setSelectedFlight] = useState(null)
  const [connected, setConnected] = useState(false)
  const [error, setError] = useState(false)
  const pollRef = useRef(null)

  const fetchState = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/state`)
      if (!res.ok) throw new Error('API error')
      const data = await res.json()
      setState(data)
      setConnected(true)
      setError(false)
    } catch {
      setError(true)
      setConnected(false)
    }
  }, [])

  useEffect(() => {
    fetchState()
    pollRef.current = setInterval(fetchState, POLL_INTERVAL)
    return () => clearInterval(pollRef.current)
  }, [fetchState])

  const handlePause = async () => {
    try {
      await fetch(`${API_BASE}/pause`, { method: 'POST' })
      fetchState()
    } catch { /* ignore */ }
  }

  const handleSpeedChange = async (speed) => {
    try {
      await fetch(`${API_BASE}/speed`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ speed }),
      })
      fetchState()
    } catch { /* ignore */ }
  }

  const handleReset = async () => {
    try {
      await fetch(`${API_BASE}/reset`, { method: 'POST' })
      setSelectedFlight(null)
      fetchState()
    } catch { /* ignore */ }
  }

  if (!state) {
    return (
      <div className="loading-screen">
        <div className="loading-radar" />
        <div className="loading-text">Initializing ATC Radar</div>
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
