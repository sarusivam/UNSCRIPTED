import { FilesetResolver, PoseLandmarker, type NormalizedLandmark } from '@mediapipe/tasks-vision'
import simdLoader from '../node_modules/@mediapipe/tasks-vision/wasm/vision_wasm_internal.js?url'
import simdWasm from '../node_modules/@mediapipe/tasks-vision/wasm/vision_wasm_internal.wasm?url'
import basicLoader from '../node_modules/@mediapipe/tasks-vision/wasm/vision_wasm_nosimd_internal.js?url'
import basicWasm from '../node_modules/@mediapipe/tasks-vision/wasm/vision_wasm_nosimd_internal.wasm?url'

const joints = [0, 11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32]
const bones = PoseLandmarker.POSE_CONNECTIONS.filter(({ start, end }) => joints.includes(start) && joints.includes(end))
const minimumVisibility = 0.55

export async function createPoseLandmarker() {
  const simd = await FilesetResolver.isSimdSupported()
  return PoseLandmarker.createFromOptions({
    wasmLoaderPath: simd ? simdLoader : basicLoader,
    wasmBinaryPath: simd ? simdWasm : basicWasm,
  }, {
    baseOptions: { modelAssetPath: import.meta.env.BASE_URL + 'models/pose_landmarker_lite.task' },
    runningMode: 'VIDEO',
    numPoses: 1,
  })
}

export function drawPose(canvas: HTMLCanvasElement, video: HTMLVideoElement, landmarks: NormalizedLandmark[]) {
  const { clientWidth: width, clientHeight: height } = canvas
  if (!width || !height) return false

  const ratio = window.devicePixelRatio
  const pixelWidth = Math.round(width * ratio)
  const pixelHeight = Math.round(height * ratio)
  if (canvas.width !== pixelWidth || canvas.height !== pixelHeight) {
    canvas.width = pixelWidth
    canvas.height = pixelHeight
  }
  const context = canvas.getContext('2d')
  if (!context) return false
  context.setTransform(ratio, 0, 0, ratio, 0, 0)
  context.clearRect(0, 0, width, height)

  // Match the mirrored preview and its object-fit: contain letterboxing.
  const scale = Math.min(width / video.videoWidth, height / video.videoHeight)
  const videoWidth = video.videoWidth * scale
  const videoHeight = video.videoHeight * scale
  const offsetX = (width - videoWidth) / 2
  const offsetY = (height - videoHeight) / 2
  const points = new Map<number, { x: number; y: number }>()
  for (const index of joints) {
    const point = landmarks[index]
    if (point && point.visibility >= minimumVisibility &&
      point.x >= 0 && point.x <= 1 && point.y >= 0 && point.y <= 1) {
      points.set(index, { x: offsetX + (1 - point.x) * videoWidth, y: offsetY + point.y * videoHeight })
    }
  }

  context.strokeStyle = 'rgba(184, 245, 119, 0.48)'
  context.lineWidth = 2
  context.lineCap = 'round'
  context.beginPath()
  for (const { start, end } of bones) {
    const a = points.get(start)
    const b = points.get(end)
    if (a && b) {
      context.moveTo(a.x, a.y)
      context.lineTo(b.x, b.y)
    }
  }
  context.stroke()

  context.fillStyle = 'rgba(255, 82, 82, 0.88)'
  context.beginPath()
  for (const { x, y } of points.values()) {
    context.moveTo(x + 2.1, y)
    context.arc(x, y, 2.1, 0, 2 * Math.PI)
  }
  context.fill()
  return points.size > 0
}
