import { $, v, msg, clock } from './ui.mjs';
export function bindCaptions(state, { draw, refresh, invalidate }, displayNote) {
  function select(i, jump = true) {
    if (!state.rows[i]) return;
    state.chosen = i;
    let r = state.rows[i];
    if (jump) {
      v.pause();
      v.currentTime = r.start + Math.min(0.14, (r.end - r.start) / 2);
    }
    for (let [n, b] of [...$('list').children].entries()) b.classList.toggle('current', i === n);
    $('index').textContent = i + 1 + ' / ' + state.rows.length;
    $('chips').replaceChildren();
    $('wordTime').textContent = r.tokens
      ? r.tokens.map((t) => t.text + ' ' + t.start.toFixed(2) + 's').join('  ·  ')
      : '';
    r.words.forEach((w, j) => {
      let b = document.createElement('button');
      b.textContent = w;
      if (r.tokens) {
        const m = r.tokens[j];
        b.title = m.start.toFixed(2) + ' – ' + m.end.toFixed(2) + ' s';
        if (m.score < -4.5 || m.evidence < 0.25) b.style.borderColor = '#d56a31';
      }
      b.classList.toggle('chosen', j === r.focus);
      b.onclick = () => {
        r.focus = j;
        list();
        select(i);
        refresh();
      };
      $('chips').append(b);
    });
    $('start').value = r.start.toFixed(3);
    $('end').value = r.end.toFixed(3);
    if (jump) draw();
  }
  function list() {
    $('list').replaceChildren();
    $('count').textContent = state.rows.length + ' lines';
    state.rows.forEach((r, i) => {
      let b = document.createElement('button'),
        s = document.createElement('small'),
        txt = document.createElement('span');
      s.textContent = clock(r.start) + (r.review ? ' • Check' : '');
      if (r.review) {
        s.style.color = '#993c0c';
        b.title = 'Weak word match. Click and listen before exporting.';
      }
      b.append(s, txt);
      r.words.forEach((w, j) => {
        let word = document.createElement(j === r.focus ? 'strong' : 'span');
        word.textContent = w + ' ';
        txt.append(word);
      });
      b.onclick = () => select(i);
      $('list').append(b);
    });
  }
  function apply(newRows, info) {
    state.rows = newRows;
    displayNote();
    state.dirty = false;
    invalidate();
    list();
    msg(info);
    $('status').textContent = info;
    if (state.rows.length) select(0);
    else {
      $('wordTime').textContent = '';
      $('chips').replaceChildren();
      state.chosen = -1;
      $('index').textContent = '';
      $('start').value = $('end').value = '';
    }
  }
  function editTime(side, num) {
    if (state.chosen < 0) return;
    let i = state.chosen,
      r = state.rows[i],
      p = state.rows[i - 1],
      n = state.rows[i + 1],
      x = Math.round(num * 1000) / 1000;
    let valid =
      Number.isFinite(x) &&
      x >= 0 &&
      x <= v.duration + 0.001 &&
      (side === 'start'
        ? x <= r.end - 0.04 && (!p || x >= p.start + 0.04)
        : x >= r.start + 0.04 && (!n || x <= n.end - 0.04));
    if (!valid) {
      msg('Choose a time within this caption or its neighbour.');
      select(i, false);
      return;
    }
    if (side === 'start' && p && p.end > x) p.end = x;
    if (side === 'end' && n && n.start < x) n.start = x;
    r[side] = x;
    list();
    select(i, false);
    $('done').hidden = true;
    msg('Timing updated.');
    draw();
  }
  for (let key of ['start', 'end']) $(key).onchange = () => editTime(key, $(key).valueAsNumber);
  $('setIn').onclick = () => editTime('start', v.currentTime);
  $('setOut').onclick = () => editTime('end', v.currentTime);

  return { select, apply };
}
