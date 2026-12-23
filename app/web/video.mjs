import { $, v, script, msg, clock, work } from './ui.mjs';
import { request } from './api.mjs';
import { demoRows, example } from './demo.mjs';
export function bindVideo(state, apply) {
  let videoURL;
  function fit() {
    if (!v.videoWidth) return;
    let screen = $('screen'),
      scale = Math.min(screen.clientHeight / v.videoHeight, screen.clientWidth / v.videoWidth);
    $('box').style.height = v.videoHeight * scale + 'px';
    $('box').style.width = v.videoWidth * scale + 'px';
  }
  new ResizeObserver(fit).observe($('screen'));
  async function openVideo(f) {
    if (
      ((!f && state.dirty) || (!state.demo && state.rows.length)) &&
      !confirm('Replace the video and its captions?')
    )
      return;
    let oldDemo = state.demo;
    v.pause();
    state.live = false;
    state.demo = !f;
    if (videoURL) URL.revokeObjectURL(videoURL);
    if (f && oldDemo && script.value === example) script.value = '';
    apply([], '');
    $('filename').textContent = f ? f.name.slice(0, 36) : 'TypeReel Demo';
    await new Promise((ok, no) => {
      v.onloadedmetadata = ok;
      v.onerror = () => no(Error('Cannot play this file. Try an H.264 MP4 with AAC audio.'));
      v.src = f ? (videoURL = URL.createObjectURL(f)) : 'demo.mp4';
    });
    if (!Number.isFinite(v.duration) || v.duration > 600)
      throw Error('Use a Reel under 10 minutes.');
    $('box').style.aspectRatio = v.videoWidth + '/' + v.videoHeight;
    fit();
    $('seek').max = v.duration;
    $('dur').textContent = clock(v.duration);
    $('dim').textContent = v.videoWidth + ' × ' + v.videoHeight;
    if (f) await request('video', f);
    $('sync').disabled = state.demo;
    state.live = true;
    if (state.demo) {
      script.value = example;
      const rr = demoRows();
      apply(rr, 'Silent demo · Choose your video to align speech');
    } else {
      msg('Paste your spoken script or open a .txt or .srt file.');
      $('status').textContent = 'Ready for your script';
    }
  }
  $('sample').onclick = () => work('Opening demo', () => openVideo(null));
  $('pick').onclick = () => $('videoFile').click();
  $('videoFile').onchange = (e) => {
    let f = e.target.files[0];
    if (f) work('Opening video', () => openVideo(f));
    e.target.value = '';
  };

  return openVideo;
}
