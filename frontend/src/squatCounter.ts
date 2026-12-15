type Point = { x: number; y: number; z: number; visibility: number }

type Pose = { hipHeight: number; ankleY: number; kneeAngle: number; confidence: number }

const legs = [[23, 25, 27], [24, 26, 28]] as const
const minVisibility = 0.55
const maxFrameGapMs = 350
const evidenceMs = 55
const standingEvidenceMs = 120
const smoothingMs = 60

function kneeAngle(hip: Point, knee: Point, ankle: Point) {
  const thigh = [hip.x - knee.x, hip.y - knee.y, hip.z - knee.z]
  const shin = [ankle.x - knee.x, ankle.y - knee.y, ankle.z - knee.z]
  const lengthProduct = Math.hypot(...thigh) * Math.hypot(...shin)
  if (lengthProduct < 1e-6) return NaN
  const dot = thigh.reduce((sum, component, index) => sum + component * shin[index], 0)
  return Math.acos(Math.max(-1, Math.min(1, dot / lengthProduct))) * 180 / Math.PI
}

export function measureSquat(image: Point[], world: Point[]): Pose | undefined {
  let totalWeight = 0
  let hipHeight = 0
  let ankleY = 0
  let angle = 0
  let confidence = 0

  for (const leg of legs) {
    const imageJoints = leg.map((joint) => image[joint])
    const worldJoints = leg.map((joint) => world[joint])
    if (imageJoints.some((point) => !point || !(point.x > 0 && point.x < 1)
      || !(point.y > 0 && point.y < 1) || !Number.isFinite(point.visibility))
      || worldJoints.some((point) => !point)) continue

    const visibility = Math.min(...imageJoints.map((point) => point.visibility))
    if (visibility < minVisibility) continue
    const height = imageJoints[2].y - imageJoints[0].y
    const flex = kneeAngle(worldJoints[0], worldJoints[1], worldJoints[2])
    if (height <= 0 || !Number.isFinite(flex)) continue

    // A briefly obscured leg should not drown out a well-tracked leg.
    const weight = visibility ** 2
    hipHeight += height * weight
    ankleY += imageJoints[2].y * weight
    angle += flex * weight
    totalWeight += weight
    confidence = Math.max(confidence, visibility)
  }

  if (totalWeight) {
    return {
      hipHeight: hipHeight / totalWeight,
      ankleY: ankleY / totalWeight,
      kneeAngle: angle / totalWeight,
      confidence,
    }
  }
}

export function createSquatCounter() {
  let previous: Pose | undefined
  let standing: Pose | undefined
  let lowered = false
  let heldSince: number | undefined
  let lastValidFrame: number | undefined
  let repConfidence = 1

  function reset() {
    previous = undefined
    standing = undefined
    lowered = false
    heldSince = undefined
    lastValidFrame = undefined
    repConfidence = 1
  }

  function update(pose: Pose | undefined, now: number): number | undefined {
    if (lastValidFrame !== undefined && now - lastValidFrame > maxFrameGapMs) reset()
    if (!pose) {
      previous = undefined
      heldSince = undefined
      return
    }

    const elapsed = now - (lastValidFrame ?? now)
    const alpha = 1 - Math.exp(-elapsed / smoothingMs)
    const smooth: Pose = previous ? {
      hipHeight: previous.hipHeight + (pose.hipHeight - previous.hipHeight) * alpha,
      ankleY: previous.ankleY + (pose.ankleY - previous.ankleY) * alpha,
      kneeAngle: previous.kneeAngle + (pose.kneeAngle - previous.kneeAngle) * alpha,
      confidence: pose.confidence,
    } : pose
    previous = smooth
    lastValidFrame = now

    let thresholdReached: boolean
    if (!standing) {
      thresholdReached = smooth.kneeAngle >= 150
    } else {
      const drop = 1 - smooth.hipHeight / standing.hipHeight
      const flexion = standing.kneeAngle - smooth.kneeAngle
      const footShift = Math.abs(smooth.ankleY - standing.ankleY) / standing.hipHeight

      // Both signals must support the descent. Let either one compensate for a noisier estimate.
      thresholdReached = lowered
        ? drop <= 0.065 && flexion <= 13 && footShift <= 0.10
        : footShift <= 0.10 && ((drop >= 0.10 && flexion >= 17) || (drop >= 0.16 && flexion >= 9))
    }

    if (lowered) repConfidence = Math.min(repConfidence, pose.confidence)
    if (!thresholdReached) {
      heldSince = undefined
      return
    }
    heldSince ??= now
    if (now - heldSince < (standing ? evidenceMs : standingEvidenceMs)) return
    heldSince = undefined

    if (!standing) {
      standing = smooth
    } else if (!lowered) {
      lowered = true
      repConfidence = pose.confidence
    } else {
      lowered = false
      return repConfidence
    }
  }

  return { update, reset }
}
