import test from 'node:test';
import assert from 'node:assert/strict';

const items = new Map();
function element(id) {
  if (!items.has(id)) {
    const el = { id, style: {}, textContent: '', value: '', open: false, disabled: false,
      videoWidth: 720, videoHeight: 1280, duration: 2, pause() {}, load() {}, removeAttribute() {},
      showModal() { this.open = true; }, close() { this.open = false; } };
    Object.defineProperty(el, 'src', { set(value) { this._src = value; queueMicrotask(() => this.onloadedmetadata?.()); }, get() { return this._src; } });
    items.set(id, el);
  }
  return items.get(id);
}
globalThis.document = { getElementById: element, createElement: () => ({
  duration: 2, videoWidth: 720, videoHeight: 1280, load() {}, removeAttribute() {},
  set src(value) { queueMicrotask(() => this.onloadedmetadata?.()); } }) };
globalThis.ResizeObserver = class { observe() {} };
globalThis.File = class File {};
const calls = [];
globalThis.fetch = async (route, options) => {
  calls.push({ route, busy: element('busy').open });
  return { ok: true, json: async () => route === 'select-video' ? { path: 'C:/clip.mp4' }
    : route === 'locate-video' ? { name: 'clip.mp4', size: 100, path: 'C:/clip.mp4' } : {} };
};
const { bindVideo } = await import('../app/web/video.mjs');

test('the picker opens before the busy dialog and the chosen video then loads', async () => {
  const state = { demo: true, live: true };
  const video = bindVideo(state, () => {}, async () => true, () => {});
  await element('pick').onclick();
  assert.equal(calls.find(c => c.route === 'select-video').busy, false);
  assert.equal(calls.find(c => c.route === 'locate-video').busy, true);
  assert.equal(calls.find(c => c.route === 'commit-video').busy, true);
  assert.equal(video.currentFile().path, 'C:/clip.mp4');
  assert.equal(element('busy').open, false);
  assert.equal(element('pick').disabled, false);
});
