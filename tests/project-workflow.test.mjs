import test from 'node:test';
import assert from 'node:assert/strict';

const elements = new Map();
function element(id) {
  if (!elements.has(id)) elements.set(id, { id, value: '', checked: false, textContent: '',
    hidden: false, open: false, pause() {}, showModal() { this.open = true; }, close() { this.open = false; } });
  return elements.get(id);
}
globalThis.document = { getElementById: element };
globalThis.window = { addEventListener() {} };
globalThis.File = class File {};
let alerts = [];
globalThis.alert = message => alerts.push(message);
const { bindProjectFiles } = await import('../app/web/project-files.mjs');

function environment() {
  for (const key of elements.keys()) if (key !== 'script' && key !== 'film') elements.delete(key);
  alerts = [];
  let preferences = {};
  const disk = new Map(), selections = [], calls = [];
  let version = 0;
  globalThis.fetch = async (route, options) => {
    const body = options ? JSON.parse(options.body) : null;
    calls.push({ route, body });
    let result = {};
    if (route === 'project-state') {
      if (body) preferences = structuredClone(body);
      else result = structuredClone(preferences);
    } else if (route === 'project-select') {
      const path = selections.shift();
      result = path ? { path, revision: disk.get(path)?.revision ?? null } : { cancelled: true };
    } else if (route === 'project-read') {
      const item = disk.get(body.path);
      if (!item) return { ok: false, json: async () => ({ error: 'The saved project could not be opened.' }) };
      result = { path: body.path, project: structuredClone(item.project), revision: item.revision };
    } else if (route === 'project-write') {
      const existing = disk.get(body.path);
      if ((existing?.revision ?? null) !== body.revision)
        return { ok: false, json: async () => ({ error: 'The project file changed or moved.' }) };
      const revision = 'revision-' + ++version;
      disk.set(body.path, { revision, project: structuredClone(body.project) });
      result = { path: body.path, revision };
    } else if (route === 'locate-video') {
      if (body.path === 'C:/old/clip.mp4') return { ok: false, json: async () => ({ error: 'Video missing' }) };
      result = { name: 'clip.mp4', size: 100, path: body.path };
    } else if (route === 'select-video') result = { path: 'D:/new/clip.mp4' };
    return { ok: true, json: async () => result };
  };
  function create() {
    element('script').value = 'demo'; element('limit').value = '5';
    const state = { live: true, demo: true, rows: [], settings: { style: 'Editorial',
      progressive: false, scale: 100, pos: 65, accent: '#ffdf8b' }, dirty: false };
    let current = null;
    const video = { currentFile: () => current, probe: async () => {}, openVideo: async file => {
      current = file; state.demo = !file;
    } };
    const meta = () => ({ width: 720, height: 1280, duration: 2, demo: state.demo });
    const captions = { apply: rows => { state.rows = rows; state.dirty = false; } };
    const files = bindProjectFiles(state, meta, video, captions, { setLook() {} });
    return { state, files };
  }
  return { create, disk, selections, calls, get preferences() { return preferences; },
    setPreferences(value) { preferences = structuredClone(value); } };
}
const tick = () => new Promise(resolve => setTimeout(resolve, 25));

test('save and quit prompt update the same file without another picker', async () => {
  const env = environment(), { state, files } = env.create();
  await files.start();
  env.selections.push('C:/project.typereel');
  element('script').value = 'first'; state.dirty = true;
  await element('saveProject').onclick();
  element('script').value = 'updated';
  const confirm = files.confirmReplace();
  assert.equal(element('unsavedDialog').open, true);
  await element('unsavedSave').onclick();
  assert.equal(await confirm, true);
  assert.equal(env.disk.get('C:/project.typereel').project.script, 'updated');
  assert.equal(env.calls.filter(c => c.route === 'project-select').length, 1);
  assert.equal(await files.confirmReplace(), true);
});

test('Save As chooses a new file, cancel keeps the old file, and Open restores the selected file', async () => {
  const env = environment(), { files } = env.create();
  await files.start();
  env.selections.push('C:/first.typereel');
  element('script').value = 'first'; await element('saveProject').onclick();
  await element('saveProjectAs').onclick(); // cancelled
  element('script').value = 'second'; await element('saveProject').onclick();
  assert.equal(env.disk.get('C:/first.typereel').project.script, 'second');
  env.selections.push('C:/second.typereel'); await element('saveProjectAs').onclick();
  element('script').value = 'third'; await element('saveProject').onclick();
  assert.equal(env.disk.get('C:/first.typereel').project.script, 'second');
  assert.equal(env.disk.get('C:/second.typereel').project.script, 'third');
  env.selections.push('C:/first.typereel'); await element('openProject').onclick();
  assert.equal(element('script').value, 'second');
  element('script').value = 'opened edit'; await element('saveProject').onclick();
  assert.equal(env.disk.get('C:/first.typereel').project.script, 'opened edit');
});

test('startup reloads the current file and keeps its save destination', async () => {
  const env = environment();
  let { files } = env.create(); await files.start();
  env.selections.push('C:/project.typereel');
  element('script').value = 'saved'; await element('saveProject').onclick();
  element('reopenProject').checked = true; await element('reopenProject').onchange();
  const item = env.disk.get('C:/project.typereel');
  item.project.script = 'changed outside'; item.revision = 'external';
  ({ files } = env.create()); await files.start(); await tick();
  assert.equal(element('reopenProject').checked, true);
  assert.equal(element('script').value, 'changed outside');
  element('script').value = 'after restart';
  const confirm = files.confirmReplace();
  await element('unsavedSave').onclick(); assert.equal(await confirm, true);
  assert.equal(env.disk.get('C:/project.typereel').project.script, 'after restart');
  assert.equal(env.calls.filter(c => c.route === 'project-select').length, 1);
});

test('external file changes are not overwritten, and cancelled save keeps the prompt open', async () => {
  const env = environment(), { files } = env.create(); await files.start();
  env.selections.push('C:/project.typereel');
  element('script').value = 'saved'; await element('saveProject').onclick();
  env.disk.get('C:/project.typereel').revision = 'external';
  element('script').value = 'local edits';
  const confirm = files.confirmReplace();
  await element('unsavedSave').onclick();
  assert.equal(element('unsavedDialog').open, true);
  assert.match(alerts.at(-1), /changed or moved/);
  assert.equal(env.disk.get('C:/project.typereel').project.script, 'saved');
  element('unsavedCancel').onclick(); assert.equal(await confirm, false);
});

test('missing videos prompt for a replacement and save the new location', async () => {
  const env = environment(), { files } = env.create(); await files.start();
  const project = { type: 'TypeReel project', version: 1, script: 'saved', rows: [],
    settings: { style: 'Editorial', progressive: false, scale: 100, pos: 65, accent: '#ffdf8b' },
    dirty: false, limit: 5, video: { name: 'clip.mp4', size: 100, path: 'C:/old/clip.mp4' },
    duration: 2, width: 720, height: 1280, demo: false };
  env.disk.set('C:/project.typereel', { project, revision: '1' });
  env.selections.push('C:/project.typereel');
  const opening = element('openProject').onclick(); await tick();
  assert.equal(element('relinkDialog').open, true);
  await element('relinkChoose').onclick(); await opening;
  await element('saveProject').onclick();
  assert.equal(env.disk.get('C:/project.typereel').project.video.path, 'D:/new/clip.mp4');
});

test('startup option off leaves the demo open', async () => {
  const env = environment(); let { files } = env.create(); await files.start();
  env.selections.push('C:/project.typereel'); element('script').value = 'saved';
  await element('saveProject').onclick();
  ({ files } = env.create()); await files.start(); await tick();
  assert.equal(element('reopenProject').checked, false);
  assert.equal(element('script').value, 'demo');
});


test('older cached projects recover and can be linked to an existing project file once', async () => {
  const env = environment();
  const old = { type: 'TypeReel project', version: 1, script: 'older work', rows: [],
    settings: { style: 'Editorial', progressive: false, scale: 100, pos: 65, accent: '#ffdf8b' },
    dirty: false, limit: 5, video: null, duration: 2, width: 720, height: 1280, demo: true };
  env.disk.set('C:/older.typereel', { project: structuredClone(old), revision: 'prior' });
  env.setPreferences({ reopen: true, last: old });
  const { files } = env.create(); await files.start(); await tick();
  assert.equal(element('script').value, 'older work');
  assert.match(element('msg').textContent, /Recovered/);
  env.selections.push('C:/older.typereel');
  await element('openProject').onclick();
  element('script').value = 'linked edit'; await element('saveProject').onclick();
  assert.equal(env.disk.get('C:/older.typereel').project.script, 'linked edit');
  assert.equal(env.calls.filter(c => c.route === 'project-select').length, 1);
});

test('when startup is disabled and re-enabled the latest saved project remains selected', async () => {
  const env = environment(), { files } = env.create(); await files.start();
  env.selections.push('C:/project.typereel'); element('script').value = 'saved';
  await element('saveProject').onclick();
  element('reopenProject').checked = true; await element('reopenProject').onchange();
  element('reopenProject').checked = false; await element('reopenProject').onchange();
  assert.equal(env.preferences.lastPath, 'C:/project.typereel');
  element('reopenProject').checked = true; await element('reopenProject').onchange();
  assert.equal(env.preferences.lastPath, 'C:/project.typereel');
});

test('cancelled first save leaves work intact and can cancel quit', async () => {
  const env = environment(), { files } = env.create(); await files.start();
  element('script').value = 'unsaved work';
  const confirming = files.confirmReplace();
  await element('unsavedSave').onclick();
  assert.equal(element('unsavedDialog').open, true);
  assert.equal(element('script').value, 'unsaved work');
  assert.equal(env.disk.size, 0);
  element('unsavedCancel').onclick(); assert.equal(await confirming, false);
});
