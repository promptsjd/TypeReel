import { $, script, msg, work } from './ui.mjs';
import { get, request } from './api.mjs';
import { makeProject, readProject } from './project-format.mjs';

export function bindProjectFiles(state, meta, video, captions, styles) {
  let handle = null, baseline = '', saving = false, preferences = { reopen: false, last: null, lastPath: null };
  const snapshot = () => makeProject({ script: script.value, rows: state.rows, settings: state.settings,
    dirty: state.dirty, limit: +$('limit').value, video: video.currentFile(), ...meta() });
  const fingerprint = () => state.live ? JSON.stringify(snapshot()) : '';
  const changed = () => !!baseline && fingerprint() !== baseline;
  const noteError = e => { if (e.name !== 'AbortError') { msg(e.message); alert(e.message); } };
  async function persistPreferences() { await request('project-state', preferences); }
  async function remember(project, target) {
    preferences.last = project;
    preferences.lastPath = target?.path || null;
    try { await persistPreferences(); return true; }
    catch { msg('Project saved, but the startup preference could not be stored.'); return false; }
  }
  async function save(asNew = false) {
    if (saving) return false;
    if (!state.live) { alert('Choose a playable video first.'); return false; }
    saving = true;
    try {
      const project = snapshot();
      const contents = JSON.stringify(project);
      if (new Blob([contents]).size >= 8 * 1024 * 1024) throw Error('Project file is too large.');
      readProject(contents);
      const target = asNew || !handle ? await request('project-select', { mode: 'save' }) : handle;
      if (target.cancelled) return false;
      const saved = await request('project-write', { ...target, project });
      handle = saved;
      baseline = JSON.stringify(project);
      if (await remember(project, saved)) msg('Project saved. Keep the original video to reopen it.');
      return true;
    } catch (e) { noteError(e); return false; }
    finally { saving = false; }
  }
  function confirmReplace() {
    if (!changed()) return Promise.resolve(true);
    const dialog = $('unsavedDialog');
    return new Promise(resolve => {
      const finish = value => { dialog.close(); resolve(value); };
      $('unsavedCancel').onclick = () => finish(false);
      $('unsavedDiscard').onclick = () => finish(true);
      $('unsavedSave').onclick = async () => { if (await save()) finish(true); };
      dialog.oncancel = event => { event.preventDefault(); finish(false); };
      dialog.showModal();
    });
  }
  async function locateVideo(project) {
    if (project.demo) return null;
    if (project.video.path) {
      const busy = $('busy');
      busy.showModal();
      $('task').textContent = 'Finding project video';
      try {
        const file = await request('locate-video', { path: project.video.path, expected: project.video });
        await video.probe(project);
        return file;
      } catch (e) {
        if (e.message.includes('lost its local connection')) throw e;
      } finally { busy.close(); }
    }
    const dialog = $('relinkDialog');
    $('relinkMessage').textContent = 'Could not find the original video. Select ' + project.video.name + ' to open this project.';
    return new Promise((resolve, reject) => {
      const cancel = () => { dialog.close(); reject(new DOMException('Cancelled', 'AbortError')); };
      $('relinkCancel').onclick = cancel;
      dialog.oncancel = event => { event.preventDefault(); cancel(); };
      $('relinkChoose').onclick = async () => {
        try {
          $('relinkChoose').disabled = true;
          const selected = await request('select-video', {});
          if (selected.cancelled) return;
          $('relinkMessage').textContent = 'Checking the selected video...';
          const file = await request('locate-video', { path: selected.path,
            expected: { size: project.video.size, sha256: project.video.sha256 } });
          await video.probe(project);
          dialog.close();
          resolve(file);
        } catch (e) { noteError(e); }
        finally {
          $('relinkChoose').disabled = false;
          $('relinkMessage').textContent = 'Could not find the original video. Select ' + project.video.name + ' to open this project.';
        }
      };
      dialog.showModal();
    });
  }
  async function restore(project, file, openedHandle) {
    await video.openVideo(file, !!file);
    state.settings = project.settings;
    styles.setLook();
    script.value = project.script;
    $('limit').value = String(project.limit);
    const relocated = file && project.video.path !== file.path;
    captions.apply(project.rows, relocated
      ? 'Video reconnected. Save the project to keep its new location.' : 'Project opened.');
    state.dirty = project.dirty;
    handle = openedHandle;
    baseline = JSON.stringify(project);
    await remember(project, openedHandle);
  }
  $('openProject').onclick = async () => {
    if (!(await confirmReplace())) return;
    try {
      const selected = await request('project-select', { mode: 'open' });
      if (selected.cancelled) return;
      const opened = await request('project-read', { path: selected.path });
      const p = readProject(JSON.stringify(opened.project));
      const file = await locateVideo(p);
      await work('Opening project', () => restore(p, file, { path: opened.path, revision: opened.revision }));
    } catch (e) { noteError(e); }
  };
  $('saveProject').onclick = () => save();
  $('saveProjectAs').onclick = () => save(true);
  $('reopenProject').onchange = async () => {
    const previous = preferences.reopen;
    preferences.reopen = $('reopenProject').checked;
    try { await persistPreferences(); }
    catch (e) { preferences.reopen = previous; $('reopenProject').checked = previous; noteError(e); }
  };
  window.addEventListener('beforeunload', event => { if (changed()) event.preventDefault(); });
  async function start() {
    try { preferences = { ...preferences, ...(await get('project-state')) }; } catch {}
    $('reopenProject').checked = !!preferences.reopen;
    baseline = fingerprint();
    if (!preferences.reopen || (!preferences.last && !preferences.lastPath)) return;
    setTimeout(async () => {
      let target = null, recovered = false;
      try {
        let p;
        if (preferences.lastPath) {
          try {
            const opened = await request('project-read', { path: preferences.lastPath });
            p = readProject(JSON.stringify(opened.project));
            target = { path: opened.path, revision: opened.revision };
          } catch (e) {
            if (e.message.includes('lost its local connection')) throw e;
            recovered = true;
          }
        } else recovered = true;
        if (!p) {
          if (!preferences.last) throw Error('The last project could not be opened.');
          p = readProject(JSON.stringify(preferences.last));
        }
        const file = await locateVideo(p);
        await work('Opening project', () => restore(p, file, target));
        if (recovered) msg('Recovered the last project copy. Use Save as to choose a project file.');
      } catch (e) { noteError(e); }
    }, 0);
  }
  return { start, confirmReplace, videoChanged: () => { handle = null; } };
}
