import test from 'node:test';
import assert from 'node:assert/strict';

const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, { id, value: '', textContent: '', hidden: false,
    open: false, pause() {}, showModal() { this.open = true; }, close() { this.open = false; } });
  return elements.get(id);
}
globalThis.document = { getElementById: element };
globalThis.File = class File {};
globalThis.alert = () => {};
let requests = [], fail = false;
globalThis.fetch = async (route, options) => {
  if (route === 'sync') {
    const data = JSON.parse(options.body);
    requests.push(data.script);
    if (fail) return { ok: false, json: async () => ({ error: 'Alignment failed' }) };
    return { ok: true, json: async () => [{ words: data.script.split(' '), start: 0, end: 1, focus: 0 }] };
  }
  return { ok: true, json: async () => ({ status: 'Ready' }) };
};
const { bindProject } = await import('../app/web/project.mjs');

test('re-align sends the edited script and replaces the previous captions', async () => {
  const state = { live: true, rows: [], dirty: false, settings: {} };
  element('limit').value = '4';
  const applied = [];
  bindProject(state, () => ({ duration: 2, width: 720, height: 1280, demo: false }), rows => {
    applied.push(rows); state.rows = rows; state.dirty = false;
  });
  element('script').value = 'one two three';
  element('script').oninput();
  await element('sync').onclick();
  assert.deepEqual(state.rows[0].words, ['one', 'two', 'three']);
  element('script').value = 'one three';
  element('script').oninput();
  await element('sync').onclick();
  assert.deepEqual(requests, ['one two three', 'one three']);
  assert.deepEqual(state.rows[0].words, ['one', 'three']);
  assert.equal(state.dirty, false);
  assert.equal(applied.length, 2);
});

test('failed re-alignment retains prior rows but marks them outdated', async () => {
  const state = { live: true, rows: [{ words: ['old'] }], dirty: false, settings: {} };
  bindProject(state, () => ({ duration: 2, width: 720, height: 1280, demo: false }), () => {
    throw Error('A failed alignment must not replace rows');
  });
  element('script').value = 'new'; element('script').oninput();
  fail = true;
  await element('sync').onclick();
  fail = false;
  assert.equal(state.dirty, true);
  assert.deepEqual(state.rows[0].words, ['old']);
});
