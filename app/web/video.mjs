import { $, v, script, msg, clock, work } from './ui.mjs';
import { request } from './api.mjs';
import { demoRows, example } from './demo.mjs';
export function bindVideo(state, apply, beforeReplace, onReplace) {
  let currentFile = null;
  const url = name => name + '?v=' + Date.now() + '-' + Math.random();
  async function probe(project = null) {
    const probe = document.createElement('video');
    probe.preload = 'metadata';
    await new Promise((ok, no) => {
      probe.onloadedmetadata = ok;
      probe.onerror = () => no(Error('Cannot play this file. Try an H.264 MP4 with AAC audio.'));
      probe.src = url('candidate-video');
    });
    if (!Number.isFinite(probe.duration) || probe.duration > 600 || probe.duration <= 0)
      throw Error('Use a Reel under 10 minutes.');
    const matches = !project || (Math.abs(probe.duration - project.duration) <= .05 &&
      probe.videoWidth === project.width && probe.videoHeight === project.height);
    probe.removeAttribute('src');
    probe.load();
    if (!matches) throw Error('The selected video dimensions or duration do not match this project.');
  }
  function fit() {
    if (!v.videoWidth) return;
    let screen = $('screen'),
      scale = Math.min(screen.clientHeight / v.videoHeight, screen.clientWidth / v.videoWidth);
    $('box').style.height = v.videoHeight * scale + 'px';
    $('box').style.width = v.videoWidth * scale + 'px';
  }
  new ResizeObserver(fit).observe($('screen'));
  async function openVideo(f, prevalidated = false) {
    if (f) {
      if (!prevalidated) await probe();
      await request('commit-video', {});
    }
    let oldDemo = state.demo;
    v.pause();
    state.live = false;
    state.demo = !f;
    if (f && oldDemo && script.value === example) script.value = '';
    apply([], '');
    $('filename').textContent = f ? f.name.slice(0, 36) : 'TypeReel Demo';
    await new Promise((ok, no) => {
      v.onloadedmetadata = ok;
      v.onerror = () => no(Error('Cannot play this file. Try an H.264 MP4 with AAC audio.'));
      v.src = f ? url('source-video') : 'demo.mp4';
    });
    if (!Number.isFinite(v.duration) || v.duration > 600)
      throw Error('Use a Reel under 10 minutes.');
    $('box').style.aspectRatio = v.videoWidth + '/' + v.videoHeight;
    fit();
    $('seek').max = v.duration;
    $('dur').textContent = clock(v.duration);
    $('dim').textContent = v.videoWidth + ' × ' + v.videoHeight;
    $('sync').disabled = state.demo;
    state.live = true;
    currentFile = f;
    onReplace();
    if (state.demo) {
      script.value = example;
      const rr = demoRows();
      apply(rr, 'Silent demo · Choose your video to align speech');
    } else {
      msg('Paste your spoken script or open a .txt or .srt file.');
      $('status').textContent = 'Ready for your script';
    }
  }
  $('sample').onclick = async () => {
    if (await beforeReplace()) work('Opening demo', () => openVideo(null));
  };
  $('pick').onclick = async () => {
    if (!(await beforeReplace())) return;
    $('pick').disabled = true;
    try {
      msg('Choose a video in the file window.');
      const selected = await request('select-video', {});
      if (selected.cancelled) { msg(''); return; }
      await work('Opening video', async () => {
        const file = await request('locate-video', { path: selected.path });
        await openVideo(file);
      });
    } catch (e) { msg(e.message); alert(e.message); }
    finally { $('pick').disabled = false; }
  };

  return { openVideo, probe, currentFile: () => currentFile };
}
