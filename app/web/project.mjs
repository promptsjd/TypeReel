import { $, v, script, msg, work } from './ui.mjs';
import { request } from './api.mjs';
import { parseSrt, formatSrt } from './srt.mjs';
export function bindProject(state, meta, apply) {
  const config = () => ({ ...meta(), settings: state.settings, rows: state.rows });
  script.oninput = () => {
    state.dirty = true;
    msg('Align script to apply your script changes.');
  };
  $('read').onclick = () => $('textFile').click();
  $('textFile').onchange = async (e) => {
    let f = e.target.files[0];
    if (!f) return;
    e.target.value = '';
    let str = (await f.text()).replace(/\r/g, '').trim();
    if (!/\.srt$/i.test(f.name)) {
      script.value = str;
      script.oninput();
      return;
    }
    try {
      const rr = parseSrt(str, v.duration);
      script.value = rr.map((r) => r.words.join(' ')).join('\n');
      apply(rr, 'SRT timing imported · No need to regenerate');
    } catch {
      alert(
        'Load your matching video first. Use a timed SRT with up to 12 words per caption and no overlaps.',
      );
    }
  };
  $('sync').onclick = () =>
    work('Generating captions', async () => {
      if (!state.live) throw Error('Choose a playable video first.');
      if (!script.value.trim()) throw Error('Paste or load your script.');
      const rr = await request('sync', {
        ...meta(),
        script: script.value,
        limit: $('limit').value,
      });
      const checks = rr.filter((r) => r.review).length;
      apply(
        rr,
        checks
          ? checks + ' captions to check · Low-confidence matches'
          : 'Speech aligned · Review before export',
      );
    });
  function ready() {
    if (!state.live || !state.rows.length || state.dirty) {
      alert('Align script for your current script first.');
      return false;
    }
    return true;
  }
  $('export').onclick = () => {
    if (ready())
      work('Preparing MP4', async () => {
        await request('export', config());
        $('done').hidden = false;
        $('done').click();
        msg('MP4 ready. Save it before quitting.');
      });
  };
  $('srt').onclick = () => {
    if (!ready()) return;
    const txt = formatSrt(state.rows);
    let a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([txt], { type: 'text/plain;charset=utf-8' }));
    a.download = 'TypeReel.srt';
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
  };
}
