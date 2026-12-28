import { useEffect, useRef, useState } from 'react'

export function useWebSocket(organizationId: string | null) {
  const socketRef = useRef<WebSocket | null>(null)
  const [connected, setConnected] = useState(false)
  const [lastEvent, setLastEvent] = useState<Record<string, unknown> | null>(null)

  useEffect(() => {
    if (!organizationId) return
    const token = localStorage.getItem('incident_sense_access_token')
    if (!token) return

    let reconnectTimer: number | undefined
    const connect = () => {
      const websocketProtocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const configuredWebsocketHost = import.meta.env.VITE_WS_HOST?.trim()
      const isLocalWebsocketHost = configuredWebsocketHost?.includes('127.0.0.1') || configuredWebsocketHost?.includes('localhost')
      const websocketHost = import.meta.env.PROD
        ? (configuredWebsocketHost && !isLocalWebsocketHost ? configuredWebsocketHost : 'triagestrand-6.onrender.com')
        : (configuredWebsocketHost || window.location.host)
      const socket = new WebSocket(`${websocketProtocol}//${websocketHost}/ws/smartdesk/?organization=${organizationId}&token=${token}`)
      socketRef.current = socket
      socket.onopen = () => setConnected(true)
      socket.onclose = () => {
        setConnected(false)
        reconnectTimer = window.setTimeout(connect, 3000)
      }
      socket.onmessage = (message) => {
        try { setLastEvent(JSON.parse(message.data)) } catch { setLastEvent(null) }
      }
    }

    connect()
    return () => {
      if (reconnectTimer) window.clearTimeout(reconnectTimer)
      socketRef.current?.close()
    }
  }, [organizationId])

  return { connected, lastEvent }
}
