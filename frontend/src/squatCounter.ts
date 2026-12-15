type Point = { x: number; y: number; z: number; visibility: number }

type Pose = { hipHeight: number; kneeAngle: number; confidence: number }

const legs = [[23, 25, 27], [24, 26, 28]] as const
const holdMs = 140
const maxFrameGapMs = 350

function kneeAngle(hip: Point, knee: Point, ankle: Point) {
  const thigh = [hip.x - knee.x, hip.y - knee.y, hip.z - knee.z]
  const shin = [ankle.x - knee.x, ankle.y - knee.y, ankle.z - knee.z]
  const lengthProduct = Math.hypot(...thigh) * Math.hypot(...shin)
  if (lengthProduct < 1e-6) return NaN
  const dot = thigh.reduce((sum, component, index) => sum + component * shin[index], 0)
  return Math.acos(Math.max(-1, Math.min(1, dot / lengthProduct))) * 180 / Math.PI
}

export function measureSquat(image: Point[], world: Point[]): Pose | undefined {
  const imageJoints = legs.flatMap((leg) => leg.map((joint) => image[joint]))
  const worldJoints = legs.flatMap((leg) => leg.map((joint) => world[joint]))
  if (imageJoints.some((point) => !point || !Number.isFinite(point.x) || !Number.isFinite(point.y)
    || point.x <= 0 || point.x >= 1 || point.y <= 0 || point.y >= 1)
    || worldJoints.some((point) => !point)) return
  const confidence = Math.min(...imageJoints.map((point) => point.visibility))
  if (!Number.isFinite(confidence) || confidence < 0.65) return
  const hipHeight = legs.reduce((sum, [hip, , ankle]) => sum + image[ankle].y - image[hip].y, 0) / 2
  const angle = legs.reduce((sum, [hip, knee, ankle]) => sum + kneeAngle(world[hip], world[knee], world[ankle]), 0) / 2
  if (hipHeight <= 0 || !Number.isFinite(angle)) return
  return { hipHeight, kneeAngle: angle, confidence }
}

export function createSquatCounter() {
  let phase: 'calibrate' | 'standing' | 'lowered' = 'calibrate'
  let previous: Pose | undefined
  let standing: Pose | undefined
  let heldSince: number | undefined
  let lastFrame: number | undefined
  let repConfidence = 1

  function reset() {
    phase = 'calibrate'
    previous = undefined
    standing = undefined
    heldSince = undefined
    lastFrame = undefined
    repConfidence = 1
  }

  function update(pose: Pose | undefined, now: number): number | undefined {
    if (!pose || (lastFrame !== undefined && now - lastFrame > maxFrameGapMs)) reset()
    if (!pose) return
    lastFrame = now
    const smooth = {
      hipHeight: previous ? previous.hipHeight * 0.6 + pose.hipHeight * 0.4 : pose.hipHeight,
      kneeAngle: previous ? previous.kneeAngle * 0.6 + pose.kneeAngle * 0.4 : pose.kneeAngle,
      confidence: pose.confidence,
    }
    previous = smooth

    let thresholdReached: boolean
    if (!standing) {
      thresholdReached = smooth.kneeAngle >= 155
    } else {
      const drop = 1 - smooth.hipHeight / standing.hipHeight
      const flexion = standing.kneeAngle - smooth.kneeAngle
      thresholdReached = phase === 'standing'
        ? drop >= 0.14 && flexion >= 25
        : drop <= 0.08 && flexion <= 13
    }
    if (phase === 'lowered') repConfidence = Math.min(repConfidence, pose.confidence)
    if (!thresholdReached) {
      heldSince = undefined
      return
    }
    heldSince ??= now
    if (now - heldSince < holdMs) return
    heldSince = undefined

    if (!standing) {
      standing = smooth
      phase = 'standing'
    } else if (phase === 'standing') {
      phase = 'lowered'
      repConfidence = pose.confidence
    } else {
      phase = 'standing'
      return repConfidence
    }
  }

  return { update, reset }
}
