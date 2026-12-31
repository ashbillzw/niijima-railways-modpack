import { attachmentsTooLarge, validateFeedback, uploadEndpoint, packageFeedback, uploadFeedback } from './feedback-core.js';

const query = new URLSearchParams(location.search);
const embedded = query.get('embed') === '1';

const form = document.getElementById('feedback-form');
const fields = document.getElementById('form-fields');
const submit = document.getElementById('submit');
const submitLabel = document.getElementById('submit-label');
const status = document.getElementById('submission-status');
const availability = document.getElementById('availability');
const logs = document.getElementById('logs');
const version = document.getElementById('pack-version');
const pack = {};
let packRequested = false;
const inputs = { playerId: document.getElementById('player-id'), title: document.getElementById('feedback-title'), details: document.getElementById('details'), logs };
const tabs = [...document.querySelectorAll('[role="tab"]')];
let type = 'bug';
let settings = { messages: {} };
const configURL = new URL('../config/site.json', import.meta.url);
let endpoint = null;
const drafts = {};
const names = {};
function updateEndpoint() {
  endpoint = uploadEndpoint(type === 'journal' ? settings.journalUploadUrl : settings.uploadUrl, configURL);
  availability.textContent = endpoint ? '' : message('unavailable');
  submit.disabled = !endpoint || busy || submitted;
}
let busy = false;
let submitted = false;
let prepared = null;
const message = key => settings?.messages?.[key] || '';

function resizeParent() {
  if (embedded && window.parent !== window) window.parent.postMessage({ type: 'niijima-feedback-height', height: document.querySelector('.feedback-shell').getBoundingClientRect().height + 2 }, location.origin);
}
if (typeof ResizeObserver !== 'undefined') new ResizeObserver(resizeParent).observe(document.querySelector('.feedback-shell'));
window.addEventListener('resize', resizeParent);
window.addEventListener('load', resizeParent);
window.addEventListener('message', event => {
  if (event.source === window.parent && event.origin === location.origin && event.data?.type === 'niijima-feedback-measure') resizeParent();
});

function clearErrors() {
  Object.values(inputs).forEach(input => {
    input.removeAttribute('aria-invalid');
    document.getElementById(`${input.id}-error`).textContent = '';
  });
}
function dirty() {
  prepared = null;
  submitted = false;
  status.textContent = '';
  submit.disabled = !endpoint || busy;
  clearErrors();
}
function selectTab(index) {
  if (busy || type === tabs[index].dataset.kind) return;
  const nextType = tabs[index].dataset.kind;
  const journal = nextType === 'journal';
  drafts[type] = { title: inputs.title.value, details: inputs.details.value, files: [...logs.files] };
  const draft = drafts[nextType];
  inputs.title.value = draft?.title ?? '';
  inputs.details.value = draft?.details ?? '';
  setFiles(draft?.files ?? []);
  if (journal !== (type === 'journal')) {
    names[journal ? 'feedback' : 'journal'] = inputs.playerId.value;
    inputs.playerId.value = names[journal ? 'journal' : 'feedback'] ?? '';
  }
  type = nextType;
  updateVersionField();
  tabs.forEach((tab, i) => { tab.setAttribute('aria-selected', String(i === index)); tab.tabIndex = i === index ? 0 : -1; });
  document.getElementById('feedback-panel').setAttribute('aria-labelledby', tabs[index].id);
  logs.required = type !== 'suggestion';
  document.getElementById('attachment-section').hidden = !logs.required;
  logs.accept = journal ? 'image/*' : '';
  inputs.playerId.labels[0].textContent = journal ? '署名' : '游戏内ID';
  inputs.playerId.autocomplete = journal ? 'nickname' : 'username';
  inputs.details.labels[0].textContent = journal ? '正文' : '详情';
  inputs.details.placeholder = journal ? '正文至少 100 字' : type === 'bug' ? '复现步骤、预期和实际情况' : '建议及用途';
  logs.labels[0].textContent = journal ? '配图' : '错误报告';
  document.getElementById('logs-hint').hidden = journal;
  document.querySelector('.form-heading').textContent = journal ? '投稿「新岛通讯」' : 'Bug反馈 / 功能建议';
  submitLabel.textContent = journal ? '提交投稿' : '提交反馈';
  updateEndpoint();
  prefillName?.();
  updateIdWarning();
  dirty();
  renderFiles();
}
tabs.forEach((tab, index) => {
  tab.addEventListener('click', () => selectTab(index));
  tab.addEventListener('keydown', event => {
    if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === 'Home' ? 0 : event.key === 'End' ? tabs.length - 1 : (index + (event.key === 'ArrowRight' ? 1 : -1) + tabs.length) % tabs.length;
    selectTab(next);
    tabs[next].focus();
  });
});
form.addEventListener('input', dirty);
// MCEF can send Enter down/up without a character. Give the native editor first chance.
if (query.get('in_game') === '1') {
  const field = inputs.details;
  let pending = false;
  let composing = false;
  field.addEventListener('compositionstart', () => { composing = true; pending = false; });
  field.addEventListener('compositionend', () => { composing = false; pending = false; });
  field.addEventListener('keydown', event => {
    pending = event.key === 'Enter' && !composing && !event.isComposing && event.keyCode !== 229 &&
      !event.defaultPrevented && !event.ctrlKey && !event.altKey && !event.metaKey;
  });
  field.addEventListener('beforeinput', () => { pending = false; });
  field.addEventListener('blur', () => { pending = composing = false; });
  field.addEventListener('keyup', event => {
    if (event.key !== 'Enter' || !pending) return;
    pending = false;
    if (!event.isComposing && event.keyCode !== 229 && !event.defaultPrevented && !field.matches(':disabled'))
      document.execCommand('insertLineBreak');
  });
}
function updateIdWarning() {
  document.getElementById('player-id-warning').hidden = type === 'journal' || !/[^A-Za-z0-9_]/.test(inputs.playerId.value.trim());
}
inputs.playerId.addEventListener('input', updateIdWarning);
window.addEventListener('pageshow', updateIdWarning);
function setFiles(files) {
  if (!files.length) {
    logs.value = '';
    return;
  }
  const selection = new DataTransfer();
  for (const file of files) selection.items.add(file);
  logs.files = selection.files;
}
function renderFiles() {
  const list = document.getElementById('file-list');
  list.replaceChildren();
  const files = [...logs.files];
  if (attachmentsTooLarge(files, settings.limits?.maxAttachmentBytes)) {
    logs.setAttribute('aria-invalid', 'true');
    document.getElementById('logs-error').textContent = message('tooLarge');
  }
  for (const [index, file] of files.entries()) {
    const li = document.createElement('li');
    const info = document.createElement('span');
    info.textContent = `${file.name} · ${(file.size / 1048576).toFixed(2)} MiB`;
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = '×';
    remove.setAttribute('aria-label', `移除 ${file.name}`);
    remove.addEventListener('click', () => {
      setFiles(files.filter((_, i) => i !== index));
      dirty();
      renderFiles();
      const next = list.children[index] ?? list.lastElementChild;
      (next?.querySelector('button') ?? logs).focus();
    });
    li.append(info, remove);
    list.append(li);
  }
  list.hidden = !logs.files.length;
}
logs.addEventListener('change', () => { dirty(); renderFiles(); });

function setBusy(value) {
  busy = value;
  fields.disabled = value;
  tabs.forEach(tab => { tab.disabled = value; });
  submit.disabled = value || !endpoint || submitted;
  submitLabel.textContent = value ? message('uploading') : type === 'journal' ? '提交投稿' : '提交反馈';
  form.setAttribute('aria-busy', String(value));
}

function showResult(success) {
  status.textContent = message(success ? 'success' : 'failure');
  const host = window.frameElement?.id === 'feedback-frame' ? window.parent.document : document;
  const dialog = host.importNode(document.getElementById('result-template').content.firstElementChild, true);
  dialog.querySelector('p').textContent = success ? message('successDialog') : status.textContent;
  host.body.append(dialog);
  dialog.addEventListener('close', () => dialog.remove(), { once: true });
  dialog.showModal();
}

form.addEventListener('submit', async event => {
  event.preventDefault();
  if (!endpoint || busy || submitted) return;
  const values = { type, playerId: inputs.playerId.value, title: inputs.title.value, details: inputs.details.value };
  if (type === 'bug' && version) {
    values.displayVersion = version.value.trim();
    values.pack = pack;
  }
  const files = type === 'suggestion' ? [] : [...logs.files];
  const errors = validateFeedback(values, files, settings.limits);
  clearErrors();
  for (const [key, problem] of Object.entries(errors)) {
    const input = inputs[key];
    if (!input) continue;
    input.setAttribute('aria-invalid', 'true');
    document.getElementById(`${input.id}-error`).textContent = message(problem === 'size' ? 'tooLarge' : problem === 'required' ? `required_${key}` : problem);
  }
  if (Object.keys(errors).length) { inputs[Object.keys(errors)[0]]?.focus(); return; }
  status.textContent = '';
  setBusy(true);
  try {
    if (!prepared) {
      const random = crypto.getRandomValues(new Uint32Array(4));
      const id = `${Date.now()}-${[...random].map(n => n.toString(16).padStart(8, '0')).join('')}`;
      prepared = await packageFeedback(window.JSZip, values, files, settings.limits, id, new Date().toISOString());
    }
    await uploadFeedback(endpoint, prepared);
    submitted = true;
  } catch {
    submitted = false;
  } finally { setBusy(false); }
  if (submitted && type !== 'journal') {
    prepared = null;
    delete drafts[type];
    inputs.title.value = '';
    inputs.details.value = '';
    logs.value = '';
    renderFiles();
  }
  showResult(submitted);
});

// Only ask the game for the installed pack when the Bug tab is used.
function updateVersionField() {
  if (!version) return;
  const bug = type === 'bug';
  version.closest('.field').hidden = !bug;
  version.closest('.form-grid').classList.toggle('with-pack-version', bug);
  if (!bug || packRequested || query.get('in_game') !== '1' || typeof window.niijimaServerStatus !== 'function') return;
  packRequested = true;
  let edited = false;
  const markEdited = () => { edited = true; };
  version.addEventListener('input', markEdited, { once: true });
  version.addEventListener('compositionstart', markEdited, { once: true });
  form.addEventListener('submit', markEdited, { once: true });
  const deadline = performance.now() + 1000;
  try {
    window.niijimaServerStatus({ request: 'feedbackPack', onSuccess: json => {
      if (performance.now() > deadline || busy || prepared) return;
      try {
        const data = JSON.parse(json);
        const id = data?.['pack-id'];
        if (typeof id === 'string' && /^[1-9]\d{0,19}$/.test(id)) {
          pack['pack-id'] = id;
          if (typeof data.channel === 'string' && /^[\w-]{1,64}$/.test(data.channel)) pack.channel = data.channel;
        }
        const value = data?.displayVersion;
        if (edited || version.value || typeof value !== 'string' || !/^v\d[\w.+-]{0,62}$/.test(value)) return;
        version.value = value;
        version.readOnly = true;
      } catch { /* Leave manual input available. */ }
    }, onFailure: () => {} });
  } catch { /* Older clients do not implement feedbackPack. */ }
}

// Feedback and journal reuse one input but keep separate, editable drafts.
function setupNamePrefill(input, refreshWarning) {
  if (new URLSearchParams(location.search).get('in_game') !== '1' ||
      typeof window.niijimaServerStatus !== 'function' || input.dataset.namePrefill) return;
  input.dataset.namePrefill = '1';
  const edited = new Set();
  const markEdited = () => edited.add(input.autocomplete);
  input.addEventListener('input', markEdited);
  input.addEventListener('compositionstart', markEdited);
  input.form.addEventListener('submit', markEdited);
  let name = '';
  function fill() {
    if (!name || input.value || edited.has(input.autocomplete) || input.matches(':disabled')) return;
    input.value = name;
    refreshWarning();
  }
  const deadline = performance.now() + 1000;
  try {
    window.niijimaServerStatus({ request: 'playerName', onSuccess: json => {
      if (performance.now() > deadline) return;
      try {
        const value = JSON.parse(json)?.name;
        if (typeof value !== 'string' || !value.trim() || value.length > input.maxLength) return;
        name = value;
        fill();
      } catch { /* Invalid response: keep manual entry. */ }
    }, onFailure: () => {} });
  } catch { /* Older or unavailable client bridge. */ }
  return fill;
}

let prefillName;
const requestedTab = query.get('tab');
const initialTab = tabs.findIndex(tab => tab.dataset.kind === requestedTab);
if (initialTab > 0) selectTab(initialTab);
else updateVersionField();
prefillName = setupNamePrefill(inputs.playerId, updateIdWarning);
// Only retry the configuration GET. A lost POST receipt does not mean that the upload failed.
async function loadSettings(delay = 1000) {
  try {
    const response = await fetch(configURL, { cache: 'no-store', signal: AbortSignal.timeout(8000) });
    if (!response.ok) throw new Error('Site configuration unavailable');
    const config = await response.json();
    if (!config.messages || ![config.limits?.maxAttachmentBytes, config.limits?.maxArchiveBytes].every(n => Number.isSafeInteger(n) && n > 0)) throw new Error('Invalid site configuration');
    settings = config;
    updateEndpoint();
    logs.disabled = false;
  } catch {
    endpoint = null;
    submit.disabled = true;
    availability.textContent = message('unavailable');
    let timer;
    const retry = () => {
      if (!navigator.onLine) return;
      clearTimeout(timer);
      window.removeEventListener('online', retry);
      loadSettings(Math.min(delay * 2, 30000));
    };
    window.addEventListener('online', retry);
    if (navigator.onLine) timer = setTimeout(retry, delay);
  }
  resizeParent();
}
loadSettings();
