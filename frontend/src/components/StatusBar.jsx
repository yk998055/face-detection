import { useState, useEffect } from 'react'
import { fetchHealth } from '../services/api'

export function StatusBar({ sessionId }) {
  const [health, setHealth] = useState(null)

  useEffect(() => {
    const check = async () => {
      try {
        const data = await fetchHealth()
        setHealth(data)
      } catch (_) {
        setHealth(null)
      }
    }
    check()
    const id = setInterval(check, 10000)
    return () => clearInterval(id)
  }, [])

  return (
    <div style={styles.bar}>
      <div style={styles.left}>
        <span style={styles.logo}>◈ FACE-DET</span>
        <span style={styles.sep}>|</span>
        <span style={styles.dim}>SESSION</span>
        <span style={styles.session}>{sessionId}</span>
      </div>
      <div style={styles.right}>
        <span style={styles.dim}>API</span>
        <span style={{ ...styles.dot, background: health ? '#00ff5a' : '#ff3b3b' }} />
        <span style={styles.dim}>DB</span>
        <span style={{ ...styles.dot, background: health?.database === 'connected' ? '#00ff5a' : '#ff3b3b' }} />
        {health && <span style={styles.version}>v{health.version}</span>}
      </div>
    </div>
  )
}

const styles = {
  bar: {
    display: 'flex', justifyContent: 'space-between', alignItems: 'center',
    padding: '10px 20px', background: '#0d1117', borderBottom: '1px solid #1e2d3d',
    fontFamily: 'Share Tech Mono, monospace', fontSize: 12,
  },
  left: { display: 'flex', alignItems: 'center', gap: 12 },
  right: { display: 'flex', alignItems: 'center', gap: 8 },
  logo: { color: '#00ff5a', fontWeight: 700, letterSpacing: 3, fontSize: 14 },
  sep: { color: '#1e2d3d' },
  dim: { color: '#5a7a8a', letterSpacing: 1 },
  session: { color: '#00ff5a', fontSize: 11 },
  dot: { width: 7, height: 7, borderRadius: '50%', display: 'inline-block' },
  version: { color: '#1e2d3d' },
}
