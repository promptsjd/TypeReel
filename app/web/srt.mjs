export function parseSrt(str, duration) {
  let time = (s) =>
    s
      .replace(',', '.')
      .split(':')
      .reduce((n, t) => n * 60 + Number(t), 0);
  let end = 0;
  let rr = str.split(/\n\s*\n/).map((s) => {
    let lines = s.split('\n'),
      i = lines.findIndex((l) => l.includes('-->'));
    let [a, b] = lines[i].split('-->').map((t) => time(t.trim()));
    let words = lines
      .slice(i + 1)
      .join(' ')
      .trim()
      .split(/\s+/);
    if (!(a >= end - 0.0001 && b > a && b <= duration + 0.002 && words.length <= 12 && words[0]))
      throw Error();
    end = b;
    return {
      start: a,
      end: b,
      words,
      focus: words.reduce((k, x, j) => (x.length > words[k].length ? j : k), 0),
    };
  });
  if (rr.length > 400) throw Error();

  return rr;
}
export function formatSrt(rows) {
  let ts = (t) => new Date(Math.round(t * 1000)).toISOString().slice(11, 23).replace('.', ',');
  let txt = rows
    .map((r, i) => i + 1 + '\n' + ts(r.start) + ' --> ' + ts(r.end) + '\n' + r.words.join(' '))
    .join('\n\n');

  return txt + '\n';
}
