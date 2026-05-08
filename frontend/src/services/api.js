const API_BASE = import.meta.env.VITE_API_URL || '/api'

export async function fetchROIs(sessionId, skip = 0, limit = 100) {
  const res = await fetch(`${API_BASE}/rois/${sessionId}?skip=${skip}&limit=${limit}`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function fetchLatestROI(sessionId) {
  const res = await fetch(`${API_BASE}/rois/${sessionId}/latest`)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export async function fetchHealth() {
  const res = await fetch('/health')
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}
