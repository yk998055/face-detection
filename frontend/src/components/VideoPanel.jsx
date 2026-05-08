import { useRef, useState, useEffect, useCallback } from 'react'
import { useIngest } from '../hooks/useIngest'
import { useStream } from '../hooks/useStream'

export function VideoPanel({ sessionId, onRoiUpdate }) {
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const [camActive, setCamActive] = useState(false)
  const [error, setError] = useState(null)

  const { start: startIngest, stop: stopIngest, connected, frameCount, lastAck } = useIngest(sessionId)
  const { streaming, fps } = useStream(sessionId, canvasRef)

  useEffect(() => {
    if (lastAck?.roi) onRoiUpdate?.(lastAck)
  }, [lastAck])

  const startCamera = useCallback(async () => {
    setError(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'user' },
        audio: false,
      })
      videoRef.current.srcObject = stream
      await videoRef.current.play()
      setCamActive(true)
      setTimeout(() => startIngest(videoRef.current, 15), 300)
    } catch (e) {
      setError(e.message || 'Camera access denied')
    }
  }, [startIngest])

  const stopCamera = useCallback(() => {
    stopIngest()
    const tracks = videoRef.current?.srcObject?.getTracks() || []
    tracks.forEach(t => t.stop())
    if (videoRef.current) videoRef.current.srcObject = null
    setCamActive(false)
  }, [stopIngest])

  return (
    <div style={styles.wrapper}>
      <video ref={videoRef} style={{ display: 'none' }} muted playsInline />

      <div style={styles.header}>
        <span style={styles.label}>PROCESSED STREAM</span>
        <div style={styles.badges}>
          <Badge colour={streaming ? 'green' : 'dim'} text={streaming ? `${fps} FPS` : 'OFFLINE'} />
          <Badge colour={connected ? 'green' : 'dim'} text={connected ? 'SENDING' : 'IDLE'} />
        </div>
      </div>

      <div style={styles.canvasWrapper}>
        <canvas ref={canvasRef} style={styles.canvas} />
        {!streaming && (
          <div style={styles.placeholder}>
            <div style={styles.scanline} />
            <span style={styles.placeholderText}>
              {error ? `⚠ ${error}` : 'NO SIGNAL'}
            </span>
          </div>
        )}
      </div>

      <div style={styles.controls}>
        {!camActive ? (
          <button style={styles.btn} onClick={startCamera}>▶ START CAMERA</button>
        ) : (
          <button style={{ ...styles.btn, ...styles.btnRed }} onClick={stopCamera}>■ STOP</button>
        )}
        <span style={styles.counter}>FRAMES: {frameCount.toString().padStart(6, '0')}</span>
      </div>
    </div>
  )
}

function Badge({ colour, text }) {
  const colours = {
    green: { background: 'rgba(0,255,90,0.15)', color: '#00ff5a', border: '1px solid #00ff5a' },
    dim:   { background: 'rgba(255,255,255,0.05)', color: '#5a7a8a', border: '1px solid #1e2d3d' },
  }
  return <span style={{ ...styles.badge, ...colours[colour] }}>{text}</span>
}

const styles = {
  wrapper: {
    display: 'flex', flexDirection: 'column', gap: 12,
    background: '#0d1117', border: '1px solid #1e2d3d', borderRadius: 4,
    padding: 16,
  },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  label: { fontFamily: 'Share Tech Mono, monospace', fontSize: 11, color: '#5a7a8a', letterSpacing: 2 },
  badges: { display: 'flex', gap: 8 },
  badge: { fontFamily: 'Share Tech Mono, monospace', fontSize: 10, padding: '3px 8px', borderRadius: 2, letterSpacing: 1 },
  canvasWrapper: { position: 'relative', width: '100%', background: '#080c10', borderRadius: 2, overflow: 'hidden', minHeight: 300 },
  canvas: { width: '100%', height: 'auto', display: 'block' },
  placeholder: {
    position: 'absolute', inset: 0, display: 'flex', alignItems: 'center', justifyContent: 'center',
    flexDirection: 'column',
  },
  scanline: {
    position: 'absolute', inset: 0,
    background: 'repeating-linear-gradient(0deg, transparent, transparent 2px, rgba(0,255,90,0.03) 2px, rgba(0,255,90,0.03) 4px)',
    pointerEvents: 'none',
  },
  placeholderText: { fontFamily: 'Share Tech Mono, monospace', color: '#1e2d3d', fontSize: 14, letterSpacing: 4 },
  controls: { display: 'flex', alignItems: 'center', justifyContent: 'space-between' },
  btn: {
    fontFamily: 'Rajdhani, sans-serif', fontWeight: 700, fontSize: 13, letterSpacing: 2,
    padding: '8px 20px', background: 'rgba(0,255,90,0.1)', color: '#00ff5a',
    border: '1px solid #00ff5a', borderRadius: 2, cursor: 'pointer',
    transition: 'background 0.2s',
  },
  btnRed: { background: 'rgba(255,59,59,0.1)', color: '#ff3b3b', border: '1px solid #ff3b3b' },
  counter: { fontFamily: 'Share Tech Mono, monospace', fontSize: 11, color: '#5a7a8a' },
}
