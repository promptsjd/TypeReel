import { $, msg, work } from './ui.mjs';
import { request } from './api.mjs';
export const initial = {
  progressive: false,
  style: 'Editorial',
  scale: 100,
  pos: 65,
  accent: '#ffdf8b',
};

export function bindStyles(state, refresh) {
  let timer;
  function displayNote() {
    $('displayNote').hidden =
      !state.settings.progressive ||
      !state.rows.some((r) => !r.tokens && !r.demoStarts && r.words.length > 1);
  }
  $('display').onchange = () => {
    state.settings.progressive = $('display').value === 'progressive';
    displayNote();
    clearTimeout(timer);
    refresh();
  };
  function setLook() {
    $('display').value = state.settings.progressive ? 'progressive' : 'full';
    displayNote();
    for (let b of $('looks').children)
      b.classList.toggle('chosen', state.settings.style === b.dataset.style);
    $('accent').value = state.settings.accent;
    $('pos').value = 100 - state.settings.pos;
    $('scale').value = state.settings.scale;
    $('sizeOut').textContent = state.settings.scale + '%';
    $('posOut').textContent = 100 - state.settings.pos + '%';
    for (let b of $('colors').querySelectorAll('button'))
      b.classList.toggle('active', b.dataset.col === state.settings.accent);
    clearTimeout(timer);
    timer = setTimeout(refresh, 75);
  }
  for (let b of $('looks').children) {
    b.onclick = () => {
      state.settings.style = b.dataset.style;
      setLook();
    };
    const image = document.createElement('img');
    image.src = 'type-' + b.dataset.style;
    image.alt = '';
    image.style = 'height:40px;max-width:100%;object-fit:contain;object-position:left';
    b.firstChild.replaceWith(image);
  }
  for (let col of ['#ffdf8b', '#ffffff', '#d8ff85', '#ffa699', '#8ee2ff']) {
    let b = document.createElement('button');
    b.title = col;
    b.dataset.col = col;
    b.style.background = col;
    b.onclick = () => {
      state.settings.accent = col;
      setLook();
    };
    $('colors').insertBefore(b, $('accent'));
  }
  $('accent').oninput = (e) => {
    state.settings.accent = e.target.value;
    setLook();
  };
  $('scale').oninput = (e) => {
    state.settings.scale = +e.target.value;
    setLook();
  };
  $('pos').oninput = (e) => {
    state.settings.pos = 100 - e.target.value;
    setLook();
  };
  $('reset').onclick = () => {
    state.settings = { ...initial };
    setLook();
  };
  $('save').onclick = () =>
    work('Saving style', async () => {
      await request('save', state.settings);
      msg('Style saved for your next session.');
    });

  return { displayNote, setLook };
}
