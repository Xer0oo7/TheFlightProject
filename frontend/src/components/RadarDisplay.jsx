import { useRef, useEffect, useCallback, useState, useMemo } from 'react'

// ─── Constants ──────────────────────────────────────────────────────────────
const ORIGIN_LAT = 40.6413
const ORIGIN_LON = -73.7781
const R_EARTH = 6371000.0
const KNOT_TO_MPS = 0.514444
const SWEEP_SPEED = 0.018 // radians per frame (~4s full rotation)
const NUM_RINGS = 5
const TRAIL_LENGTH = 12
const LERP_FACTOR = 0.08 // smooth interpolation factor

function latLonToENU(lat, lon) {
  const latR = (lat * Math.PI) / 180
  const lonR = (lon * Math.PI) / 180
  const lat0R = (ORIGIN_LAT * Math.PI) / 180
  const lon0R = (ORIGIN_LON * Math.PI) / 180
  const x = R_EARTH * (lonR - lon0R) * Math.cos((latR + lat0R) / 2)
  const y = R_EARTH * (latR - lat0R)
  return { x, y }
}

function lerp(a, b, t) {
  return a + (b - a) * t
}

export default function RadarDisplay({ flights, conflicts, selectedFlight, onSelectFlight }) {
  const canvasRef = useRef(null)
  const animRef = useRef(null)
  const sweepAngle = useRef(0)
  const trailsRef = useRef({})
  const smoothPositions = useRef({}) // interpolated positions
  const lastFrameTime = useRef(0)
  const [canvasSize, setCanvasSize] = useState(600)
  const [rangeNM, setRangeNM] = useState(30)
  const [showLabels, setShowLabels] = useState(true)
  const [showVectors, setShowVectors] = useState(true)

  const rangeM = rangeNM * 1852

  // Resize handler
  useEffect(() => {
    const container = canvasRef.current?.parentElement
    if (!container) return

    const observer = new ResizeObserver(entries => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect
        const size = Math.min(width, height) - 20
        setCanvasSize(Math.max(400, size))
      }
    })
    observer.observe(container)
    return () => observer.disconnect()
  }, [])

  // ENU to canvas
  const enuToCanvas = useCallback((enuX, enuY) => {
    const cx = canvasSize / 2
    const cy = canvasSize / 2
    const scale = (canvasSize / 2 - 50) / rangeM
    return {
      x: cx + enuX * scale,
      y: cy - enuY * scale,
    }
  }, [canvasSize, rangeM])

  // Click handler
  const handleClick = useCallback((e) => {
    const canvas = canvasRef.current
    if (!canvas) return
    const rect = canvas.getBoundingClientRect()
    const dpr = window.devicePixelRatio || 1
    const mx = (e.clientX - rect.left) * dpr
    const my = (e.clientY - rect.top) * dpr

    let closest = null
    let closestDist = 25 * dpr

    Object.entries(flights).forEach(([callsign]) => {
      const sp = smoothPositions.current[callsign]
      if (!sp) return
      const pos = enuToCanvas(sp.x, sp.y)
      const dist = Math.hypot(mx - pos.x * dpr, my - pos.y * dpr)
      if (dist < closestDist) {
        closestDist = dist
        closest = callsign
      }
    })

    onSelectFlight(closest)
  }, [flights, enuToCanvas, onSelectFlight])

  // Compute target positions from flight data
  const targetPositions = useMemo(() => {
    const targets = {}
    Object.entries(flights).forEach(([callsign, f]) => {
      const enu = latLonToENU(f.current_lat, f.current_lon)
      targets[callsign] = {
        x: enu.x,
        y: enu.y,
        heading: f.heading_deg,
        speed: f.speed_knots,
        alt: f.current_alt_m,
        vRate: f.vertical_rate_mps,
      }
    })
    return targets
  }, [flights])

  // ─── Main render loop ─────────────────────────────────────────────────────
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    const dpr = window.devicePixelRatio || 1
    canvas.width = canvasSize * dpr
    canvas.height = canvasSize * dpr
    ctx.scale(dpr, dpr)

    const cx = canvasSize / 2
    const cy = canvasSize / 2
    const maxR = canvasSize / 2 - 50

    function draw(timestamp) {
      const dt = lastFrameTime.current === 0
        ? 0
        : Math.min((timestamp - lastFrameTime.current) / 1000, 0.1)
      lastFrameTime.current = timestamp

      // ─── Smooth position interpolation ────────────────────────────
      Object.entries(targetPositions).forEach(([cs, target]) => {
        if (!smoothPositions.current[cs]) {
          smoothPositions.current[cs] = { ...target }
        } else {
          const sp = smoothPositions.current[cs]
          const factor = 1 - Math.pow(1 - LERP_FACTOR, dt * 60)
          sp.x = lerp(sp.x, target.x, factor)
          sp.y = lerp(sp.y, target.y, factor)
          sp.heading = target.heading
          sp.speed = target.speed
          sp.alt = lerp(sp.alt, target.alt, factor)
          sp.vRate = target.vRate
        }
      })

      // Clear with subtle scanline effect
      ctx.fillStyle = '#050905'
      ctx.fillRect(0, 0, canvasSize, canvasSize)

      // Scanline overlay
      ctx.fillStyle = 'rgba(0, 255, 65, 0.008)'
      for (let i = 0; i < canvasSize; i += 3) {
        ctx.fillRect(0, i, canvasSize, 1)
      }

      // ─── Radar background glow ────────────────────────────────────
      const bgGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR)
      bgGrad.addColorStop(0, 'rgba(0, 255, 65, 0.035)')
      bgGrad.addColorStop(0.4, 'rgba(0, 255, 65, 0.02)')
      bgGrad.addColorStop(0.8, 'rgba(0, 255, 65, 0.008)')
      bgGrad.addColorStop(1, 'rgba(0, 255, 65, 0.003)')
      ctx.fillStyle = bgGrad
      ctx.beginPath()
      ctx.arc(cx, cy, maxR, 0, Math.PI * 2)
      ctx.fill()

      // ─── Range rings ──────────────────────────────────────────────
      for (let i = 1; i <= NUM_RINGS; i++) {
        const r = (maxR * i) / NUM_RINGS
        const isOuter = i === NUM_RINGS
        ctx.strokeStyle = `rgba(0, 255, 65, ${isOuter ? 0.25 : 0.06})`
        ctx.lineWidth = isOuter ? 1.5 : 0.5
        ctx.beginPath()
        ctx.arc(cx, cy, r, 0, Math.PI * 2)
        ctx.stroke()

        // Range labels
        const label = Math.round((rangeNM * i) / NUM_RINGS)
        ctx.fillStyle = 'rgba(0, 255, 65, 0.3)'
        ctx.font = '500 9px "JetBrains Mono", monospace'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'bottom'
        ctx.fillText(`${label}`, cx + 3, cy - r + 13)
        ctx.font = '400 7px "JetBrains Mono", monospace'
        ctx.fillStyle = 'rgba(0, 255, 65, 0.18)'
        ctx.fillText('NM', cx + 3, cy - r + 21)
      }

      // ─── Compass bearing lines ────────────────────────────────────
      const bearings = [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]
      const cardinals = { 0: 'N', 90: 'E', 180: 'S', 270: 'W' }

      bearings.forEach(deg => {
        const rad = (deg - 90) * Math.PI / 180
        const isCardinal = cardinals[deg] !== undefined
        ctx.strokeStyle = `rgba(0, 255, 65, ${isCardinal ? 0.12 : 0.035})`
        ctx.lineWidth = isCardinal ? 0.8 : 0.4
        ctx.beginPath()
        ctx.moveTo(cx + Math.cos(rad) * 12, cy + Math.sin(rad) * 12)
        ctx.lineTo(cx + Math.cos(rad) * maxR, cy + Math.sin(rad) * maxR)
        ctx.stroke()

        // Tick marks every 10 degrees
        if (deg % 30 === 0) {
          const tickInner = maxR - 6
          const tickOuter = maxR
          ctx.strokeStyle = `rgba(0, 255, 65, ${isCardinal ? 0.3 : 0.1})`
          ctx.lineWidth = isCardinal ? 1.5 : 0.8
          ctx.beginPath()
          ctx.moveTo(cx + Math.cos(rad) * tickInner, cy + Math.sin(rad) * tickInner)
          ctx.lineTo(cx + Math.cos(rad) * tickOuter, cy + Math.sin(rad) * tickOuter)
          ctx.stroke()
        }

        // Labels
        const labelR = maxR + 18
        const lx = cx + Math.cos(rad) * labelR
        const ly = cy + Math.sin(rad) * labelR
        ctx.fillStyle = `rgba(0, 255, 65, ${isCardinal ? 0.6 : 0.2})`
        ctx.font = isCardinal
          ? '700 13px "Orbitron", sans-serif'
          : '400 8px "JetBrains Mono", monospace'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(cardinals[deg] || `${deg}°`, lx, ly)
      })

      // ─── Center crosshair ────────────────────────────────────────
      ctx.strokeStyle = 'rgba(0, 255, 65, 0.2)'
      ctx.lineWidth = 0.8
      ctx.beginPath()
      ctx.moveTo(cx - 10, cy)
      ctx.lineTo(cx - 3, cy)
      ctx.moveTo(cx + 3, cy)
      ctx.lineTo(cx + 10, cy)
      ctx.moveTo(cx, cy - 10)
      ctx.lineTo(cx, cy - 3)
      ctx.moveTo(cx, cy + 3)
      ctx.lineTo(cx, cy + 10)
      ctx.stroke()

      // Center dot
      ctx.fillStyle = 'rgba(0, 255, 65, 0.4)'
      ctx.beginPath()
      ctx.arc(cx, cy, 2, 0, Math.PI * 2)
      ctx.fill()

      // ─── Sweep line with smooth trailing wedge ────────────────────
      sweepAngle.current += SWEEP_SPEED
      if (sweepAngle.current > Math.PI * 2) sweepAngle.current -= Math.PI * 2

      // Draw sweep as fading wedge using arc fill
      const sweepTrailAngle = 0.55
      const numSweepLines = 40
      for (let i = numSweepLines; i >= 0; i--) {
        const t = i / numSweepLines
        const alpha = (1 - t) * (1 - t) * 0.18 // quadratic falloff
        const angle = sweepAngle.current - t * sweepTrailAngle

        ctx.strokeStyle = `rgba(0, 255, 65, ${alpha})`
        ctx.lineWidth = 1.5
        ctx.beginPath()
        ctx.moveTo(cx, cy)
        ctx.lineTo(cx + Math.cos(angle) * maxR, cy + Math.sin(angle) * maxR)
        ctx.stroke()
      }

      // Bright sweep line
      ctx.save()
      ctx.strokeStyle = 'rgba(0, 255, 65, 0.7)'
      ctx.lineWidth = 2
      ctx.shadowColor = '#00ff41'
      ctx.shadowBlur = 20
      ctx.beginPath()
      ctx.moveTo(cx, cy)
      ctx.lineTo(
        cx + Math.cos(sweepAngle.current) * maxR,
        cy + Math.sin(sweepAngle.current) * maxR
      )
      ctx.stroke()
      ctx.restore()

      // ─── Conflict connection lines ────────────────────────────────
      conflicts.forEach(c => {
        const spA = smoothPositions.current[c.flight_a]
        const spB = smoothPositions.current[c.flight_b]
        if (!spA || !spB) return

        const posA = enuToCanvas(spA.x, spA.y)
        const posB = enuToCanvas(spB.x, spB.y)

        if (Math.hypot(spA.x, spA.y) > rangeM * 1.1 && Math.hypot(spB.x, spB.y) > rangeM * 1.1) return

        const time = timestamp / 1000
        let lineColor, glowColor, lineW
        if (c.severity === 'critical') {
          const pulse = 0.5 + Math.sin(time * 5) * 0.3
          lineColor = `rgba(255, 45, 45, ${pulse})`
          glowColor = '#ff2d2d'
          lineW = 2.5
        } else if (c.severity === 'warning') {
          const pulse = 0.35 + Math.sin(time * 3) * 0.2
          lineColor = `rgba(255, 149, 0, ${pulse})`
          glowColor = '#ff9500'
          lineW = 1.8
        } else {
          lineColor = 'rgba(255, 214, 10, 0.25)'
          glowColor = '#ffd60a'
          lineW = 1
        }

        ctx.save()
        ctx.strokeStyle = lineColor
        ctx.lineWidth = lineW
        ctx.shadowColor = glowColor
        ctx.shadowBlur = c.severity === 'critical' ? 15 : 8
        ctx.setLineDash([5, 5])
        ctx.beginPath()
        ctx.moveTo(posA.x, posA.y)
        ctx.lineTo(posB.x, posB.y)
        ctx.stroke()
        ctx.setLineDash([])
        ctx.restore()

        // TCPA label at midpoint
        const mx = (posA.x + posB.x) / 2
        const my = (posA.y + posB.y) / 2
        ctx.fillStyle = 'rgba(6, 10, 6, 0.8)'
        const tcpaText = `TCPA ${c.tcpa_sec.toFixed(0)}s`
        ctx.font = '600 8px "JetBrains Mono", monospace'
        const tw = ctx.measureText(tcpaText).width
        ctx.fillRect(mx - tw / 2 - 3, my - 12, tw + 6, 14)
        ctx.fillStyle = lineColor
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(tcpaText, mx, my - 5)
      })

      // ─── Aircraft blips ───────────────────────────────────────────
      Object.entries(flights).forEach(([callsign]) => {
        const sp = smoothPositions.current[callsign]
        if (!sp) return

        const distFromCenter = Math.hypot(sp.x, sp.y)
        if (distFromCenter > rangeM * 1.15) return

        const pos = enuToCanvas(sp.x, sp.y)

        // Update trails (throttle to every ~3 frames)
        if (!trailsRef.current[callsign]) {
          trailsRef.current[callsign] = { points: [], counter: 0 }
        }
        const trail = trailsRef.current[callsign]
        trail.counter++
        if (trail.counter % 3 === 0) {
          trail.points.push({ x: pos.x, y: pos.y })
          if (trail.points.length > TRAIL_LENGTH) trail.points.shift()
        }

        // Draw trail with smooth gradient
        if (trail.points.length > 1) {
          for (let i = 1; i < trail.points.length; i++) {
            const alpha = (i / trail.points.length) * 0.35
            const size = 0.8 + (i / trail.points.length) * 1.2
            ctx.fillStyle = `rgba(0, 255, 65, ${alpha})`
            ctx.beginPath()
            ctx.arc(trail.points[i].x, trail.points[i].y, size, 0, Math.PI * 2)
            ctx.fill()
          }
        }

        const isSelected = selectedFlight === callsign
        const conflictData = conflicts.find(c => c.flight_a === callsign || c.flight_b === callsign)
        const isConflict = !!conflictData

        // ─── Aircraft icon ──────────────────────────────────────
        const headingRad = (sp.heading - 90) * Math.PI / 180
        const triSize = isSelected ? 8 : 6

        ctx.save()
        ctx.translate(pos.x, pos.y)
        ctx.rotate(headingRad)

        // Aircraft shape
        ctx.beginPath()
        ctx.moveTo(triSize * 1.6, 0)
        ctx.lineTo(-triSize * 0.6, -triSize * 0.9)
        ctx.lineTo(-triSize * 0.2, 0)
        ctx.lineTo(-triSize * 0.6, triSize * 0.9)
        ctx.closePath()

        if (isConflict) {
          const colors = {
            critical: ['#ff2d2d', 12],
            warning: ['#ff9500', 9],
            caution: ['#ffd60a', 7],
          }
          const [col, blur] = colors[conflictData.severity] || ['#ffd60a', 7]
          ctx.fillStyle = col
          ctx.shadowColor = col
          ctx.shadowBlur = blur
        } else {
          ctx.fillStyle = isSelected ? '#00ff41' : 'rgba(0, 204, 51, 0.9)'
          ctx.shadowColor = '#00ff41'
          ctx.shadowBlur = isSelected ? 14 : 5
        }
        ctx.fill()
        ctx.restore()

        // ─── Selection ring + pulse ─────────────────────────────
        if (isSelected) {
          ctx.strokeStyle = 'rgba(0, 255, 65, 0.5)'
          ctx.lineWidth = 1.5
          ctx.beginPath()
          ctx.arc(pos.x, pos.y, 16, 0, Math.PI * 2)
          ctx.stroke()

          const pulseR = 16 + Math.sin(timestamp / 250) * 4
          ctx.strokeStyle = `rgba(0, 255, 65, ${0.2 + Math.sin(timestamp / 250) * 0.1})`
          ctx.lineWidth = 1
          ctx.beginPath()
          ctx.arc(pos.x, pos.y, pulseR, 0, Math.PI * 2)
          ctx.stroke()
        }

        // ─── Labels ─────────────────────────────────────────────
        if (showLabels) {
          const lx = pos.x + 12
          const ly = pos.y - 12

          // Callsign
          ctx.font = `${isSelected ? '700' : '500'} 10px "JetBrains Mono", monospace`
          ctx.textAlign = 'left'
          ctx.textBaseline = 'middle'
          const text = callsign
          const textW = ctx.measureText(text).width

          // Background box
          ctx.fillStyle = 'rgba(5, 9, 5, 0.88)'
          ctx.fillRect(lx - 3, ly - 8, textW + 6, 20)
          ctx.strokeStyle = 'rgba(0, 255, 65, 0.08)'
          ctx.lineWidth = 0.5
          ctx.strokeRect(lx - 3, ly - 8, textW + 6, 20)

          ctx.fillStyle = isConflict
            ? (conflictData.severity === 'critical' ? '#ff2d2d' : '#ff9500')
            : (isSelected ? '#00ff41' : 'rgba(200, 247, 197, 0.8)')
          ctx.fillText(text, lx, ly)

          // Altitude
          const altFL = Math.round(sp.alt * 3.28084 / 100)
          ctx.font = '400 8px "JetBrains Mono", monospace'
          ctx.fillStyle = 'rgba(0, 255, 65, 0.35)'
          ctx.fillText(`FL${altFL}`, lx, ly + 10)
        }

        // ─── Speed vector ───────────────────────────────────────
        if (showVectors) {
          const vx = sp.speed * KNOT_TO_MPS * Math.sin(sp.heading * Math.PI / 180)
          const vy = sp.speed * KNOT_TO_MPS * Math.cos(sp.heading * Math.PI / 180)
          const velScale = (canvasSize / 2 - 50) / rangeM * 60
          ctx.strokeStyle = 'rgba(0, 255, 65, 0.12)'
          ctx.lineWidth = 0.6
          ctx.setLineDash([2, 3])
          ctx.beginPath()
          ctx.moveTo(pos.x, pos.y)
          ctx.lineTo(pos.x + vx * velScale, pos.y - vy * velScale)
          ctx.stroke()
          ctx.setLineDash([])
        }
      })

      // ─── Outer rim glow ───────────────────────────────────────────
      const rimGrad = ctx.createRadialGradient(cx, cy, maxR - 4, cx, cy, maxR + 3)
      rimGrad.addColorStop(0, 'rgba(0, 255, 65, 0)')
      rimGrad.addColorStop(0.6, 'rgba(0, 255, 65, 0.04)')
      rimGrad.addColorStop(1, 'rgba(0, 255, 65, 0.18)')
      ctx.strokeStyle = rimGrad
      ctx.lineWidth = 3
      ctx.beginPath()
      ctx.arc(cx, cy, maxR, 0, Math.PI * 2)
      ctx.stroke()

      animRef.current = requestAnimationFrame(draw)
    }

    animRef.current = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(animRef.current)
  }, [canvasSize, targetPositions, conflicts, selectedFlight, enuToCanvas, rangeM, rangeNM, showLabels, showVectors, flights])

  return (
    <div className="radar-container">
      <canvas
        ref={canvasRef}
        className="radar-canvas"
        style={{ width: canvasSize, height: canvasSize }}
        onClick={handleClick}
      />

      {/* Radar overlay info */}
      <div className="radar-overlay">
        <div className="radar-overlay-line">Mode: Surveillance</div>
        <div className="radar-overlay-line">Range: {rangeNM} NM</div>
        <div className="radar-overlay-line">Origin: KJFK</div>
      </div>

      {/* Radar controls */}
      <div className="radar-controls">
        <div className="radar-ctrl-group">
          <label className="radar-ctrl-label">Range</label>
          <input
            type="range"
            className="radar-ctrl-slider"
            min="10"
            max="80"
            step="5"
            value={rangeNM}
            onChange={e => setRangeNM(parseInt(e.target.value))}
            id="range-slider"
          />
          <span className="radar-ctrl-value">{rangeNM} NM</span>
        </div>
        <button
          className={`radar-ctrl-toggle ${showLabels ? 'active' : ''}`}
          onClick={() => setShowLabels(v => !v)}
          id="toggle-labels"
        >
          Labels
        </button>
        <button
          className={`radar-ctrl-toggle ${showVectors ? 'active' : ''}`}
          onClick={() => setShowVectors(v => !v)}
          id="toggle-vectors"
        >
          Vectors
        </button>
      </div>

      <div className="radar-range-label">
        H-SEP: 5 NM &bull; V-SEP: 1000 FT &bull; Horizon: 600s
      </div>
    </div>
  )
}
