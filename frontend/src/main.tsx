import { useCallback, useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { Camera, useCamera } from './Camera'
import { cameraRep, fixtureRep, request, TARGET_REPS, type Mode, type SavedRep, type Session, type SessionSummary, type Severity } from './session'
import { useRepSocket } from './useRepSocket'
import './styles.css'

type Stage = 'Setup' | 'Ready' | 'Record' | 'Review' | 'History'
const stages: Stage[] = ['Setup', 'Ready', 'Record', 'Review', 'History']
const stageTitles: Record<Stage, string> = {
  Setup: 'Set up your squat',
  Ready: 'Ready for five squats?',
  Record: 'Record your set',
  Review: 'Set review',
  History: 'Session history',
}
const stageDescriptions: Record<Stage, string> = {
  Setup: 'Face the camera and leave room for your whole body in the frame.',
  Ready: 'Start the set when you’re ready.',
  Record: 'Each rep is counted when FastAPI confirms it was saved.',
  Review: 'See how the measurements and cue changed across your set.',
  History: 'Reopen a saved set to see its measurements and coaching cues.',
}

function App() {
  const [stage, setStage] = useState<Stage>('Setup')
  const [mode, setMode] = useState<Mode>('fixture')
  const [session, setSession] = useState<Session | null>(null)
  const [history, setHistory] = useState<SessionSummary[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [failedReview, setFailedReview] = useState<string | null>(null)
  const [fromHistory, setFromHistory] = useState(false)
  const [cameraReps, setCameraReps] = useState<number[]>([])
  const camera = useCamera()
  const { stopCamera } = camera
  const live = useRepSocket(stage === 'Record' ? session?.id ?? null : null)
  const activeId = stage === 'Record' ? session?.id : undefined
  const latest = live.reps.at(-1)
  const canRecordRep = activeId && !busy && !live.waiting
    && live.connection === 'connected' && live.reps.length < TARGET_REPS
  const onSquat = mode === 'camera' && activeId && !busy && live.reps.length < TARGET_REPS
    ? (confidence: number) => setCameraReps((queued) => queued.length >= TARGET_REPS
      ? queued
      : [...queued, confidence])
    : undefined
  const stageIndex = stages.indexOf(stage)

  useEffect(() => {
    const confidence = cameraReps[0]
    if (canRecordRep && activeId && confidence !== undefined
      && live.submit(cameraRep(activeId, live.reps.length + 1, confidence))) {
      setCameraReps((queued) => queued.slice(1))
    }
  }, [activeId, cameraReps, canRecordRep, live.reps.length, live.submit])

  async function perform<T>(operation: () => Promise<T>, done: (value: T) => void) {
    setError('')
    setBusy(true)
    try {
      done(await operation())
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Something went wrong. Try again.')
    } finally {
      setBusy(false)
    }
  }

  function startSet() {
    void perform(() => request<Session>('/sessions', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode }),
    }), (started) => {
      live.reset()
      setCameraReps([])
      setSession(started)
      setFromHistory(false)
      setStage('Record')
    })
  }

  const finishSet = useCallback(async (id: string) => {
    setError('')
    setBusy(true)
    try {
      const finished = await request<Session>('/sessions/' + id + '/finish', { method: 'POST' })
      stopCamera()
      setSession(finished)
      setStage('Review')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Could not finish the set. Try again.')
    } finally {
      setBusy(false)
    }
  }, [stopCamera])

  useEffect(() => {
    if (activeId && live.reps.length === TARGET_REPS) void finishSet(activeId)
  }, [activeId, live.reps.length, finishSet])

  function showHistory() {
    stopCamera()
    setFailedReview(null)
    setStage('History')
    void perform(() => request<SessionSummary[]>('/sessions'), setHistory)
  }

  function openReview(id: string) {
    setFailedReview(id)
    void perform(() => request<Session>('/sessions/' + id), (saved) => {
      setFailedReview(null)
      setSession(saved)
      setFromHistory(true)
      setStage('Review')
    })
  }

  function showSetup() {
    stopCamera()
    setError('')
    setSession(null)
    setStage('Setup')
  }

  return (
    <>
      <header className="topbar">
        <div className="shell flex min-h-17 items-center justify-between gap-3">
          <button className="brand" onClick={showSetup} disabled={stage === 'Record' || busy} aria-label="KineticGuard setup">
            <span className="brand-mark" aria-hidden="true"><i /><i /><i /></span>
            <span>Kinetic<span className="text-accent">Guard</span></span>
          </button>
          <button className="button secondary compact" disabled={stage === 'Record' || busy || stage === 'History'} onClick={showHistory}>
            <span aria-hidden="true">◷</span> History
          </button>
        </div>
      </header>

      <main className="shell pb-12">
        <nav className="steps" aria-label="Session progress">
          {stages.map((step, index) => (
            <span className={index < stageIndex ? 'step past' : 'step'} key={step} aria-current={stage === step ? 'step' : undefined}>
              <span className="step-index">{index + 1}</span>{step}
            </span>
          ))}
        </nav>

        <div className="page-heading">
          <div className="eyebrow"><span className="dot live" /> Front-view squat</div>
          <h1>{stageTitles[stage]}</h1>
          <p>{stageDescriptions[stage]}</p>
        </div>

        {stage === 'Setup' || stage === 'Ready' || stage === 'Record' ? (
          <div className="workspace">
            <Camera stream={camera.preview} fixture={stage !== 'Setup' && mode === 'fixture'} onSquat={onSquat} />

            {stage === 'Setup' && <section className="panel controls">
              <h2>Choose how to record</h2>
              <div className="mode-description">
                <strong>Live camera counting</strong>
                <span>Count squats from your webcam. Video stays in this browser.</span>
              </div>
              <button className="button primary w-full" disabled={camera.cameraBusy} onClick={async () => {
                if (await camera.enableCamera()) {
                  setMode('camera')
                  setStage('Ready')
                }
              }}>{camera.cameraBusy ? 'Waiting for camera…' : 'Enable camera'}</button>
              {camera.cameraError && <p className="notice error" role="alert">{camera.cameraError}</p>}
              <div className="mode-description fixture-description">
                <strong>Fixture mode</strong><span>Try sample reps and coaching cues with the camera off.</span>
              </div>
              <button className="button secondary w-full" onClick={() => {
                stopCamera()
                setMode('fixture')
                setStage('Ready')
              }}>Use fixture mode</button>
            </section>}

            {stage === 'Ready' && <section className="panel controls">
              <div className="stack-labels"><span className="tag">{mode === 'camera' ? 'Live counting' : 'Fixture mode'}</span>{mode === 'fixture' && <Simulated />}</div>
              <h2>Start a set</h2>
              <p className="muted">{mode === 'camera'
                ? 'Stand upright with your hips, knees, and ankles visible before the first squat.'
                : 'Advance each simulated rep at your own pace.'}</p>
              <div className="rep-count"><strong>0</strong><span>/ {TARGET_REPS} reps</span></div>
              {error && <p className="notice error" role="alert">{error}</p>}
              <button className="button primary w-full" disabled={busy} onClick={startSet}>
                {busy ? 'Starting…' : error ? 'Retry start' : 'Start set'} <span aria-hidden="true">→</span>
              </button>
              <button className="button secondary w-full" disabled={busy} onClick={showSetup}>Back to setup</button>
            </section>}

            {stage === 'Record' && <section className="panel controls">
              <div className="flex flex-wrap items-center justify-between gap-2">
                {mode === 'fixture' ? <Simulated /> : <span className="tag">Live counting</span>}
                <span className="tag" role="status"><span className={live.connection === 'connected' ? 'dot live' : 'dot'} />
                  {{ connected: 'Connected', connecting: 'Connecting…', disconnected: 'Disconnected' }[live.connection]}
                </span>
              </div>
              <h2>Set progress</h2>
              <div className="rep-count" aria-live="polite"><strong>{live.reps.length}</strong><span>/ {TARGET_REPS} reps</span></div>
              <div className="rep-progress" aria-hidden="true">
                {Array.from({ length: TARGET_REPS }, (_, index) => <span key={index} className={index < live.reps.length ? 'complete' : ''} />)}
              </div>
              {mode === 'camera'
                ? <p className="empty-cue" role="status">{live.waiting ? 'Saving rep…' : 'Stand tall, lower into a squat, then stand tall again.'}</p>
                : latest ? <RepFeedback rep={latest} /> : <p className="empty-cue">Your first cue will appear here after the server saves rep 1.</p>}
              {live.error && <p className="notice error" role="alert">{live.error}</p>}
              {error && <p className="notice error" role="alert">{error}</p>}
              {live.connection === 'disconnected' && live.reps.length < TARGET_REPS &&
                <><p className="notice">{live.waiting ? 'Reconnect to retry the pending rep safely.' : 'The live connection closed. Reconnect to continue.'}</p>
                  <button className="button secondary w-full" disabled={busy} onClick={live.reconnect}>Reconnect</button></>}
              {mode === 'fixture' && <button className="button primary w-full" disabled={!canRecordRep}
                onClick={() => activeId && live.submit(fixtureRep(activeId, live.reps.length + 1))}>
                {live.waiting ? 'Waiting for acknowledgement…' : 'Simulate next rep'} <span aria-hidden="true">→</span>
              </button>}
              <button className="button secondary w-full" disabled={busy || (live.waiting && live.connection !== 'disconnected')}
                onClick={() => activeId && void finishSet(activeId)}>
                {busy && live.reps.length === TARGET_REPS ? 'Opening review…' : busy ? 'Saving…' : error ? 'Retry finish' : 'End set'}
              </button>
            </section>}
          </div>
        ) : null}

        {stage === 'Review' && session && <Review session={session} fromHistory={fromHistory} showHistory={showHistory} showSetup={showSetup} />}

        {stage === 'History' && <section className="panel history">
          <div className="panel-bar"><h2>Saved sets</h2></div>
          {busy && <p className="history-empty" role="status">Loading…</p>}
          {error && <div className="history-empty">
            <p className="notice error" role="alert">{error}</p>
            <button className="button secondary" onClick={() => failedReview ? openReview(failedReview) : showHistory()}>Retry</button>
          </div>}
          {!busy && !error && history.length === 0 && <p className="history-empty">Finished sets will appear here.</p>}
          <ul>{history.map((saved) => <li key={saved.id} className="history-row">
            <div><strong>Squat set</strong><p className="muted">{formatDate(saved.finished_at)}</p></div>
            <span>{saved.summary.completed_reps} / {saved.summary.target_reps} reps</span>
            <button className="button secondary compact" disabled={busy} onClick={() => openReview(saved.id)}>Open review <span aria-hidden="true">→</span></button>
          </li>)}</ul>
        </section>}
      </main>
    </>
  )
}

function formatDate(date: string | null) {
  return date ? new Intl.DateTimeFormat(undefined, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(date)) : ''
}

function Simulated() {
  return <span className="tag simulated">Simulated data</span>
}

function SeverityTag({ severity }: { severity: Severity }) {
  const label = { LOW: 'Low', MODERATE: 'Moderate', HIGH: 'High' }[severity]
  return <span className={'tag severity ' + severity.toLowerCase()}>{label}</span>
}

function Measurements({ rep }: { rep: SavedRep }) {
  const { knee_valgus_deg: knee, lr_weight_split: split, unavailable_reasons: reasons } = rep.event.measurements
  return (
    <>
      <dl className="measurements">
        <div><dt>Knee valgus</dt><dd>{knee === null ? reasons.knee_valgus_deg : `${knee}°`}</dd></div>
        <div><dt>Left / right split</dt><dd>{split ? `${split.left}% / ${split.right}%` : reasons.lr_weight_split}</dd></div>
      </dl>
      <p className="metric-note">{reasons.hip_deceleration_stiffness}</p>
    </>
  )
}

function RepFeedback({ rep }: { rep: SavedRep }) {
  return (
    <div className="latest" aria-live="polite">
      <div className="flex items-center justify-between gap-2">
        <strong>Rep {rep.event.rep_index} cue</strong><SeverityTag severity={rep.feedback.severity} />
      </div>
      <p className="cue">{rep.feedback.cue}</p>
      <Measurements rep={rep} />
    </div>
  )
}

function Review({ session, fromHistory, showHistory, showSetup }: {
  session: Session; fromHistory: boolean; showHistory: () => void; showSetup: () => void
}) {
  const summary = session.summary
  // Older camera sessions used the same sample measurements as fixture mode.
  const hasFormFeedback = session.mode === 'fixture'
    || session.reps.some(({ event }) => event.measurements.knee_valgus_deg !== null)
  return (
    <>
      <section className="panel review-summary" aria-label="Session summary">
        <div><div className="stack-labels">{hasFormFeedback ? <Simulated /> : <span className="tag">Live counting</span>}<span className="tag">{summary.completed_reps === summary.target_reps ? 'Full set' : 'Ended early'}</span></div>
          <h2>{summary.completed_reps} of {summary.target_reps} reps saved</h2>
          <p className="muted">{formatDate(session.finished_at)}</p></div>
        {hasFormFeedback && summary.highest_severity && <div className="summary-levels">
          <span className="muted">Form severity</span>
          <div className="flex flex-wrap gap-2">
            {(['LOW', 'MODERATE', 'HIGH'] as const).map((severity) => (
              <div className="summary-number" key={severity}><SeverityTag severity={severity} /> <strong>{summary.severity_counts[severity]}</strong></div>
            ))}
          </div>
        </div>}
      </section>
      <section className="review-results" aria-label="Per-rep results">
        {session.reps.map((rep) => <article className="panel review-card" key={rep.event.event_id}>
          <div className="flex items-center justify-between gap-2"><h3>Rep {rep.event.rep_index}</h3>{hasFormFeedback && <SeverityTag severity={rep.feedback.severity} />}</div>
          {hasFormFeedback && <><p className="cue">{rep.feedback.cue}</p><Measurements rep={rep} /></>}
        </article>)}
      </section>
      <div className="review-actions">
        <button className="button primary" onClick={showHistory}>{fromHistory ? 'Back to history' : 'View history'}</button>
        <button className="button secondary" onClick={showSetup}>New set</button>
      </div>
    </>
  )
}

createRoot(document.getElementById('root')!).render(<App />)
