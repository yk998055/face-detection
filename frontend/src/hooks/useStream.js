import { useRef, useState, useCallback, useEffect } from 'react'

const WS_BASE = import.meta.env.VITE_WS_URL || `ws://${window.location.host}`

export function useStream(sessionId, canvasRef) {
  const wsRef = useRef(null)
  const [streaming, setStreaming] = useState(false)
  const [fps, setFps] = useState(0)
  const frameTimesRef = useRef([])

  const connect = useCallback(() => {
    if (wsRef.current) return

    const ws = new WebSocket(`${WS_BASE}/api/stream/ws/${sessionId}`)
    ws.binaryType = 'arraybuffer'
    wsRef.current = ws

    ws.onopen = () => setStreaming(true)

    ws.onmessage = (e) => {
      // Use ImageBitmap - much faster than Blob URL + Image element
      createImageBitmap(new Blob([e.data], { type: 'image/jpeg' })).then(bitmap => {
        const canvas = canvasRef.current
        if (!canvas) { bitmap.close(); return }
        const ctx = canvas.getContext('2d', { alpha: false })
        if (canvas.width !== bitmap.width) canvas.width = bitmap.width
        if (canvas.height !== bitmap.height) canvas.height = bitmap.height
        ctx.drawImage(bitmap, 0, 0)
        bitmap.close()

        const now = performance.now()
        frameTimesRef.current.push(now)
        frameTimesRef.current = frameTimesRef.current.filter(t => now - t < 1000)
        setFps(frameTimesRef.current.length)
      })
    }

    ws.onclose = () => {
      setStreaming(false)
      wsRef.current = null
    }

    ws.onerror = () => {
      setStreaming(false)
      wsRef.current?.close()
      wsRef.current = null
    }
  }, [sessionId, canvasRef])

  const disconnect = useCallback(() => {
    wsRef.current?.close()
    wsRef.current = null
    setStreaming(false)
  }, [])

  // Auto-connect when sessionId is set
  useEffect(() => {
    if (sessionId) connect()
    return () => disconnect()
  }, [sessionId])

  return { streaming, fps, disconnect }
}
