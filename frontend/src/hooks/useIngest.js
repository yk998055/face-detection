import { useRef, useState, useCallback } from 'react'

const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`

export function useIngest(sessionId) {
  const wsRef = useRef(null)
  const canvasRef = useRef(document.createElement('canvas'))
  const [connected, setConnected] = useState(false)
  const [frameCount, setFrameCount] = useState(0)
  const [lastAck, setLastAck] = useState(null)
  const intervalRef = useRef(null)

  const start = useCallback((videoEl, fps = 15) => {
    if (wsRef.current) return

    const ws = new WebSocket(`${WS_BASE}/api/ingest/${sessionId}`)
    ws.binaryType = 'arraybuffer'
    wsRef.current = ws

    ws.onopen = () => {
      setConnected(true)

      const canvas = canvasRef.current
      const ctx = canvas.getContext('2d')
      const interval = 1000 / fps

      intervalRef.current = setInterval(() => {
        if (ws.readyState !== WebSocket.OPEN) return
        if (!videoEl.videoWidth) return

        canvas.width = videoEl.videoWidth
        canvas.height = videoEl.videoHeight
        ctx.drawImage(videoEl, 0, 0)

        canvas.toBlob(blob => {
          if (!blob || ws.readyState !== WebSocket.OPEN) return
          blob.arrayBuffer().then(buf => ws.send(buf))
        }, 'image/jpeg', 0.8)

        setFrameCount(c => c + 1)
      }, interval)
    }

    ws.onmessage = (e) => {
      try {
        const data = JSON.parse(e.data)
        setLastAck(data)
      } catch (_) {}
    }

    ws.onclose = () => {
      setConnected(false)
      clearInterval(intervalRef.current)
    }

    ws.onerror = (err) => {
      console.error('Ingest WS error', err)
      setConnected(false)
    }
  }, [sessionId])

  const stop = useCallback(() => {
    clearInterval(intervalRef.current)
    wsRef.current?.close()
    wsRef.current = null
    setConnected(false)
  }, [])

  return { start, stop, connected, frameCount, lastAck }
}
