import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from 'react'
import type { PoseLandmarker } from '@mediapipe/tasks-vision'
import { createSquatCounter, measureSquat } from './squatCounter'

type PoseStatus = 'loading' | 'searching' | 'detected' | 'unavailable'
const frameInterval = 1000 / 15

export function usePoseOverlay(
  stream: MediaStream | null,
  video: RefObject<HTMLVideoElement | null>,
  overlay: RefObject<HTMLCanvasElement | null>,
  onSquat?: (confidence: number) => void,
) {
  const [status, setStatus] = useState<PoseStatus>('loading')
  const reportSquat = useRef(onSquat)
  useLayoutEffect(() => { reportSquat.current = onSquat }, [onSquat])

  useEffect(() => {
    const input = video.current
    const canvas = overlay.current
    if (!stream || !input || !canvas) return

    const squatCounter = createSquatCounter()
    let cancelled = false
    let detector: PoseLandmarker | undefined
    let frame = 0
    let lastFrameTime = -Infinity
    let lastVideoTime = -1
    let lastStatus: PoseStatus = 'loading'
    setStatus(lastStatus)

    function showStatus(next: PoseStatus) {
      if (next !== lastStatus) {
        lastStatus = next
        setStatus(next)
      }
    }

    function stopDetection() {
      cancelAnimationFrame(frame)
      detector?.close()
      detector = undefined
      if (canvas) {
        canvas.width = 0
        canvas.height = 0
      }
    }

    async function startDetection() {
      if (!input || !canvas) return
      try {
        const { createPoseLandmarker, drawPose } = await import('./poseOverlay')
        if (cancelled) return
        const instance = await createPoseLandmarker()
        if (cancelled) {
          instance.close()
          return
        }
        detector = instance
        showStatus('searching')

        function detect(timestamp: number) {
          if (!input || !canvas || !detector) return
          try {
            if (input.readyState >= HTMLMediaElement.HAVE_CURRENT_DATA &&
              input.currentTime !== lastVideoTime && timestamp - lastFrameTime >= frameInterval) {
              lastVideoTime = input.currentTime
              lastFrameTime = timestamp
              const { landmarks, worldLandmarks } = detector.detectForVideo(input, timestamp)
              const image = landmarks[0] ?? []
              if (reportSquat.current) {
                const confidence = squatCounter.update(measureSquat(image, worldLandmarks[0] ?? []), timestamp)
                if (confidence !== undefined) reportSquat.current(confidence)
              } else {
                squatCounter.reset()
              }
              showStatus(drawPose(canvas, input, image) ? 'detected' : 'searching')
            }
            frame = requestAnimationFrame(detect)
          } catch {
            stopDetection()
            showStatus('unavailable')
          }
        }

        frame = requestAnimationFrame(detect)
      } catch {
        if (!cancelled) showStatus('unavailable')
      }
    }

    void startDetection()
    return () => {
      cancelled = true
      stopDetection()
    }
  }, [stream, video, overlay])

  return status
}
