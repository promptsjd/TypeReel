export async function request(route, body) {
  let r;
  try {
    r = await fetch(route, {
      method: 'POST',
      body: body instanceof File ? body : JSON.stringify(body),
    });
  } catch {
    throw Error(
      'TypeReel lost its local connection. Leave the Start.cmd window open. If it closed, run Start.cmd again and use its new browser tab.',
    );
  }
  if (!r.ok) throw Error((await r.json()).error || 'Unable to finish.');
  return route === 'sprite' ? r.blob() : r.json();
}

export async function get(route) {
  return (await fetch(route)).json();
}
