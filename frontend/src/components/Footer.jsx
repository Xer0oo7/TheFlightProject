export default function Footer({ connected, error, paused, timestamp, flightCount }) {
  const now = new Date()
  const utcStr = now.toISOString().replace('T', ' ').substring(0, 19) + ' UTC'
  const simulationTime = typeof timestamp === 'number'
    ? `${timestamp.toFixed(2)} s`
    : timestamp || '—'

  let statusText = connected ? 'LIVE' : 'CONNECTING'
  let statusClass = ''
  if (error) {
    statusText = 'DISCONNECTED'
    statusClass = 'error'
  } else if (paused) {
    statusText = 'PAUSED'
    statusClass = 'paused'
  }

  return (
    <footer className="footer" id="status-bar">
      <div className="footer-left">
        <div className="status-indicator">
          <div className={`status-dot ${statusClass}`} />
          <span>{statusText}</span>
        </div>
        <span>Engine: TCPA v1.0</span>
        <span>Origin: JFK (40.6413°N, 73.7781°W)</span>
      </div>
      <div className="footer-right">
        <span>Tracking: {flightCount} aircraft</span>
        <span>Sim: {simulationTime}</span>
        <span>{utcStr}</span>
      </div>
    </footer>
  )
}
