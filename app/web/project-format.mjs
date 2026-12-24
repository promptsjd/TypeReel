// The project is plain JSON; video remains a separate user-selected file.
export function makeProject({ script, rows, settings, dirty, limit, video, duration, width, height, demo }) {
  return { type: 'TypeReel project', version: 1, script, rows, settings, dirty, limit,
    video: demo ? null : { name: video.name, size: video.size, ...(video.path ? { path: video.path } : {}), ...(video.sha256 ? { sha256: video.sha256 } : {}) }, duration, width, height, demo };
}

export function readProject(text) {
  const p = JSON.parse(text);
  if (!p || p.type !== 'TypeReel project' || p.version !== 1 || typeof p.script !== 'string' ||
      p.script.length > 500000 || !Array.isArray(p.rows) || p.rows.length > 400 ||
      !p.settings || !['Editorial', 'Poster', 'Ink', 'Modern'].includes(p.settings.style) ||
      !/^#[0-9a-f]{6}$/i.test(p.settings.accent) ||
      !Number.isFinite(p.settings.scale) || p.settings.scale < 60 || p.settings.scale > 140 ||
      !Number.isFinite(p.settings.pos) || p.settings.pos < 10 || p.settings.pos > 90 ||
      typeof p.settings.progressive !== 'boolean' || typeof p.dirty !== 'boolean' ||
      ![1, 2, 3, 4, 5, 6, 8].includes(p.limit) || typeof p.demo !== 'boolean' ||
      !Number.isFinite(p.duration) || p.duration <= 0 || p.duration > 600 ||
      !Number.isInteger(p.width) || p.width < 80 || p.width > 4096 ||
      !Number.isInteger(p.height) || p.height < 80 || p.height > 4096 ||
      (!p.demo && (!p.video || typeof p.video.name !== 'string' ||
       !Number.isSafeInteger(p.video.size) || p.video.size <= 0 || p.video.size > 4 * 1024 ** 3 ||
       (p.video.path !== undefined && (typeof p.video.path !== 'string' || p.video.path.length > 32767)) ||
       (p.video.sha256 !== undefined && !/^[a-f0-9]{64}$/.test(p.video.sha256)))))
    throw Error('This is not a supported TypeReel project.');
  let end = 0;
  for (const row of p.rows) {
    if (!row || !Array.isArray(row.words) || !row.words.length || row.words.length > 12 ||
        row.words.some(w => typeof w !== 'string' || w.length > 100) ||
        !Number.isInteger(row.focus) || row.focus < 0 || row.focus >= row.words.length ||
        !Number.isFinite(row.start) || !Number.isFinite(row.end) || row.start < end ||
        row.end <= row.start || row.end > p.duration + .002 ||
        (row.tokens && (!Array.isArray(row.tokens) || row.tokens.length !== row.words.length ||
          row.tokens.some(t => !t || typeof t.text !== 'string' || !Number.isFinite(t.start) ||
            !Number.isFinite(t.end) || !Number.isFinite(t.score) || !Number.isFinite(t.evidence)))) ||
        (row.demoStarts && (!Array.isArray(row.demoStarts) || row.demoStarts.length !== row.words.length ||
          row.demoStarts.some(t => !Number.isFinite(t)))))
      throw Error('This project has invalid caption data.');
    end = row.end;
  }
  return p;
}
