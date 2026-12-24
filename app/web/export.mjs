import { $, msg, work } from './ui.mjs';
import { request } from './api.mjs';

export function bindExport(config, ready) {
  const dialog = $('exportDialog');
  const form = $('exportForm');
  const selected = () => form.elements.exportFormat.value;
  function updateOptions() {
    $('alphaOptions').hidden = selected() !== 'alpha';
  }
  $('export').onclick = () => {
    if (!ready()) return;
    updateOptions();
    dialog.showModal();
  };
  form.onchange = updateOptions;
  $('cancelExport').onclick = () => dialog.close();
  form.onsubmit = (event) => {
    event.preventDefault();
    const alpha = selected() === 'alpha';
    const format = alpha ? ($('exportAudio').checked ? 'alpha_audio' : 'alpha') : 'mp4';
    dialog.close();
    work(alpha ? 'Preparing transparent MOV' : 'Preparing MP4', async () => {
      $('done').hidden = true;
      await request('export', { ...config(), format });
      $('done').href = alpha ? 'result.mov' : 'result.mp4';
      $('done').download = alpha ? 'TypeReel.mov' : 'TypeReel.mp4';
      $('done').textContent = alpha ? 'Download transparent MOV again' : 'Download MP4 again';
      $('done').hidden = false;
      $('done').click();
      msg((alpha ? 'Transparent MOV' : 'MP4') + ' ready. Save it before quitting.');
    });
  };
}
