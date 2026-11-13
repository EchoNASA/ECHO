// Generated with AI assistance (pi/GPT) — reviewed by lane B / pending human review
export function h(tag, props = {}, ...kids) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value == null || value === false) continue;
    if (key === 'class' || key === 'className') el.className = value;
    else if (key.startsWith('on') && typeof value === 'function') el.addEventListener(key.slice(2).toLowerCase(), value);
    else if (key === 'disabled') { el.disabled = Boolean(value); if (value) el.setAttribute('disabled', ''); }
    else el.setAttribute(key, value === true ? '' : String(value));
  }
  function append(child) {
    if (Array.isArray(child)) child.forEach(append);
    else if (child != null && child !== false) el.append(typeof child === 'object' ? child : document.createTextNode(String(child)));
  }
  kids.forEach(append);
  return el;
}

export async function api(path, opts = {}) {
  const response = await fetch(path, opts);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const detail = typeof body.detail === 'string' ? body.detail : response.statusText || `HTTP ${response.status}`;
    const error = new Error(detail);
    error.status = response.status;
    throw error;
  }
  return response;
}
export async function getJSON(path) { return (await api(path)).json(); }
export async function postJSON(path, body) {
  return (await api(path, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json();
}
