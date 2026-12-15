import assert from 'node:assert/strict'
import { readFile } from 'node:fs/promises'
import test from 'node:test'
import ts from 'typescript'

const source = await readFile(new URL('../src/squatCounter.ts', import.meta.url), 'utf8')
const { outputText } = ts.transpileModule(source, {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022 },
})
const { createSquatCounter, measureSquat } = await import(
  'data:text/javascript;base64,' + Buffer.from(outputText).toString('base64')
)

const standing = { hipHeight: 0.48, ankleY: 0.88, kneeAngle: 171, confidence: 0.94 }
const lowered = { ...standing, hipHeight: 0.413, kneeAngle: 149 }

function record(counter = createSquatCounter()) {
  let timestamp = 0
  const counts = []
  return {
    counts,
    frames(poses, interval = 67) {
      for (const pose of poses) {
        timestamp += interval
        const rep = counter.update(pose, timestamp)
        if (rep !== undefined) counts.push(rep)
      }
    },
  }
}

test('counts quick reps without requiring a pause at squat depth', () => {
  const run = record()
  const descent = { ...standing, hipHeight: 0.44, kneeAngle: 157 }
  const bottom = { ...standing, hipHeight: 0.36, kneeAngle: 118 }
  run.frames(Array(4).fill(standing))
  for (let rep = 0; rep < 2; rep++) {
    run.frames([descent, lowered, bottom, lowered, descent, standing, standing, standing])
  }
  run.frames(Array(8).fill(standing))
  assert.equal(run.counts.length, 2)
})

test('accepts a modest squat and tolerates brief landmark loss after descent', () => {
  const run = record()
  run.frames(Array(4).fill(standing))
  run.frames(Array(4).fill(lowered))
  run.frames([undefined, undefined, standing, standing, standing])
  assert.deepEqual(run.counts, [standing.confidence])
})

test('accepts strong hip motion when the front-view knee estimate is muted', () => {
  const run = record()
  const bottom = { ...standing, hipHeight: 0.37, kneeAngle: 158 }
  run.frames(Array(4).fill(standing))
  run.frames(Array(4).fill(bottom))
  run.frames(Array(4).fill(standing))
  assert.equal(run.counts.length, 1)
})

test('rejects small bends, a lifted foot, and a return after prolonged tracking loss', () => {
  const run = record()
  const smallBend = { ...standing, kneeAngle: 157, hipHeight: 0.45 }
  const liftedFoot = { ...standing, kneeAngle: 127, ankleY: 0.77, hipHeight: 0.35 }
  run.frames(Array(4).fill(standing))
  run.frames(Array(4).fill(smallBend))
  run.frames(Array(4).fill(standing))
  run.frames(Array(4).fill(liftedFoot))
  run.frames(Array(4).fill(standing))
  run.frames(Array(4).fill(lowered))
  run.frames(Array(7).fill(undefined))
  run.frames(Array(4).fill(standing))
  assert.deepEqual(run.counts, [])
})

test('measures from a visible leg and rejects a frame with no reliable leg', () => {
  const image = []
  const world = []
  for (const [i, y] of [[23, 0.4], [25, 0.64], [27, 0.88]]) {
    image[i] = { x: 0.4, y, z: 0, visibility: 0.9 }
    world[i] = { x: 0, y, z: 0, visibility: 0.9 }
  }
  assert.equal(measureSquat(image, world)?.kneeAngle, 180)
  image[25].visibility = 0.2
  assert.equal(measureSquat(image, world), undefined)
})
