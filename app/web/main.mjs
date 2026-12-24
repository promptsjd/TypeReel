import { get, request } from './api.mjs';
import { $, v, work } from './ui.mjs';
import { createPreview } from './preview.mjs';
import { bindCaptions } from './captions.mjs';
import { bindStyles, initial } from './styles.mjs';
import { bindVideo } from './video.mjs';
import { bindProject } from './project.mjs';
import { bindProjectFiles } from './project-files.mjs';
import { bindProjectMenu } from './project-menu.mjs';

// One project per launcher. Each panel keeps its transient state private.
const state = {
  settings: { ...initial },
  rows: [],
  chosen: -1,
  demo: true,
  live: false,
  dirty: false,
};
const meta = () => ({
  width: v.videoWidth,
  height: v.videoHeight,
  duration: v.duration,
  demo: state.demo,
});
const preview = createPreview(state, meta, (index) => captions.select(index, false));
const styles = bindStyles(state, preview.refresh);
const captions = bindCaptions(state, preview, styles.displayNote);
let files;
const video = bindVideo(state, captions.apply, () => files.confirmReplace(), () => files?.videoChanged());
bindProject(state, meta, captions.apply);
bindProjectMenu();
files = bindProjectFiles(state, meta, video, captions, styles);

$('quit').onclick = async () => {
  if (await files.confirmReplace()) {
    v.pause();
    await request('quit', {});
    document.body.textContent = 'TypeReel closed. You can close this tab.';
  }
};

work('Starting TypeReel', async () => {
  state.settings = { ...initial, ...(await get('style')) };
  styles.setLook();
  await video.openVideo(null);
  await files.start();
});
