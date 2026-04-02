import { useState, useRef, useCallback, useEffect } from 'react'

export default function Header({
  flightCount,
  conflictCount,
  paused,
  speed,
  onPause,
  onSpeedChange,
  onReset,
}) {
  // Debounced speed slider — only fires API call on mouseup or after 300ms idle
  const [localSpeed, setLocalSpeed] = useState(speed)
  const debounceRef = useRef(null)

  useEffect(() => {
    setLocalSpeed(speed)
  }, [speed])

  const handleSpeedInput = useCallback((e) => {
    const val = parseFloat(e.target.value)
    setLocalSpeed(val)
    clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => {
      onSpeedChange(val)
    }, 200)
  }, [onSpeedChange])

  const handleSpeedCommit = useCallback(() => {
    clearTimeout(debounceRef.current)
    onSpeedChange(localSpeed)
  }, [localSpeed, onSpeedChange])

  return (
    <header className="header" id="main-header">
      <div className="header-brand">
        <div className="brand-icon">
          <svg viewBox="0 0 24 24">
            <circle cx="12" cy="12" r="10" fill="none" stroke="currentColor" strokeWidth="1.5"/>
            <circle cx="12" cy="12" r="6" fill="none" stroke="currentColor" strokeWidth="0.5" opacity="0.5"/>
            <circle cx="12" cy="12" r="2" fill="none" stroke="currentColor" strokeWidth="0.5" opacity="0.3"/>
            <line x1="12" y1="2" x2="12" y2="22" stroke="currentColor" strokeWidth="0.3" opacity="0.3"/>
            <line x1="2" y1="12" x2="22" y2="12" stroke="currentColor" strokeWidth="0.3" opacity="0.3"/>
            <line x1="12" y1="12" x2="20" y2="6" stroke="currentColor" strokeWidth="1.5" opacity="0.8"/>
          </svg>
        </div>
        <h1>Flight Conflict Detection</h1>
      </div>

      <div className="header-stats">
        <div className="stat-item">
          <div className="stat-dot active" />
          <span className="stat-label">Aircraft</span>
          <span className="stat-value">{flightCount}</span>
        </div>
        <div className="stat-item">
          <div className={`stat-dot ${conflictCount > 0 ? 'active' : ''}`}
               style={conflictCount > 0 ? { background: '#ff2d2d', boxShadow: '0 0 8px #ff2d2d' } : {}} />
          <span className="stat-label">Conflicts</span>
          <span className={`stat-value ${conflictCount > 0 ? 'critical' : ''}`}>
            {conflictCount}
          </span>
        </div>
      </div>

      <div className="header-controls">
        <div className="speed-control">
          <span>Sim Speed</span>
          <input
            id="speed-slider"
            type="range"
            min="0.1"
            max="5"
            step="0.1"
            value={localSpeed}
            onInput={handleSpeedInput}
            onMouseUp={handleSpeedCommit}
            onTouchEnd={handleSpeedCommit}
          />
          <span className="speed-value">{localSpeed.toFixed(1)}x</span>
        </div>

        <button
          id="btn-pause"
          className={`ctrl-btn ${paused ? 'active' : ''}`}
          onClick={onPause}
        >
          {paused ? '▶ Resume' : '⏸ Pause'}
        </button>

        <button id="btn-reset" className="ctrl-btn danger" onClick={onReset}>
          ⟲ Reset
        </button>
      </div>
    </header>
  )
}
