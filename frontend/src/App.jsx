import { useState } from 'react'
import { v4 as uuidv4 } from 'uuid'
import { StatusBar } from './components/StatusBar'
import { VideoPanel } from './components/VideoPanel'
import { ROIPanel } from './components/ROIPanel'

// Stable session ID for this browser tab
const SESSION_ID = uuidv4()

export default function App() {
  const [latestAck, setLatestAck] = useState(null)

  return (
    <div style={styles.root}>
      <StatusBar sessionId={SESSION_ID} />

      <main style={styles.main}>
        <div style={styles.titleRow}>
          <h1 style={styles.title}>REAL-TIME FACE DETECTION</h1>
          <p style={styles.sub}>Axis-aligned bounding box · WebSocket streaming · PostgreSQL ROI storage</p>
        </div>

        <div style={styles.grid}>
          <div style={styles.videoCol}>
            <VideoPanel sessionId={SESSION_ID} onRoiUpdate={setLatestAck} />
          </div>
          <div style={styles.roiCol}>
            <ROIPanel sessionId={SESSION_ID} latestAck={latestAck} />
          </div>
        </div>
      </main>
    </div>
  )
}

const styles = {
  root: { display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' },
  main: { flex: 1, padding: '20px 24px', display: 'flex', flexDirection: 'column', gap: 20, overflow: 'auto' },
  titleRow: { borderLeft: '3px solid #00ff5a', paddingLeft: 16 },
  title: {
    fontFamily: 'Rajdhani, sans-serif', fontWeight: 700, fontSize: 26,
    color: '#e0f0ff', letterSpacing: 4, textTransform: 'uppercase',
  },
  sub: { fontFamily: 'Share Tech Mono, monospace', fontSize: 11, color: '#5a7a8a', marginTop: 4, letterSpacing: 1 },
  grid: {
    display: 'grid',
    gridTemplateColumns: '1fr 1fr',
    gap: 16,
    flex: 1,
    minHeight: 0,
  },
  videoCol: { display: 'flex', flexDirection: 'column' },
  roiCol: { display: 'flex', flexDirection: 'column', overflow: 'hidden' },
}
