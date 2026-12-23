export const example =
  'Roman Urdu aur English?\nDono ek hi script mein.\nHar word, voice ke saath.\nBilkul free. No watermark.';

export function demoRows() {
  let rr = example
    .split('\n')
    .map((s, i) => ({ words: s.split(' '), start: i * 2, end: i * 2 + 2, focus: [3, 3, 4, 1][i] }));
  // Only the silent sample has illustrative timings.
  rr.forEach((r) => {
    r.demoStarts = r.words.map((_, j) => r.start + (j * 1.2) / (r.words.length - 1));
  });

  return rr;
}
