import { useState, useEffect, useRef } from 'react'
import { fetchROIs } from '../services/api'

export function ROIPanel({ sessionId, latestAck }) {
  const [rois, setRois] = useState([])
  const [total, setTotal] = useState(0)
  const tableRef = useRef(null)

  // Poll ROI data every 2s
  useEffect(() => {
    if (!sessionId) return
    const load = async () => {
      try {
        const data = await fetchROIs(sessionId, 0, 100)
        setRois(data.rois.slice(-50).reverse()) // show latest 50
        setTotal(data.total)
      } catch (_) {}
    }
    load()
    const id = setInterval(load, 2000)
    return () => clearInterval(id)
  }, [sessionId])

  const currentROI = latestAck?.roi

  return (
    <div style={styles.wrapper}>
      <div style={styles.header}>
        <span style={styles.label}>ROI DATABASE</span>
        <span style={styles.total}>{total} RECORDS</span>
      </div>

      {currentROI && (
        <div style={styles.liveBox}>
          <div style={styles.liveLabel}>◉ LIVE DETECTION</div>
          <div style={styles.liveGrid}>
            {[
              ['X', currentROI.x],
              ['Y', currentROI.y],
              ['W', currentROI.width],
              ['H', currentROI.height],
            ].map(([k, v]) => (
              <div key={k} style={styles.liveCell}>
                <span style={styles.liveCellLabel}>{k}</span>
                <span style={styles.liveCellValue}>{v}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div style={styles.tableWrapper} ref={tableRef}>
        <table style={styles.table}>
          <thead>
            <tr>
              {['FRAME', 'X', 'Y', 'W', 'H', 'CONF', 'TIME'].map(h => (
                <th key={h} style={styles.th}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rois.length === 0 ? (
              <tr>
                <td colSpan={7} style={styles.empty}>— awaiting detections —</td>
              </tr>
            ) : (
              rois.map((r, i) => (
                <tr key={r.id} style={i === 0 ? styles.rowLatest : styles.row}>
                  <td style={styles.td}>{r.frame_number}</td>
                  <td style={styles.td}>{r.x}</td>
                  <td style={styles.td}>{r.y}</td>
                  <td style={styles.td}>{r.width}</td>
                  <td style={styles.td}>{r.height}</td>
                  <td style={styles.td}>{r.confidence != null ? r.confidence.toFixed(2) : '—'}</td>
                  <td style={{ ...styles.td, color: '#5a7a8a' }}>
                    {new Date(r.timestamp).toLocaleTimeString()}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  )
}

const styles = {
  wrapper: {
    display: 'flex', flexDirection: 'column', gap: 12,
    background: '#0d1117', border: '1px solid #1e2d3d', borderRadius: 4,
    padding: 16, height: '100%',
  },
  header: { display: 'flex', justifyContent: 'space-between', alignItems: 'center' },
  label: { fontFamily: 'Share Tech Mono, monospace', fontSize: 11, color: '#5a7a8a', letterSpacing: 2 },
  total: { fontFamily: 'Share Tech Mono, monospace', fontSize: 11, color: '#00ff5a' },
  liveBox: {
    background: 'rgba(0,255,90,0.05)', border: '1px solid rgba(0,255,90,0.3)',
    borderRadius: 2, padding: '10px 14px',
  },
  liveLabel: { fontFamily: 'Share Tech Mono, monospace', fontSize: 10, color: '#00ff5a', letterSpacing: 2, marginBottom: 8 },
  liveGrid: { display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8 },
  liveCell: { display: 'flex', flexDirection: 'column', gap: 2 },
  liveCellLabel: { fontFamily: 'Share Tech Mono, monospace', fontSize: 9, color: '#5a7a8a' },
  liveCellValue: { fontFamily: 'Share Tech Mono, monospace', fontSize: 18, color: '#00ff5a', fontWeight: 700 },
  tableWrapper: { overflowY: 'auto', flex: 1, borderRadius: 2 },
  table: { width: '100%', borderCollapse: 'collapse', fontFamily: 'Share Tech Mono, monospace', fontSize: 11 },
  th: {
    padding: '6px 10px', textAlign: 'left', color: '#5a7a8a', letterSpacing: 1,
    borderBottom: '1px solid #1e2d3d', background: '#080c10', position: 'sticky', top: 0,
  },
  td: { padding: '5px 10px', color: '#e0f0ff', borderBottom: '1px solid rgba(30,45,61,0.5)' },
  row: {},
  rowLatest: { background: 'rgba(0,255,90,0.06)' },
  empty: { padding: '20px 10px', textAlign: 'center', color: '#1e2d3d', letterSpacing: 2 },
}
