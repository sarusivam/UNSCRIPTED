import { useCallback, useEffect, useRef, useState } from 'react'
import type { RepEvent, Reply, SavedRep } from './session'

export function useRepSocket(sessionId: string | null) {
  const socket = useRef<WebSocket | null>(null)
  const pending = useRef<RepEvent | null>(null)
  const timeout = useRef<number | undefined>(undefined)
  const [reps, setReps] = useState<SavedRep[]>([])
  const [connection, setConnection] = useState<'connecting' | 'connected' | 'disconnected'>('disconnected')
  const [waiting, setWaiting] = useState(false)
  const [error, setError] = useState('')
  const [attempt, reconnect] = useState(0)

  const send = useCallback((connectionSocket: WebSocket, event: RepEvent) => {
    clearTimeout(timeout.current)
    setWaiting(true)
    connectionSocket.send(JSON.stringify(event))
    timeout.current = window.setTimeout(() => {
      setError('No acknowledgement arrived. Reconnect to retry the same rep.')
      connectionSocket.close()
    }, 5000)
  }, [])

  useEffect(() => {
    if (!sessionId) return
    setConnection('connecting')
    const url = new URL('/ws/sessions/' + sessionId, window.location.href)
    url.protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const connectionSocket = new WebSocket(url)
    socket.current = connectionSocket
    const handshakeTimeout = window.setTimeout(() => {
      setError('The live connection timed out. Check FastAPI and reconnect.')
      connectionSocket.close()
    }, 5000)

    connectionSocket.onopen = () => {
      clearTimeout(handshakeTimeout)
      setConnection('connected')
      setError('')
      if (pending.current) send(connectionSocket, pending.current)
    }
    connectionSocket.onmessage = (message: MessageEvent<string>) => {
      const reply: Reply = JSON.parse(message.data)
      const event = pending.current
      if (reply.type === 'error') {
        if (event && reply.event_id === event.event_id) {
          clearTimeout(timeout.current)
          pending.current = null
          setWaiting(false)
        }
        setError(reply.message)
        return
      }
      if (event && reply.event_id === event.event_id && reply.session_id === event.session_id) {
        clearTimeout(timeout.current)
        pending.current = null
        setWaiting(false)
        setError('')
        setReps((previous) => [...previous, { event, feedback: reply }])
      }
    }
    connectionSocket.onclose = () => {
      clearTimeout(handshakeTimeout)
      clearTimeout(timeout.current)
      setConnection('disconnected')
    }

    return () => {
      clearTimeout(handshakeTimeout)
      clearTimeout(timeout.current)
      connectionSocket.onopen = null
      connectionSocket.onmessage = null
      connectionSocket.onclose = null
      connectionSocket.close()
      socket.current = null
    }
  }, [sessionId, attempt, send])

  const submit = useCallback((event: RepEvent) => {
    const current = socket.current
    if (pending.current || current?.readyState !== WebSocket.OPEN) return false
    pending.current = event
    setError('')
    send(current, event)
    return true
  }, [send])

  function reset() {
    pending.current = null
    setReps([])
    setWaiting(false)
    setConnection('disconnected')
    setError('')
  }

  return { reps, connection, waiting, error, submit, reset, reconnect: () => reconnect((value) => value + 1) }
}
