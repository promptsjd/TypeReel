import { get } from './api.mjs';
export const $ = (id) => document.getElementById(id);
export const v = $('film'),
  script = $('script');
export const msg = (t) => ($('msg').textContent = t);
export const clock = (t) =>
  Math.floor(t / 60) +
  ':' +
  String(Math.floor(t % 60)).padStart(2, '0') +
  '.' +
  (Math.floor(t * 10 + 1e-6) % 10);
export async function work(name, fn) {
  v.pause();
  msg('');
  $('busy').showModal();
  $('task').textContent = name;
  let t = setInterval(async () => {
    try {
      let s = (await get('status')).status;
      if (s !== 'Ready') $('task').textContent = s;
    } catch {}
  }, 650);
  try {
    await fn();
  } catch (e) {
    msg(e.message);
    alert(e.message);
  } finally {
    clearInterval(t);
    $('busy').close();
  }
}
