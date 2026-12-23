// Optional developer checks with node --test tests/editor.test.mjs.
import test from 'node:test';
import assert from 'node:assert/strict';
import { demoRows, example } from '../app/web/demo.mjs';
import { formatSrt, parseSrt } from '../app/web/srt.mjs';

test('demo starts fresh with four groups and the approved emphasis', () => {
  const rows = demoRows();
  assert.equal(rows.map(r => r.words.join(' ')).join('\n'), example);
  assert.equal(rows.flatMap(r => r.words).length, 18);
  assert.deepEqual(rows.map(r => r.words[r.focus]), ['English?', 'script', 'saath.', 'free.']);
  assert.equal(rows[3].end, 8);
  rows[0].focus = 0;
  assert.equal(demoRows()[0].focus, 3);
});

test('SRT round trip preserves cue times without inventing word timings', () => {
  const text = '1\n00:00:00,120 --> 00:00:01,750\nRoman Urdu\n';
  const [row] = parseSrt(text.trim(), 2);
  assert.equal(formatSrt([row]), text);
  assert.equal(row.tokens, undefined);
  assert.throws(() => parseSrt(text + '\n' + text, 2));
});
