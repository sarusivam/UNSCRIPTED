import { useCallback, useEffect, useRef, useState } from 'react'
import { usePoseOverlay } from './usePoseOverlay'

export function useCamera() {
  const stream = useRef<MediaStream | null>(null)
  const generation = useRef(0)
  const [preview, setPreview] = useState<MediaStream | null>(null)
  const [cameraError, setCameraError] = useState('')
  const [cameraBusy, setCameraBusy] = useState(false)

  const stopCamera = useCallback(() => {
    generation.current++
    stream.current?.getTracks().forEach((track) => track.stop())
    stream.current = null
    setPreview(null)
    setCameraBusy(false)
  }, [])

  useEffect(() => () => {
    generation.current++
    stream.current?.getTracks().forEach((track) => track.stop())
  }, [])

  async function enableCamera() {
    stopCamera()
    const attempt = generation.current
    setCameraBusy(true)
    setCameraError('')
    try {
      const media = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: 'user', width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      })
      if (generation.current !== attempt) {
        media.getTracks().forEach((track) => track.stop())
        return false
      }
      stream.current = media
      setPreview(media)
      return true
    } catch (error) {
      if (generation.current === attempt) {
        setCameraError(error instanceof DOMException && error.name === 'NotAllowedError'
          ? 'Camera permission was denied. You can continue in fixture mode.'
          : 'Camera preview is unavailable. You can continue in fixture mode.')
      }
      return false
    } finally {
      if (generation.current === attempt) setCameraBusy(false)
    }
  }

  return { preview, cameraError, cameraBusy, enableCamera, stopCamera }
}

export function Camera({ stream, fixture, onSquat }: {
  stream: MediaStream | null
  fixture: boolean
  onSquat?: (confidence: number) => void
}) {
  const video = useRef<HTMLVideoElement>(null)
  const canvas = useRef<HTMLCanvasElement>(null)
  const overlay = useRef<HTMLCanvasElement>(null)
  const pose = usePoseOverlay(stream, video, overlay, onSquat)

  useEffect(() => {
    if (video.current) video.current.srcObject = stream
  }, [stream])

  useEffect(() => {
    const element = canvas.current
    const context = element?.getContext('2d')
    if (!element || !context) return
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry.contentRect
      const ratio = window.devicePixelRatio
      element.width = Math.round(width * ratio)
      element.height = Math.round(height * ratio)
      context.scale(ratio, ratio)
      const left = width * 0.24
      const right = width * 0.76
      const top = height * 0.16
      const bottom = height * 0.83
      const length = 20

      context.strokeStyle = '#b8f577'
      context.lineWidth = 2
      context.beginPath()
      for (const [x, y, dx, dy] of [[left, top, 1, 1], [right, top, -1, 1],
        [left, bottom, 1, -1], [right, bottom, -1, -1]]) {
        context.moveTo(x, y + length * dy)
        context.lineTo(x, y)
        context.lineTo(x + length * dx, y)
      }
      context.stroke()
      context.strokeStyle = stream ? '#b8f57755' : '#b8f57734'
      context.lineWidth = 1
      context.setLineDash([4, 7])
      context.beginPath()
      context.moveTo(left, bottom)
      context.lineTo(right, bottom)
      context.moveTo(width / 2, top)
      context.lineTo(width / 2, bottom)
      context.stroke()
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [stream])

  return (
    <section className="panel overflow-hidden" aria-label="Camera and framing guide">
      <div className="panel-bar">
        <span className="font-semibold">Front view</span>
        <span className="tag"><span className={stream ? 'dot live' : 'dot'} />{stream ? 'Camera on' : 'Camera off'}</span>
      </div>
      <div className="camera-frame">
        <video ref={video} autoPlay playsInline muted hidden={!stream} aria-label="Local webcam preview" />
        <canvas ref={canvas} aria-hidden="true" />
        {stream && <canvas ref={overlay} aria-hidden="true" />}
        {!stream && <div className="camera-message">
          <div className="viewfinder" aria-hidden="true"><span /></div>
          <p>{fixture ? 'Fixture preview' : 'Framing guide'}</p>
          <span>{fixture ? 'No camera needed' : 'Enable your camera to check your position'}</span>
        </div>}
      </div>
      <div className="camera-note">
        {stream ? <>
          <span role="status">{{ loading: 'Loading pose overlay…', searching: 'Looking for a person…',
            detected: 'Pose detected', unavailable: 'Pose overlay unavailable' }[pose]}</span>
        </> : 'Face forward and keep your head and feet inside the guide.'}
      </div>
    </section>
  )
}
