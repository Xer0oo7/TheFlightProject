const PHASE_LABELS = {
  APPROACH: 'ARRIVAL',
  DEPARTURE: 'DEPARTURE',
  OVERFLIGHT: 'OVERFLIGHT',
  GO_AROUND: 'GO-AROUND',
}

const PHASE_SHORT = {
  APPROACH: 'ARR',
  DEPARTURE: 'DEP',
  OVERFLIGHT: 'OVR',
  GO_AROUND: 'G/A',
}

export default function ConflictPanel({
  conflicts,
  flights,
  selectedFlight,
  onSelectFlight,
}) {
  const selectedData = selectedFlight ? flights[selectedFlight] : null

  return (
    <aside className="right-panel" id="conflict-panel">
      <div className="panel-title">
        Conflict Alerts <span className={conflicts.length > 0 ? 'alert-count' : ''}>{conflicts.length}</span>
      </div>

      <div className="conflict-list">
        {conflicts.length === 0 ? (
          <div className="no-conflicts">
            <div className="no-conflicts-icon">✓</div>
            <div className="no-conflicts-text">All Clear — No Conflicts Detected</div>
          </div>
        ) : (
          conflicts.map((c, idx) => {
            const severityClass = c.severity || 'caution'
            const phaseA = PHASE_SHORT[c.phase_a] || c.phase_a
            const phaseB = PHASE_SHORT[c.phase_b] || c.phase_b

            return (
              <div
                key={`${c.flight_a}-${c.flight_b}-${idx}`}
                className={`conflict-card ${severityClass}`}
                onClick={() => onSelectFlight(c.flight_a)}
                id={`conflict-${idx}`}
              >
                <div className={`conflict-severity ${severityClass}`}>
                  <span className={`severity-dot ${severityClass}`} />
                  {severityClass.toUpperCase()}
                </div>

                <div className="conflict-pair">
                  <span className="conflict-flight-tag">
                    <span className={`phase-tag phase-${phaseA?.toLowerCase()}`}>{phaseA}</span>
                    {c.flight_a}
                  </span>
                  <span className="vs">vs</span>
                  <span className="conflict-flight-tag">
                    <span className={`phase-tag phase-${phaseB?.toLowerCase()}`}>{phaseB}</span>
                    {c.flight_b}
                  </span>
                </div>

                <div className="conflict-details">
                  <div className="conflict-detail-item">
                    <span className="conflict-detail-label">TCPA</span>
                    <span className={`conflict-detail-value ${c.tcpa_sec < 60 ? 'urgent' : ''}`}>
                      {c.tcpa_sec.toFixed(1)}s
                    </span>
                  </div>
                  <div className="conflict-detail-item">
                    <span className="conflict-detail-label">H-SEP</span>
                    <span className="conflict-detail-value">
                      {c.horiz_dist_m < 1000
                        ? `${c.horiz_dist_m.toFixed(0)} m`
                        : `${(c.horiz_dist_m / 1852).toFixed(1)} NM`}
                    </span>
                  </div>
                  <div className="conflict-detail-item">
                    <span className="conflict-detail-label">V-SEP</span>
                    <span className="conflict-detail-value">
                      {(c.vert_dist_m * 3.28084).toFixed(0)} ft
                    </span>
                  </div>
                  <div className="conflict-detail-item">
                    <span className="conflict-detail-label">Status</span>
                    <span className={`conflict-detail-value ${c.tcpa_sec < 60 ? 'urgent' : ''}`}>
                      {c.tcpa_sec < 60 ? 'IMMEDIATE' : c.tcpa_sec < 180 ? 'IMMINENT' : 'PROJECTED'}
                    </span>
                  </div>
                </div>
              </div>
            )
          })
        )}
      </div>

      {/* Selected flight detail */}
      {selectedData && (
        <div className="flight-detail-panel" id="flight-detail">
          <div className="detail-header">
            <div className="detail-callsign">{selectedFlight}</div>
            <div className="detail-type">{selectedData.aircraft_type}</div>
          </div>
          <div className="detail-airline">{selectedData.airline}</div>
          <div className="detail-route">
            <span className={`phase-badge phase-${selectedData.phase === 'APPROACH' ? 'arr' : selectedData.phase === 'DEPARTURE' ? 'dep' : selectedData.phase === 'GO_AROUND' ? 'ga' : 'ovr'}`}>
              {PHASE_LABELS[selectedData.phase] || selectedData.phase}
            </span>
            {selectedData.origin && selectedData.destination && (
              <span className="detail-route-text">
                {selectedData.origin} → {selectedData.destination}
              </span>
            )}
          </div>
          <div className="detail-grid">
            <div className="detail-item">
              <span className="detail-label">Altitude</span>
              <span className="detail-value">
                FL{Math.round(selectedData.current_alt_m * 3.28084 / 100)}
              </span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Speed</span>
              <span className="detail-value">{selectedData.speed_knots} kts</span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Heading</span>
              <span className="detail-value">{selectedData.heading_deg}°</span>
            </div>
            <div className="detail-item">
              <span className="detail-label">V/S</span>
              <span className="detail-value">
                {selectedData.vertical_rate_mps > 0 ? '↑' : selectedData.vertical_rate_mps < 0 ? '↓' : '—'}
                {' '}{Math.abs(selectedData.vertical_rate_mps).toFixed(1)} m/s
              </span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Fix</span>
              <span className="detail-value">{selectedData.route_fix}</span>
            </div>
            <div className="detail-item">
              <span className="detail-label">Squawk</span>
              <span className="detail-value">{selectedData.squawk}</span>
            </div>
          </div>
        </div>
      )}
    </aside>
  )
}
