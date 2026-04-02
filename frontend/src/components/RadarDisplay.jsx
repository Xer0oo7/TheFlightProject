import { useRef, useEffect, useCallback, useState } from 'react'

// ─── Constants ──────────────────────────────────────────────────────────────
const ORIGIN_LAT = 40.6413
const ORIGIN_LON = -73.7781
const R_EARTH = 6371000.0
const KNOT_TO_MPS = 0.514444
const RANGE_NM = 30 // Nautical miles radar range
const RANGE_M = RANGE_NM * 1852 // Convert to meters
const SWEEP_SPEED = 0.025 // radians per frame
const NUM_RINGS = 5
const TRAIL_LENGTH = 8

function latLonToENU(lat, lon) {
  const latR = (lat * Math.PI) / 180
  const lonR = (lon * Math.PI) / 180
  const lat0R = (ORIGIN_LAT * Math.PI) / 180
  const lon0R = (ORIGIN_LON * Math.PI) / 180
  const x = R_EARTH * (lonR - lon0R) * Math.cos((latR + lat0R) / 2)
  const y = R_EARTH * (latR - lat0R)
  return { x, y }
}

export default function RadarDisplay({ flights, conflicts, selectedFlight, onSelectFlight }) {
  const canvasRef = useRef(null)
  const animRef = useRef(null)
  const sweepAngle = useRef(0)
  const trailsRef = useRef({})
  const [canvasSize, setCanvasSize] = useState(600)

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

  // Convert ENU to canvas coordinates
  const enuToCanvas = useCallback((enuX, enuY) => {
    const cx = canvasSize / 2
    const cy = canvasSize / 2
    const scale = (canvasSize / 2 - 40) / RANGE_M
    return {
      x: cx + enuX * scale,
      y: cy - enuY * scale, // Y is inverted
    }
  }, [canvasSize])

  // Click handler for selecting aircraft
  const handleClick = useCallback((e) => {
    const canvas = canvasRef.current
    if (!canvas) return
    const rect = canvas.getBoundingClientRect()
    const mx = (e.clientX - rect.left) * (canvas.width / rect.width)
    const my = (e.clientY - rect.top) * (canvas.height / rect.height)

    let closest = null
    let closestDist = 20 // pixel threshold

    Object.entries(flights).forEach(([callsign, f]) => {
      const enu = latLonToENU(f.current_lat, f.current_lon)
      const pos = enuToCanvas(enu.x, enu.y)
      const dist = Math.hypot(mx - pos.x, my - pos.y)
      if (dist < closestDist) {
        closestDist = dist
        closest = callsign
      }
    })

    onSelectFlight(closest)
  }, [flights, enuToCanvas, onSelectFlight])

  // Main render loop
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
    const maxR = canvasSize / 2 - 40

    function draw() {
      // Clear
      ctx.fillStyle = '#060a06'
      ctx.fillRect(0, 0, canvasSize, canvasSize)

      // ─── Radar background glow ────────────────────────────────────
      const bgGrad = ctx.createRadialGradient(cx, cy, 0, cx, cy, maxR)
      bgGrad.addColorStop(0, 'rgba(0, 255, 65, 0.03)')
      bgGrad.addColorStop(0.5, 'rgba(0, 255, 65, 0.015)')
      bgGrad.addColorStop(1, 'rgba(0, 255, 65, 0.005)')
      ctx.fillStyle = bgGrad
      ctx.beginPath()
      ctx.arc(cx, cy, maxR, 0, Math.PI * 2)
      ctx.fill()

      // ─── Range rings ──────────────────────────────────────────────
      for (let i = 1; i <= NUM_RINGS; i++) {
        const r = (maxR * i) / NUM_RINGS
        ctx.strokeStyle = `rgba(0, 255, 65, ${i === NUM_RINGS ? 0.2 : 0.07})`
        ctx.lineWidth = i === NUM_RINGS ? 1.5 : 0.5
        ctx.beginPath()
        ctx.arc(cx, cy, r, 0, Math.PI * 2)
        ctx.stroke()

        // Range labels
        const rangeLabelNM = Math.round((RANGE_NM * i) / NUM_RINGS)
        ctx.fillStyle = 'rgba(0, 255, 65, 0.25)'
        ctx.font = '9px "JetBrains Mono"'
        ctx.textAlign = 'center'
        ctx.fillText(`${rangeLabelNM} NM`, cx, cy - r + 12)
      }

      // ─── Compass bearing lines ────────────────────────────────────
      const bearings = [0, 30, 60, 90, 120, 150, 180, 210, 240, 270, 300, 330]
      const cardinals = { 0: 'N', 90: 'E', 180: 'S', 270: 'W' }

      bearings.forEach(deg => {
        const rad = (deg - 90) * Math.PI / 180
        const isCardinal = cardinals[deg] !== undefined
        const lineAlpha = isCardinal ? 0.12 : 0.04
        const labelAlpha = isCardinal ? 0.5 : 0.2

        ctx.strokeStyle = `rgba(0, 255, 65, ${lineAlpha})`
        ctx.lineWidth = isCardinal ? 1 : 0.5
        ctx.beginPath()
        ctx.moveTo(cx, cy)
        ctx.lineTo(cx + Math.cos(rad) * maxR, cy + Math.sin(rad) * maxR)
        ctx.stroke()

        // Labels
        const labelR = maxR + 16
        const lx = cx + Math.cos(rad) * labelR
        const ly = cy + Math.sin(rad) * labelR
        ctx.fillStyle = `rgba(0, 255, 65, ${labelAlpha})`
        ctx.font = isCardinal ? 'bold 12px "Orbitron"' : '8px "JetBrains Mono"'
        ctx.textAlign = 'center'
        ctx.textBaseline = 'middle'
        ctx.fillText(cardinals[deg] || `${deg}°`, lx, ly)
      })

      // ─── Center crosshair ────────────────────────────────────────
      ctx.strokeStyle = 'rgba(0, 255, 65, 0.15)'
      ctx.lineWidth = 0.5
      ctx.beginPath()
      ctx.moveTo(cx - 8, cy)
      ctx.lineTo(cx + 8, cy)
      ctx.moveTo(cx, cy - 8)
      ctx.lineTo(cx, cy + 8)
      ctx.stroke()

      // ─── Sweep line with trailing glow ────────────────────────────
      sweepAngle.current += SWEEP_SPEED
      if (sweepAngle.current > Math.PI * 2) sweepAngle.current -= Math.PI * 2

      // Sweep trail (fading wedge)
      const trailAngle = 0.6 // radians of trail
      const sweepGrad = ctx.createConicalGradient
        ? null // Not all browsers support this
        : null

      // Draw sweep trail as multiple arcs
      for (let i = 20; i >= 0; i--) {
        const alpha = (1 - i / 20) * 0.12
        const angle = sweepAngle.current - (i / 20) * trailAngle
        ctx.strokeStyle = `rgba(0, 255, 65, ${alpha})`
        ctx.lineWidth = 2
        ctx.beginPath()
        ctx.moveTo(cx, cy)
        ctx.lineTo(
          cx + Math.cos(angle) * maxR,
          cy + Math.sin(angle) * maxR
        )
        ctx.stroke()
      }

      // Bright sweep line
      ctx.strokeStyle = 'rgba(0, 255, 65, 0.6)'
      ctx.lineWidth = 2
      ctx.shadowColor = '#00ff41'
      ctx.shadowBlur = 15
      ctx.beginPath()
      ctx.moveTo(cx, cy)
      ctx.lineTo(
        cx + Math.cos(sweepAngle.current) * maxR,
        cy + Math.sin(sweepAngle.current) * maxR
      )
      ctx.stroke()
      ctx.shadowBlur = 0

      // ─── Conflict connection lines ────────────────────────────────
      conflicts.forEach(c => {
        const fa = flights[c.flight_a]
        const fb = flights[c.flight_b]
        if (!fa || !fb) return

        const enuA = latLonToENU(fa.current_lat, fa.current_lon)
        const enuB = latLonToENU(fb.current_lat, fb.current_lon)
        const posA = enuToCanvas(enuA.x, enuA.y)
        const posB = enuToCanvas(enuB.x, enuB.y)

        // Check if within radar range
        const distA = Math.hypot(enuA.x, enuA.y)
        const distB = Math.hypot(enuB.x, enuB.y)
        if (distA > RANGE_M && distB > RANGE_M) return

        const time = Date.now() / 1000
        let lineColor, glowColor
        if (c.severity === 'critical') {
          const pulse = 0.4 + Math.sin(time * 4) * 0.3
          lineColor = `rgba(255, 45, 45, ${pulse})`
          glowColor = '#ff2d2d'
        } else if (c.severity === 'warning') {
          const pulse = 0.3 + Math.sin(time * 3) * 0.2
          lineColor = `rgba(255, 149, 0, ${pulse})`
          glowColor = '#ff9500'
        } else {
          lineColor = 'rgba(255, 214, 10, 0.2)'
          glowColor = '#ffd60a'
        }

        ctx.strokeStyle = lineColor
        ctx.lineWidth = c.severity === 'critical' ? 2 : 1
        ctx.shadowColor = glowColor
        ctx.shadowBlur = c.severity === 'critical' ? 12 : 6
        ctx.setLineDash([4, 4])
        ctx.beginPath()
        ctx.moveTo(posA.x, posA.y)
        ctx.lineTo(posB.x, posB.y)
        ctx.stroke()
        ctx.setLineDash([])
        ctx.shadowBlur = 0

        // Midpoint TCPA label
        const mx = (posA.x + posB.x) / 2
        const my = (posA.y + posB.y) / 2
        ctx.fillStyle = lineColor
        ctx.font = 'bold 8px "JetBrains Mono"'
        ctx.textAlign = 'center'
        ctx.fillText(`TCPA ${c.tcpa_sec.toFixed(0)}s`, mx, my - 6)
      })

      // ─── Aircraft blips ───────────────────────────────────────────
      Object.entries(flights).forEach(([callsign, f]) => {
        const enu = latLonToENU(f.current_lat, f.current_lon)
        const distFromCenter = Math.hypot(enu.x, enu.y)

        // Skip if out of range
        if (distFromCenter > RANGE_M * 1.1) return

        const pos = enuToCanvas(enu.x, enu.y)

        // Update trails
        if (!trailsRef.current[callsign]) {
          trailsRef.current[callsign] = []
        }
        const trail = trailsRef.current[callsign]
        trail.push({ x: pos.x, y: pos.y })
        if (trail.length > TRAIL_LENGTH) trail.shift()

        // Draw trail dots
        trail.forEach((tp, idx) => {
          const alpha = (idx / trail.length) * 0.4
          const size = 1 + (idx / trail.length) * 1
          ctx.fillStyle = `rgba(0, 255, 65, ${alpha})`
          ctx.beginPath()
          ctx.arc(tp.x, tp.y, size, 0, Math.PI * 2)
          ctx.fill()
        })

        const isSelected = selectedFlight === callsign
        const isConflict = conflicts.some(c => c.flight_a === callsign || c.flight_b === callsign)

        // ─── Heading indicator (direction triangle) ─────────────
        const headingRad = (f.heading_deg - 90) * Math.PI / 180
        const triSize = isSelected ? 7 : 5

        ctx.save()
        ctx.translate(pos.x, pos.y)
        ctx.rotate(headingRad)

        // Aircraft icon (triangle pointing in direction of travel)
        ctx.beginPath()
        ctx.moveTo(triSize * 1.5, 0) // nose
        ctx.lineTo(-triSize, -triSize * 0.8) // left wing
        ctx.lineTo(-triSize * 0.5, 0) // tail indent
        ctx.lineTo(-triSize, triSize * 0.8) // right wing
        ctx.closePath()

        if (isConflict) {
          const conflictData = conflicts.find(c => c.flight_a === callsign || c.flight_b === callsign)
          if (conflictData?.severity === 'critical') {
            ctx.fillStyle = '#ff2d2d'
            ctx.shadowColor = '#ff2d2d'
            ctx.shadowBlur = 10
          } else if (conflictData?.severity === 'warning') {
            ctx.fillStyle = '#ff9500'
            ctx.shadowColor = '#ff9500'
            ctx.shadowBlur = 8
          } else {
            ctx.fillStyle = '#ffd60a'
            ctx.shadowColor = '#ffd60a'
            ctx.shadowBlur = 6
          }
        } else {
          ctx.fillStyle = isSelected ? '#00ff41' : '#00cc33'
          ctx.shadowColor = '#00ff41'
          ctx.shadowBlur = isSelected ? 12 : 4
        }

        ctx.fill()
        ctx.shadowBlur = 0
        ctx.restore()

        // ─── Selection ring ─────────────────────────────────────
        if (isSelected) {
          ctx.strokeStyle = 'rgba(0, 255, 65, 0.5)'
          ctx.lineWidth = 1.5
          ctx.beginPath()
          ctx.arc(pos.x, pos.y, 14, 0, Math.PI * 2)
          ctx.stroke()

          // Pulsing outer ring
          const pulseR = 14 + Math.sin(Date.now() / 300) * 3
          ctx.strokeStyle = 'rgba(0, 255, 65, 0.15)'
          ctx.lineWidth = 1
          ctx.beginPath()
          ctx.arc(pos.x, pos.y, pulseR, 0, Math.PI * 2)
          ctx.stroke()
        }

        // ─── Callsign label ─────────────────────────────────────
        const labelOffsetX = 10
        const labelOffsetY = -10
        ctx.font = `${isSelected ? 'bold ' : ''}9px "JetBrains Mono"`
        ctx.textAlign = 'left'
        ctx.textBaseline = 'middle'

        // Background
        const text = callsign
        const textW = ctx.measureText(text).width
        ctx.fillStyle = 'rgba(6, 10, 6, 0.85)'
        ctx.fillRect(
          pos.x + labelOffsetX - 2,
          pos.y + labelOffsetY - 6,
          textW + 4,
          12
        )

        ctx.fillStyle = isConflict ? (
          conflicts.find(c => c.flight_a === callsign || c.flight_b === callsign)?.severity === 'critical'
            ? '#ff2d2d' : '#ff9500'
        ) : (isSelected ? '#00ff41' : '#7dba7d')
        ctx.fillText(text, pos.x + labelOffsetX, pos.y + labelOffsetY)

        // Altitude label
        const altText = `FL${Math.round(f.current_alt_m * 3.28084 / 100)}`
        ctx.fillStyle = 'rgba(0, 255, 65, 0.3)'
        ctx.font = '7px "JetBrains Mono"'
        ctx.fillText(altText, pos.x + labelOffsetX, pos.y + labelOffsetY + 10)

        // Speed vector line
        const vx = f.speed_knots * KNOT_TO_MPS * Math.sin(f.heading_deg * Math.PI / 180)
        const vy = f.speed_knots * KNOT_TO_MPS * Math.cos(f.heading_deg * Math.PI / 180)
        const velScale = (canvasSize / 2 - 40) / RANGE_M * 60 // 60 second projection
        ctx.strokeStyle = 'rgba(0, 255, 65, 0.15)'
        ctx.lineWidth = 0.5
        ctx.beginPath()
        ctx.moveTo(pos.x, pos.y)
        ctx.lineTo(pos.x + vx * velScale, pos.y - vy * velScale)
        ctx.stroke()
      })

      // ─── Outer rim glow ───────────────────────────────────────────
      const rimGrad = ctx.createRadialGradient(cx, cy, maxR - 5, cx, cy, maxR + 2)
      rimGrad.addColorStop(0, 'rgba(0, 255, 65, 0)')
      rimGrad.addColorStop(0.7, 'rgba(0, 255, 65, 0.05)')
      rimGrad.addColorStop(1, 'rgba(0, 255, 65, 0.15)')
      ctx.strokeStyle = rimGrad
      ctx.lineWidth = 3
      ctx.beginPath()
      ctx.arc(cx, cy, maxR, 0, Math.PI * 2)
      ctx.stroke()

      animRef.current = requestAnimationFrame(draw)
    }

    draw()
    return () => cancelAnimationFrame(animRef.current)
  }, [canvasSize, flights, conflicts, selectedFlight, enuToCanvas])

  return (
    <div className="radar-container">
      <canvas
        ref={canvasRef}
        className="radar-canvas"
        style={{ width: canvasSize, height: canvasSize }}
        onClick={handleClick}
      />
      <div className="radar-overlay">
        <div className="radar-overlay-line">Mode: Normal</div>
        <div className="radar-overlay-line">Range: {RANGE_NM} NM</div>
        <div className="radar-overlay-line">Origin: JFK</div>
      </div>
      <div className="radar-range-label">
        Horizontal Threshold: 5 NM • Vertical: 1000 FT • Horizon: 600s
      </div>
    </div>
  )
}
