import { $, v, clock, msg } from './ui.mjs';
import { request } from './api.mjs';
export function stageAt(r, progressive, time) {
  const n =
    progressive && (r.tokens || r.demoStarts)?.length === r.words.length ? r.words.length : 1;
  let step = 0;
  const last = Math.max(r.start, r.end - 1 / 30);
  while (step + 1 < n) {
    let onset = r.tokens ? r.tokens[step + 1].start : r.demoStarts[step + 1];
    if (time < Math.min(last, onset)) break;
    step++;
  }

  return { step, count: n };
}
export function createPreview(state, meta, onVisible) {
  const layer = $('layer');
  let gen = 0,
    visible = -1;
  const urls = new Map(),
    pending = new Set();
  function invalidate() {
    gen++;
    for (let u of urls.values()) URL.revokeObjectURL(u);
    urls.clear();
    pending.clear();
    layer.hidden = true;
    visible = -1;
    $('done').hidden = true;
  }
  function paint() {
    const r = state.rows[visible],
      url = urls.get(visible);
    if (!r || !url) {
      layer.hidden = true;
      return;
    }
    // Same boundaries as reveal_starts. All word stages share a single image.
    const { step, count: n } = stageAt(r, state.settings.progressive, v.currentTime);
    const top = -100 * step + '%',
      height = 100 * n + '%';
    if (layer.style.height !== height) layer.style.height = height;
    if (layer.style.top !== top) layer.style.top = top;
    if (layer.src !== url) layer.src = url;
    layer.hidden = false;
  }
  async function loadArt(i) {
    if (!state.rows[i] || urls.has(i) || pending.has(i)) return;
    let ticket = gen;
    pending.add(i);
    try {
      let blob = await request('sprite', {
        ...meta(),
        row: state.rows[i],
        settings: state.settings,
      });
      if (gen !== ticket) return;
      let url = URL.createObjectURL(blob);
      urls.set(i, url);
      if (i === visible) paint();
    } catch (e) {
      if (gen === ticket) msg(e.message);
    } finally {
      if (ticket === gen) pending.delete(i);
    }
  }
  let frame;
  function draw() {
    cancelAnimationFrame(frame);
    let t = v.currentTime;
    $('seek').value = t;
    $('now').textContent = clock(t);
    let i = state.rows.findIndex((r) => t >= r.start && t < r.end);
    if (visible !== i) {
      visible = i;
      if (i !== -1 && !v.paused && i !== state.chosen) onVisible(i);
    }
    paint();
    if (i >= 0) {
      loadArt(i);
      loadArt(i + 1);
      loadArt(i + 2);
    } else if (state.settings.progressive) {
      let next = state.rows.findIndex((r) => r.start > t);
      if (next >= 0) loadArt(next);
    }
    if (!v.paused) frame = requestAnimationFrame(draw);
  }
  function refresh() {
    invalidate();
    draw();
    loadArt(state.chosen);
  }
  $('seek').oninput = (e) => {
    v.pause();
    v.currentTime = +e.target.value;
    draw();
  };
  $('play').onclick = () => {
    if (state.live) v.paused ? v.play().catch((e) => msg(e.message)) : v.pause();
  };
  $('box').onclick = $('play').onclick;
  $('restart').onclick = () => {
    v.currentTime = 0;
    draw();
  };
  v.onseeked = () => draw();
  v.onplay = () => {
    $('play').textContent = 'Ⅱ';
    if (visible >= 0) onVisible(visible);
    draw();
  };
  v.onpause = () => {
    $('play').textContent = '▶';
    draw();
  };
  document.onkeydown = (e) => {
    if (
      e.code === 'Space' &&
      !['INPUT', 'SELECT', 'TEXTAREA', 'BUTTON', 'SUMMARY'].includes(e.target.tagName) &&
      !document.querySelector('dialog[open]')
    ) {
      e.preventDefault();
      $('play').click();
    }
  };

  return { draw, refresh, invalidate };
}
