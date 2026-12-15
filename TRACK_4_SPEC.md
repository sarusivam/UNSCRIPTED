# Track 4 implementation plan — KineticGuard

**Challenge** · Track 04, Catching Injuries Before They Happen

**Source** · KineticGuard Round 1 idea submission, slides 1 and 3–9

Build a browser-based movement screening prototype that turns webcam pose estimates into live form feedback and shows how those measurements change across sessions. The submission proposes squat, drop-jump, and single-leg landing support. Implement the squat flow first and use it to validate the pipeline before adding the two landing variants.

The model's `LOW`, `MODERATE`, and `HIGH` levels describe observed form faults. Camera-derived measurements are proxies for movement and balance. The prototype is for form feedback.

## Phase 1 — Set up the app and session flow

1. Scaffold a React and Tailwind frontend with Canvas for the overlay, plus a Python FastAPI backend with a health endpoint. Use SQLite for the first build. Set up environment variable names for providers and keep their credentials on the backend.
2. Build the flow `setup → ready → record → review → history`. Start with a front-view squat set of five reps. Show framing guidance, camera permission status, and a clear way to end a set early.
3. Define versioned payloads for per-rep telemetry, risk responses, and post-set reviews. Include session and rep IDs, movement type, timestamps, confidence, measurement units, and schema version. Allow an unavailable metric to be null with a reason.
4. Create a WebSocket route for live risk events and a separate endpoint for optional post-set frame uploads. Keep the camera and preview independent of both connections.

**Exit check** · Complete a five-rep session using fixture events. Results are associated with the correct session, and camera denial or a lost connection leaves the interface usable.

## Phase 2 — Track pose and measure movement

1. Run MediaPipe Pose in the browser for its 33 landmarks. Smooth the coordinates with a One Euro filter using frame timestamps. Gate measurements on visibility, full-body framing, and supported view. Pause rep counting and scoring when essential landmarks are missing.
2. Implement timestamped movement states. For squats, track descent, bottom, and return to standing. For drop jumps and single-leg landings, track initial contact and stabilization. Validate both landing variants with prerecorded examples before enabling them in live sessions.
3. Define the metric conventions in the code and use them consistently in model training and the UI.

   | Metric | Proposed MVP measurement |
   | --- | --- |
   | Knee cave-in (degrees) | Front-view deviation of the hip–knee–ankle angle from straight alignment, signed toward the body midline. Keep the peak inward value and its side. |
   | Left/right weight split (%) | Estimate a side-to-side shift from pelvis position relative to the two foot anchors. Label it as an estimated balance proxy and report distance from 50/50 in percentage points. Skip this metric for single-leg landings or when either anchor is unreliable. |
   | Landing stiffness proxy | Estimate braking from the vertical hip trajectory after contact. Normalize by a body-length reference and use elapsed time, so camera scale and frame rate do not define the result. Use only for valid landing reps. |

4. Draw the live skeleton, metric values, and a green reference skeleton aligned to the user's scale and movement phase. Keep the highest-scoring valid frame according to a documented motion-specific rule. Save it in browser memory for post-set review only when frame capture is enabled.

**Exit check** · Labeled recordings exercise a clean squat, each landing variant, an inward-knee fault, an incomplete rep, and a loss of tracking. Check rep counts, metric direction and units, overlay alignment, and the selected frame. Measure actual processed pose FPS on a phone and a laptop against the 30 FPS target.

## Phase 3 — Prepare data and train the Adaption model

1. Build the proposed set of 250 structured telemetry records from consented smartphone recordings and public benchmarks licensed for the intended use. Cover squats, drop jumps, and single-leg landings across safe form, valgus collapse, stiff landing, and asymmetric load. Include varied camera angles in the source data and mark unsupported views.
2. Write a labeling guide for fault class, severity, and high-risk ground truth. Review ambiguous examples and mark missing or unreliable observations explicitly. Export instruction-tuning JSONL with `knee_valgus_deg`, `lr_weight_split`, `hip_deceleration_stiffness`, and `movement_type`. Include the target risk level and a spoken form cue under 15 words.
3. Reserve 20% for the held-out evaluation before augmentation. Group by person or source recording to prevent leakage. Use Adaption Adaptive Data on the training partition only. Select checkpoints using a development subset within the training partition.
4. Fine-tune Qwen3.5-0.8B with Adaption AutoScientist, benchmark against Llama-3.2-3B-Instruct on the same development split, and deploy the selected checkpoint on Adaption Inference Stacks. Return a structured risk level and short cue.
5. On the untouched 20% split, report F1 for `HIGH` versus the other levels, along with precision, recall, sample count, and a confusion matrix. The submission targets **F1 above 0.92** for high-risk fault detection.

**Exit check** · Save the dataset manifest, split, labeling guide, model version, and evaluation. Record any shortfall against the F1 target in the demo notes.

## Phase 4 — Integrate live risk feedback

1. Keep frame processing in the browser. Send the normalized features and required landmarks for a sufficiently confident live fault or completed rep. FastAPI calls Adaption, validates the response, and returns the result with its event ID. Discard stale responses when the set ends, a newer event supersedes them, or tracking confidence falls.
2. Apply a short debounce and cue cooldown so the same fault does not generate multiple alerts. Show the cue text immediately. On a timeout or invalid model output, show that risk feedback is unavailable and keep the live overlay running.
3. Instrument the time from the browser submitting a scorable event to the browser receiving validated triage. Record median and p95 on the deployed stack. Use **p95 below 300 ms** as the proposed acceptance check for the submission's live inference target. Track time to audible playback independently when voice is enabled.

**Exit check** · A supported fault produces a visible cue during a set. Simulated timeouts, low-confidence tracking, and out-of-order responses leave the session usable and do not produce misleading results.

## Phase 5 — Add optional voice and post-set review

1. Stream live cues using ElevenLabs Flash v2.5. Prime audio from the start-session gesture, offer mute, and cancel stale speech when leaving the set. Reuse voice for rep pacing during the corrective warm-up.
2. With explicit frame-upload consent, send the selected JPEG plus its corresponding angles and risk data to FastAPI after the set. Use Gemini 2.5 Flash to return a plain-language form explanation and three suggested drills with sets, reps, and cues. Validate the output against a reviewed drill catalog and target about three minutes total. If the frame is unavailable or the audit fails, show the telemetry summary and explain that visual review was unavailable.
3. Make frame processing transient on the server and avoid logging image content. Store session measurements and warm-up completion without requiring users to retain camera images.

**Exit check** · Demonstrate the full feedback and paced warm-up flow, then run a set with voice muted and frame upload declined. Both sessions reach a usable summary.

## Phase 6 — Measure progress, deploy, and rehearse

1. Persist per-rep metrics, session summaries, and warm-up completion. Compare the first session with sessions 3–5 for the same movement and view. Show the session peak inward angle, deviation from 50/50 where available, and completed warm-ups divided by started warm-ups. Use the submission's **under 8°** knee-angle and **under 5 percentage points from 50/50** balance-proxy goals as prototype tracking targets. The balance convention is a working interpretation of the deck's “<5% variance.”
2. Deploy React to Vercel, FastAPI to Render, and the model to Adaption Inference Stacks. Use backend storage that survives deploys, such as Supabase or SQLite on a persistent volume. Verify camera access over HTTPS, secure WebSockets, and history retention after a restart.
3. Rehearse on a phone and laptop. Start a set, complete five squats, demonstrate a landing using a recorded comparison, inspect the live overlay and feedback, finish the optional three-drill warm-up, and open session history.
4. Package the setup instructions and demo evidence with the implementation. Include the supported camera views, score and latency results, test device details, known limitations, and the status of each optional integration.

**Exit check** · A teammate can run the deployed demo from a fresh browser. The handoff includes reproducible setup steps, measured FPS and latency, the held-out F1 report, and a session history example.
