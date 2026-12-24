import test from 'node:test';
import assert from 'node:assert/strict';
import { makeProject, readProject } from '../app/web/project-format.mjs';

function sample() {
  return makeProject({ script: 'hello world', rows: [{ words: ['hello', 'world'],
    start: .1, end: 1, focus: 1, tokens: [
      { text: 'hello', start: .12, end: .4, score: -1, evidence: 1 },
      { text: 'world', start: .6, end: .9, score: -2, evidence: .8 },
    ] }], settings: { style: 'Ink', progressive: true, scale: 100, pos: 65, accent: '#ffdf8b' },
    dirty: true, limit: 4, video: { name: 'sample.mp4', size: 500, path: 'C:/Videos/sample.mp4' },
    duration: 2, width: 720, height: 1280, demo: false });
}

test('project round trip keeps word timings, manual choices, and pending script changes', () => {
  const original = sample();
  const restored = readProject(JSON.stringify(original));
  assert.deepEqual(restored, original);
  assert.equal(restored.rows[0].tokens[1].start, .6);
  assert.equal(restored.rows[0].focus, 1);
  assert.equal(restored.dirty, true);
  assert.deepEqual(restored.video, { name: 'sample.mp4', size: 500, path: 'C:/Videos/sample.mp4' });
});

test('rejects unsupported or invalid project data', () => {
  const p = sample();
  p.version = 2;
  assert.throws(() => readProject(JSON.stringify(p)));
  p.version = 1;
  p.rows[0].tokens[1].start = null;
  assert.throws(() => readProject(JSON.stringify(p)));
  p.rows[0].tokens[1].start = .6;
  p.rows[0].end = 3;
  assert.throws(() => readProject(JSON.stringify(p)));
});

test('demo projects do not require an external video', () => {
  const data = sample();
  data.demo = true;
  data.video = null;
  assert.equal(readProject(JSON.stringify(data)).video, null);
});
