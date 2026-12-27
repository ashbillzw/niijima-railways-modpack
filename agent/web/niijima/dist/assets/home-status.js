const segmentPoints = [
  '7,2 41,2 45,6 41,10 7,10 3,6',
  '42,12 47,7 47,33 42,38 38,34 38,16',
  '42,42 47,38 47,65 42,70 38,65 38,46',
  '7,68 41,68 45,72 41,76 7,76 3,72',
  '6,42 10,46 10,65 6,70 1,65 1,38',
  '6,12 10,16 10,34 6,38 1,33 1,7',
  '7,35 41,35 45,39 41,43 7,43 3,39'
];
const digitSegments = ['abcdef', 'bc', 'abdeg', 'abcdg', 'bcfg', 'acdfg', 'acdefg', 'abc', 'abcdefg', 'abcdfg'];
const freshness = 15_000;
const stopThreshold = 15 * 60_000;
const mapGrace = 11_000;
const servers = new Map((document.getElementById('map') ? ['create-cn', 'train-cn'] : ['create-cn']).map(id => [id, { data: null, missingSince: null }]));
const mapButtons = [...document.querySelectorAll('[data-map]')];
const railKey = document.getElementById('live-rail-key');
const railPicker = document.querySelector('.live-rail-picker');
const mainRail = railPicker?.querySelector('[data-server="create-cn"]');
let railSource = mainRail;
const pageQuery = new URLSearchParams(location.search);
const mapKey = pageQuery.get('tab');
let mapDate = mapKey === 'rail-network' && pageQuery.get('mapdate');
const frame = document.getElementById('map');
if (frame && pageQuery.get('in_game') === '1')
  frame.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-pointer-lock');
const message = document.querySelector('.map-outage');
const sign = document.querySelector('.room-signals');
const needle = document.querySelector('#needle path');
const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
const needleTravelMs = 6000;
const needleSteps = [];
let needleTarget = null;
let needleFrame = 0;
const pilot = document.getElementById('mspt-pilot');
const mapErrors = new Map();
const frameErrors = new Map();
const mapFailures = new Map();
const pendingChecks = new Map();
let navigatedAt = 0;
let selected = mapButtons.find(button => button.matches('.console-key[aria-pressed="true"]'));

// A retry can coincide with the regular poll. Share the request and its result.
function checkOnce(key, check) {
  if (!pendingChecks.has(key))
    pendingChecks.set(key, check().finally(() => pendingChecks.delete(key)));
  return pendingChecks.get(key);
}

async function retryMap(button, since) {
  if (document.hidden || mapFailures.get(button) !== since) return;
  const id = button.dataset.server;
  const server = servers.get(id);
  if (interrupted(server, performance.now()) !== null)
    await checkOnce(server, () => readSnapshot(id, server));
  if (document.hidden || interrupted(server, performance.now()) !== null) return;
  if (button === selected && frameErrors.has(button) && frame.getAttribute('src') === button.dataset.map) {
    navigatedAt = performance.now();
    frame.src = button.dataset.map;
  }
  await checkOnce(button, () => probeMap(button));
  renderStatus();
}

function confirmed(button, now) {
  return mapFailures.has(button) && now - mapFailures.get(button) >= mapGrace;
}

function updateFrame(now) {
  const live = !!selected.dataset.server;
  const url = selected.dataset.map;
  const canLoad = !live || (mapErrors.get(selected) === null && interrupted(servers.get(selected.dataset.server), now) === null);
  // Keep only this map's last good view. Never retain a previous tab or server.
  if (!canLoad && !confirmed(selected, now) && frame.getAttribute('src') === url && frame.classList.contains('ready')) return;
  let src = canLoad ? url : 'about:blank';
  if (canLoad && url.startsWith('/v3/')) src += '?embed=1';
  if (mapDate && selected.dataset.mapKey === 'rail-network') src += (src.includes('?') ? '&' : '?') + 'mapdate=' + encodeURIComponent(mapDate);
  if (canLoad && pageQuery.get('in_game') === '1') src += (src.includes('?') ? '&' : '?') + 'in_game=1';
  if (frame.getAttribute('src') !== src || (canLoad && frameErrors.has(selected) && now - navigatedAt >= 15_000)) {
    navigatedAt = now;
    frame.classList.remove('ready');
    frame.src = src;
    return;
  }
  if (!canLoad) return;
  const doc = frame.contentDocument;
  const here = doc?.location.pathname === url;
  const blue = url.startsWith('/bluemap/');
  const failed = here && (doc.getElementById('bm-app-err') || /502 Bad Gateway/i.test(doc.title));
  const ready = here && !failed && (!live || (blue ? doc.querySelector('#map-container canvas') :
    doc.querySelector('script[src*="create-track-map.js"]')));
  frame.classList.toggle('ready', !!ready);
  if (ready) frameErrors.delete(selected);
  else if (live && (failed || now - navigatedAt >= 15_000) && !frameErrors.has(selected)) frameErrors.set(selected, now);
}

function interrupted(server, now) {
  if (!server) return null;
  const { data, missingSince } = server;
  if (!data) return missingSince;
  return !data.running || now - server.sampledLocallyAt > freshness ? server.sampledLocallyAt : null;
}

function digits(id, number) {
  const svg = document.getElementById(id);
  const text = number === null ? '' : String(number);
  if (svg.dataset.value === text) return;
  svg.dataset.value = text;
  const value = text.padStart(6);
  svg.setAttribute('viewBox', '0 0 ' + value.length * 56 + ' 80');
  svg.setAttribute('aria-label', text);
  svg.innerHTML = Array.from(value, (digit, i) =>
    '<g transform="translate(' + (i * 56 + 3) + ' 1)">' + segmentPoints.map((points, j) =>
      '<polygon class="' + (digit !== ' ' && digitSegments[Number(digit)].includes('abcdefg'[j]) ? 'lit' : 'unlit') + '" points="' + points + '"/>'
    ).join('') + '</g>'
  ).join('');
}

function drawNeedle() {
  const now = performance.now();
  let value = needleTarget ?? 0;
  while (needleSteps.length && now - needleSteps[0].start >= needleTravelMs) needleSteps.shift();
  // Overlap step responses. Each starts and ends at zero velocity.
  for (const { start, change } of needleSteps) {
    const t = (now - start) / needleTravelMs;
    value -= change * (1 - t) ** 4 * (1 + 4 * t);
  }
  needle.setAttribute('transform', 'rotate(' + (value - 50) + ' 158 218)');
  pilot.classList.toggle('lit', needleTarget !== null && value > 50);
  needleFrame = needleSteps.length ? requestAnimationFrame(drawNeedle) : 0;
}

function updateNeedle(mspt) {
  const target = mspt === null ? null : Math.min(135, mspt);
  if (target === needleTarget && !(reducedMotion.matches && needleFrame)) return;
  if (needleTarget === null || reducedMotion.matches) {
    cancelAnimationFrame(needleFrame);
    needleSteps.length = 0;
    needleFrame = 0;
  } else {
    needleSteps.push({ start: performance.now(), change: (target ?? 0) - needleTarget });
  }
  needleTarget = target;
  if (target === null) pilot.classList.remove('lit');
  if (!needleFrame) drawNeedle();
}

function renderStatus() {
  if (document.hidden || resuming) return;
  const now = performance.now();
  const main = servers.get('create-cn');
  const since = interrupted(main, now);
  sign.dataset.active = since !== null ? (now - since > stopThreshold ? 'down' : 'restart') : main.data ? 'up' : '';
  if (!frame) return;
  const mspt = main.data && since === null ? main.data.mspt : null;
  updateNeedle(mspt);

  const both = [...servers.values()];
  digits('online-players', both.every(s => s.data || s.missingSince !== null)
    ? both.reduce((sum, s) => sum + (interrupted(s, now) === null ? s.data.onlinePlayers : 0), 0) : null);
  digits('total-logins', both.every(s => s.data) ? both.reduce((sum, s) => sum + s.data.totalLogins, 0) : null);

  if (selected) updateFrame(now);
  let selectedSince = null;
  const retry = [];
  for (const button of mapButtons) {
    const serverSince = interrupted(servers.get(button.dataset.server), now);
    const times = [serverSince, mapErrors.get(button), frameErrors.get(button)].filter(t => t != null);
    const start = times.length ? Math.min(...times) : null;
    // A stale sample may be much older than the moment we first noticed it.
    if (start === null) {
      mapFailures.delete(button);
    } else if (!mapFailures.has(button)) {
      mapFailures.set(button, now);
      retry.push(button);
    }
    button.classList.toggle('unavailable', confirmed(button, now));
    if (button === selected) selectedSince = start;
  }
  if (retry.length) {
    setTimeout(() => retry.forEach(button => retryMap(button, now)), 1000);
    setTimeout(renderStatus, mapGrace);
  }
  if (railKey) railKey.classList.toggle('unavailable', railSource.classList.contains('unavailable'));
  const outage = confirmed(selected, now);
  const loading = !!selected?.dataset.server && !outage && (selectedSince !== null || !frame.classList.contains('ready'));
  message.hidden = !loading && !outage;
  message.classList.toggle('loading', loading);
  if (loading) {
    message.children[0].textContent = '加载中';
  } else if (outage) {
    const elapsed = Math.max(0, now - selectedSince);
    const long = elapsed > stopThreshold;
    message.children[0].textContent = long ? '服务器已停服' : '服务器重启中';
    message.children[1].textContent = '已停止 ' + (long ? Math.floor(elapsed / 60_000) + ' 分钟' : Math.floor(elapsed / 1000) + ' 秒');
  }
}

function selectMap(button) {
  if (selected?.dataset.mapKey === 'rail-network' && selected !== button) mapDate = null;
  if (selected !== button) {
    frameErrors.delete(selected);
    // Recheck a background failure before showing it on a newly opened map.
    mapFailures.delete(button);
  }
  selected = button;
  const liveRail = railPicker?.contains(button) ?? false;
  if (railKey) {
    railSource = liveRail ? button : mainRail;
    railPicker.querySelector('summary').textContent = railSource.textContent;
    railKey.setAttribute('aria-pressed', String(liveRail));
    railPicker.hidden = !liveRail;
    railPicker.open = false;
  }
  for (const item of mapButtons) {
    const active = railPicker?.contains(item) ? item === railSource : item === button;
    item.setAttribute('aria-pressed', String(active));
  }
  if (button) frame.title = liveRail ? button.textContent.trim() + '轨道实况' : button.textContent.trim();
  else {
    frame.classList.remove('ready');
    frame.src = 'about:blank';
  }
  renderStatus();
}
frame?.addEventListener('leave-map', () => selectMap(null));
railKey?.addEventListener('click', () => selectMap(railSource));
railPicker?.addEventListener('keydown', event => {
  if (event.key === 'Escape') {
    railPicker.open = false;
    railPicker.querySelector('summary').focus();
  }
});
for (const button of mapButtons) button.addEventListener('click', () => {
  if (button === selected && button.dataset.mapKey === 'journal')
    frame.contentDocument?.dispatchEvent(new Event('journal:open'));
  selectMap(button);
});
const mapBodyObserver = new MutationObserver(() => renderStatus());
frame?.addEventListener('load', () => {
  // Browsing back can restore the iframe's previous map independently of its src attribute.
  let path;
  mapBodyObserver.disconnect();
  try { path = frame.contentWindow.location.pathname; } catch { renderStatus(); return; }
  const button = mapButtons.find(item => item.dataset.map === path);
  if (button?.dataset.mapKey === 'journal' && pageQuery.get('in_game') === '1') {
    frame.contentDocument.addEventListener('click', event => {
      if (event.defaultPrevented) return; // Issue tabs already scrolled inside the monitor.
      const link = event.target.closest('a[href]');
      if (!link || link.origin !== location.origin || !link.pathname.startsWith('/v3/')) return;
      event.preventDefault();
      if (link.hash && link.pathname === path && link.search === frame.contentWindow.location.search) return;
      const destination = new URL(link.href);
      destination.searchParams.set('in_game', '1');
      location.assign(destination);
    });
  }
  if (button && button !== selected && frame.classList.contains('ready')) selectMap(button);
  if (button && path.startsWith('/bluemap/') && frame.contentDocument?.body)
    mapBodyObserver.observe(frame.contentDocument.body, { childList: true });
  renderStatus();
});

const request = url => fetch(url, { cache: 'no-store', signal: AbortSignal.timeout(4000) });
// Selection cards use the same samples as the dashboard, independently of map probes.
const menuPage = frame && document.documentElement.classList.contains('in-game');
let noticeRev = -1, accessTimer;
if (menuPage) window.niijimaMenuAccess = id => servers.get(id)?.access;

function updateAccess() {
  const now = performance.now();
  let next = Infinity;
  for (const server of servers.values()) {
    const { data, notice, sampledLocallyAt } = server;
    if (notice && notice.until > now) {
      server.access = { mode: 'stop', reason: notice.reason };
      next = Math.min(next, notice.until);
      continue;
    }
    if (server.access?.mode === 'stop') {
      server.notice = null;
      server.reopened = now;
      server.checked = false;
    }
    if (data?.running && data.whitelistEnabled === true && sampledLocallyAt > (server.reopened ?? -Infinity)
        && sampledLocallyAt + freshness > now) {
      const reason = typeof data.whitelistReason === 'string' ? data.whitelistReason.trim() : '';
      server.access = { mode: 'limited', reason };
      next = Math.min(next, sampledLocallyAt + freshness);
    } else server.access = server.checked ? { mode: 'normal' } : null;
  }
  clearTimeout(accessTimer);
  if (Number.isFinite(next)) accessTimer = setTimeout(updateAccess, Math.min(2_147_483_647, Math.ceil(next - now)));
  window.dispatchEvent(new Event('niijima:access'));
}

async function readMaintenance() {
  const sent = performance.now();
  try {
    const response = await request('/v3/status/maintenance.json');
    if (!response.ok) return;
    const { rev, servers: entries } = await response.json();
    if (!Number.isSafeInteger(rev) || rev <= noticeRev || !entries || typeof entries !== 'object' || Array.isArray(entries)) return;
    // Account for time spent in flight. A slow response must not revive a notice.
    const remote = Date.parse(response.headers.get('Date'));
    const offset = Number.isFinite(remote) ? sent - remote : performance.now() - Date.now();
    for (const [id, server] of servers) {
      const item = entries[id];
      if (item === undefined) server.notice = null;
      else if (Number.isSafeInteger(item?.until) && typeof item.reason === 'string' && item.reason.trim())
        server.notice = { until: item.until + offset, reason: item.reason.trim() };
    }
    noticeRev = rev;
    updateAccess();
  } catch { /* A failed refresh cannot cancel an unexpired notice. */ }
}

async function readSnapshot(id, server) {
  const sent = performance.now();
  try {
    const response = await request('/v3/status/' + id + '.json');
    if (!response.ok) throw Error();
    const data = await response.json();
    if (!(Number.isSafeInteger(data.sampledAt) && data.sampledAt > 0 && typeof data.running === 'boolean'
      && Number.isFinite(data.mspt) && data.mspt >= 0 && [data.onlinePlayers, data.totalLogins].every(n => Number.isSafeInteger(n) && n >= 0))) throw Error();
    // HTTP Date and sampledAt share the server clock; the player's clock need not.
    const received = performance.now();
    let serverNow = Date.parse(response.headers.get('Date'));
    if (menuPage) {
      if (!Number.isFinite(serverNow)) serverNow = Date.now();
      if (data.sampledAt > serverNow + 1000 || data.sampledAt <= (server.data?.sampledAt ?? 0)) return;
    }
    if (Number.isFinite(serverNow)) {
      server.sampledLocallyAt = (menuPage ? sent : received) - Math.max(0, serverNow + 1000 - data.sampledAt);
    } else if (!server.data) {
      server.sampledLocallyAt = received;
    } else if (data.sampledAt !== server.data.sampledAt) {
      server.sampledLocallyAt = Math.min(received, server.sampledLocallyAt + Math.max(0, data.sampledAt - server.data.sampledAt));
    }
    server.data = data;
    server.missingSince = null;
  } catch {
    server.missingSince ??= performance.now();
  } finally {
    if (menuPage) {
      server.checked = true;
      updateAccess();
    }
  }
}

async function probeMap(button) {
  if (interrupted(servers.get(button.dataset.server), performance.now()) !== null) return;
  try {
    const response = await request(button.dataset.map);
    const marker = button.dataset.map.startsWith('/bluemap/') ? '<title>BlueMap</title>' : 'create-track-map.js';
    if (!response.ok || !(await response.text()).includes(marker)) throw Error();
    mapErrors.set(button, null);
  } catch {
    if (mapErrors.get(button) == null) mapErrors.set(button, performance.now());
  }
}

let pollTimer, polling = false, resuming = false;
async function poll() {
  clearTimeout(pollTimer);
  if (document.hidden || polling) return;
  polling = true;
  const start = performance.now();
  if (menuPage) readMaintenance();
  await Promise.all([...servers].map(([id, server]) => checkOnce(server, () => readSnapshot(id, server))));
  resuming = false;
  renderStatus();
  await Promise.all(mapButtons.filter(button => button.dataset.server).map(async button => {
    await checkOnce(button, () => probeMap(button));
    if (button === selected) renderStatus();
  }));
  renderStatus();
  polling = false;
  if (!document.hidden) pollTimer = setTimeout(poll, Math.max(0, 5000 - (performance.now() - start)));
}
if (frame || (sign && sign.getClientRects().length)) {
  const initialMap = frame && mapButtons.find(button => button.dataset.mapKey === mapKey);
  if (initialMap) selectMap(initialMap);
  else renderStatus();
  document.addEventListener('visibilitychange', () => {
    clearTimeout(pollTimer);
    if (document.hidden) mapFailures.clear();
    else { resuming = true; poll(); }
  });
  poll();
  setInterval(renderStatus, 1000);
}
