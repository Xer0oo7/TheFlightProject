export default function FlightList({
  flights,
  selectedFlight,
  onSelectFlight,
  conflictingFlights,
  flightSeverities,
}) {
  const flightEntries = Object.entries(flights)

  // Sort: conflicts first, then by phase (approach, go-around, departure, overflight)
  const phaseOrder = { APPROACH: 0, GO_AROUND: 1, DEPARTURE: 2, OVERFLIGHT: 3 }
  flightEntries.sort((a, b) => {
    const aConf = conflictingFlights.has(a[0]) ? -1 : 0
    const bConf = conflictingFlights.has(b[0]) ? -1 : 0
    if (aConf !== bConf) return aConf - bConf
    return (phaseOrder[a[1].phase] || 9) - (phaseOrder[b[1].phase] || 9)
  })

  const phaseLabel = {
    APPROACH: 'ARR',
    DEPARTURE: 'DEP',
    OVERFLIGHT: 'OVR',
    GO_AROUND: 'G/A',
  }

  const phaseClass = {
    APPROACH: 'phase-arr',
    DEPARTURE: 'phase-dep',
    OVERFLIGHT: 'phase-ovr',
    GO_AROUND: 'phase-ga',
  }

  return (
    <aside className="left-panel" id="flight-panel">
      <div className="panel-title">
        Tracked Aircraft <span>{flightEntries.length}</span>
      </div>
      <div className="flight-list">
        {flightEntries.map(([callsign, f]) => {
          const isSelected = selectedFlight === callsign
          const isConflict = conflictingFlights.has(callsign)
          const severity = flightSeverities[callsign] || 'none'

          let cardClass = 'flight-card'
          if (isSelected) cardClass += ' selected'
          if (isConflict) {
            cardClass += ' conflict'
            if (severity === 'warning') cardClass += ' warning'
            if (severity === 'caution') cardClass += ' caution'
          }

          const routeStr = f.phase === 'DEPARTURE'
            ? `${f.origin || 'JFK'} → ${f.destination}`
            : f.phase === 'APPROACH'
            ? `${f.origin} → ${f.destination || 'JFK'}`
            : f.phase === 'GO_AROUND'
            ? `MISSED → ${f.destination || 'JFK'}`
            : `${f.origin} → ${f.destination}`

          return (
            <div
              key={callsign}
              className={cardClass}
              onClick={() => onSelectFlight(isSelected ? null : callsign)}
              id={`flight-${callsign}`}
            >
              <div className="flight-card-header">
                <div className="flight-callsign">{callsign}</div>
                <div className="flight-badges">
                  <span className={`phase-badge ${phaseClass[f.phase] || ''}`}>
                    {phaseLabel[f.phase] || f.phase}
                  </span>
                  <span className="flight-type-badge">{f.aircraft_type}</span>
                </div>
              </div>
              {routeStr && (
                <div className="flight-route">
                  <span className="route-fix">{f.route_fix}</span>
                  <span className="route-text">{routeStr}</span>
                </div>
              )}
              <div className="flight-meta">
                <div className="flight-meta-item">
                  <span className="flight-meta-label">ALT</span>
                  <span className="flight-meta-value">
                    FL{Math.round(f.current_alt_m * 3.28084 / 100)}
                  </span>
                </div>
                <div className="flight-meta-item">
                  <span className="flight-meta-label">SPD</span>
                  <span className="flight-meta-value">{f.speed_knots} kts</span>
                </div>
                <div className="flight-meta-item">
                  <span className="flight-meta-label">HDG</span>
                  <span className="flight-meta-value">{f.heading_deg}°</span>
                </div>
                <div className="flight-meta-item">
                  <span className="flight-meta-label">V/S</span>
                  <span className="flight-meta-value">
                    {f.vertical_rate_mps > 0 ? '↑' : f.vertical_rate_mps < 0 ? '↓' : '—'}
                    {Math.abs(f.vertical_rate_mps).toFixed(1)} m/s
                  </span>
                </div>
              </div>
            </div>
          )
        })}
      </div>
    </aside>
  )
}
