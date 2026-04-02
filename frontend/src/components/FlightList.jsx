export default function FlightList({
  flights,
  selectedFlight,
  onSelectFlight,
  conflictingFlights,
  flightSeverities,
}) {
  const flightEntries = Object.entries(flights)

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

          return (
            <div
              key={callsign}
              className={cardClass}
              onClick={() => onSelectFlight(isSelected ? null : callsign)}
              id={`flight-${callsign}`}
            >
              <div className="flight-callsign">{callsign}</div>
              <span className="flight-type-badge">{f.aircraft_type}</span>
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
                    {f.vertical_rate_mps > 0 ? '+' : ''}{f.vertical_rate_mps.toFixed(1)} m/s
                  </span>
                </div>
                <div className="flight-meta-item">
                  <span className="flight-meta-label">LAT</span>
                  <span className="flight-meta-value">{f.current_lat.toFixed(4)}°</span>
                </div>
                <div className="flight-meta-item">
                  <span className="flight-meta-label">LON</span>
                  <span className="flight-meta-value">{f.current_lon.toFixed(4)}°</span>
                </div>
              </div>
              {f.squawk && (
                <div className="flight-meta" style={{ marginTop: '4px' }}>
                  <div className="flight-meta-item">
                    <span className="flight-meta-label">SQK</span>
                    <span className="flight-meta-value">{f.squawk}</span>
                  </div>
                </div>
              )}
            </div>
          )
        })}
      </div>
    </aside>
  )
}
