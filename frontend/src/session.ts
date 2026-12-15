export const TARGET_REPS = 5
export type Mode = 'camera' | 'fixture'
export type Severity = 'LOW' | 'MODERATE' | 'HIGH'
type Metric = 'knee_valgus_deg' | 'lr_weight_split' | 'hip_deceleration_stiffness'

export interface RepEvent {
  type: 'rep'
  schema_version: 1
  event_id: string
  session_id: string
  rep_index: number
  movement_type: 'squat'
  timestamp: string
  confidence: number
  measurements: {
    knee_valgus_deg: number | null
    lr_weight_split: { left: number; right: number } | null
    hip_deceleration_stiffness: null
    unavailable_reasons: Partial<Record<Metric, string>>
  }
}

export interface Feedback {
  type: 'rep_ack'
  schema_version: 1
  event_id: string
  session_id: string
  rep_index: number
  simulated: true
  severity: Severity
  cue: string
}

export type Reply = Feedback | { type: 'error'; message: string; event_id: string | null }
export interface SavedRep { event: RepEvent; feedback: Feedback }

export interface SessionSummary {
  id: string
  mode: Mode
  started_at: string
  finished_at: string | null
  summary: {
    completed_reps: number
    target_reps: number
    highest_severity: Severity | null
    severity_counts: Record<Severity, number>
  }
}

export interface Session extends SessionSummary { reps: SavedRep[] }

const samples = [
  { angle: 4, left: 51, confidence: 0.98 },
  { angle: 6, left: 49, confidence: 0.96 },
  { angle: 19, left: 61, confidence: 0.95 },
  { angle: 9, left: 54, confidence: 0.96 },
  { angle: 5, left: 50, confidence: 0.98 },
]

export function fixtureRep(sessionId: string, index: number): RepEvent {
  const sample = samples[index - 1]
  return {
    type: 'rep',
    schema_version: 1,
    event_id: crypto.randomUUID(),
    session_id: sessionId,
    rep_index: index,
    movement_type: 'squat',
    timestamp: new Date().toISOString(),
    confidence: sample.confidence,
    measurements: {
      knee_valgus_deg: sample.angle,
      lr_weight_split: { left: sample.left, right: 100 - sample.left },
      hip_deceleration_stiffness: null,
      unavailable_reasons: { hip_deceleration_stiffness: 'Landing stiffness is unavailable for squats.' },
    },
  }
}

export function cameraRep(sessionId: string, index: number, confidence: number): RepEvent {
  return {
    type: 'rep',
    schema_version: 1,
    event_id: crypto.randomUUID(),
    session_id: sessionId,
    rep_index: index,
    movement_type: 'squat',
    timestamp: new Date().toISOString(),
    confidence,
    measurements: {
      knee_valgus_deg: null,
      lr_weight_split: null,
      hip_deceleration_stiffness: null,
      unavailable_reasons: {
        knee_valgus_deg: 'Live form scoring is pending.',
        lr_weight_split: 'Live balance scoring is pending.',
        hip_deceleration_stiffness: 'Landing stiffness is unavailable for squats.',
      },
    },
  }
}

export async function request<T>(path: string, options?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch('/api' + path, { ...options, signal: AbortSignal.timeout(6000) })
  } catch {
    throw new Error('FastAPI is unreachable. Check that the local server is running, then retry.')
  }
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string'
      ? error.detail
      : 'FastAPI could not complete the request. Check the server and retry.')
  }
  return response.json()
}
