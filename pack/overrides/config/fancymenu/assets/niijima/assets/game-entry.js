(function(){
if (!document.documentElement.classList.contains('in-game')) return;
document.documentElement.classList.add('game-home');
const screen = document.querySelector('.screen');
const container = document.createElement('div');
container.className = 'in-screen';
container.innerHTML = '<div id="screen-slot"></div>';
screen.append(container);
const endpoints = [
  {id:'mc1',carrier:'电信节点',server:'主服'}, {id:'mc5',carrier:'联通节点',server:'主服'},
  {id:'mc2',carrier:'电信节点',server:'测试服'}, {id:'mc6',carrier:'联通节点',server:'测试服'}
];
const panel = container.querySelector('#screen-slot');
const mapImage = new URL('game-entry-map.jpg', document.currentScript.src).href;
const messages = {
  zh: ['连接中', '未能连接', '退出游戏', '确认退出游戏'],
  en: ['Connecting', 'Cannot connect', 'Quit game', 'Confirm quit'],
  ja: ['接続中', '接続できません', 'ゲームを終了', '終了を確認']
};
const [connecting, failed, exitLabel, quitLabel] = messages[document.documentElement.lang.split('-')[0]] || messages.zh;
const rooms = { 主服:{id:'create-cn'}, 测试服:{id:'train-cn'} };
const readings = {};
let choices = {}, portrait, renderTimer, scrollFrame;
const playerLifetime = 15_000;
let probeTimeout = 5000, sampleLifetime = 6000;

function cardArtwork(server, position) {
  const test = server === '测试服';
  const rows = endpoints.filter(e => e.server === server).map((e, i) => `
    <g class="route" data-node="${e.id}" role="button" aria-label="${e.id} ${e.carrier}" tabindex="0" transform="translate(0 ${155 + i * 38})">
      <rect width="350" height="38" fill="transparent"/>
      <path d="M0 0h350" stroke="currentColor" opacity=".45"/>
      <circle cx="9" cy="19" r="4.2" stroke="currentColor" fill="none"/>
      <text x="30" y="26" font-size="20" font-weight="650">${e.id}</text>
      <text x="86" y="25" font-size="14">${e.carrier}</text>
      <text class="reading" x="350" y="26" font-size="20" text-anchor="end"></text>
      <svg x="155" width="195" height="38" overflow="hidden" pointer-events="none">
        <text class="reason" y="26" font-size="17" font-weight="600"></text>
      </svg>
    </g>`).join('');
  return `<g class="server-half" data-server="${server}" transform="translate(${position}) scale(${portrait ? .88 : 1})">
    <g transform="translate(12 0) skewX(-9)" font-size="84" font-weight="900" letter-spacing="-3">
      <text x="4" y="96" fill="#fff6dc" aria-hidden="true">${server}</text>
      <text y="91" stroke="currentColor" stroke-width="1.1" paint-order="stroke fill">${server}</text>
    </g>
    <svg y="113" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round">
      <path stroke-linejoin="round" d="M12 8a3 3 0 1 1-6 0 3 3 0 0 1 6 0M2 20v-2a7 7 0 0 1 14 0v2M15 5a3 3 0 0 1 0 6m3 3a6 6 0 0 1 4 6"/>
    </svg>
    <svg x="30" y="108" width="320" height="30"><text class="players" y="22" font-size="14"></text></svg>
    ${rows}
    <g class="automatic" role="button" tabindex="0" transform="translate(0 248)" fill="${test ? '#fff6dc' : '#102f27'}">
      <path d="M24 0H350L326 70H0z" fill="${test ? '#102f27' : '#fff6dc'}"/>
      <path d="M31 8h298" stroke="currentColor" opacity=".4" color="${test ? '#fff6dc' : '#102f27'}"/>
      <text x="30" y="46" font-size="30" font-weight="750"></text>
      <path d="M290 35h24m-7-7 7 7-7 7" fill="none" stroke="${test ? '#fff6dc' : '#102f27'}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
    </g>
  </g>`;
}

// Both viewports use a pre-blurred crop of the map so the glass needs no live filter.
function glassPanel(id, outline, colors, opacity) {
  return `<defs>
      <path id="entry-${id}" d="${outline}"/>
      <clipPath id="clip-${id}"><use href="#entry-${id}"/></clipPath>
      <linearGradient id="glass-${id}" x2=".8" y2="1">
        <stop stop-color="${colors[0]}" stop-opacity="${opacity[0]}"/>
        <stop offset=".38" stop-color="${colors[1]}" stop-opacity="${opacity[1]}"/>
        <stop offset="1" stop-color="${colors[2]}" stop-opacity="${opacity[2]}"/>
      </linearGradient>
    </defs>
    <g clip-path="url(#clip-${id})">
      <use href="#entry-frosted-map"/>
      <use href="#entry-${id}" fill="url(#glass-${id})"/>
      <use href="#entry-${id}" fill="none" stroke="#23352e" stroke-opacity=".18" stroke-width="4"/>
      <use href="#entry-${id}" fill="none" stroke="url(#entry-rim)" stroke-width="1.6"/>
    </g>`;
}

function layout() {
  // Fit whichever approved canvas occupies more of the actual monitor.
  if (!panel.clientWidth || !panel.clientHeight) return;
  const ratio = panel.clientWidth / panel.clientHeight;
  // At 1920 × 1080 the cabinet's inner screen measures 1145 × 814.
  const wideWidth = 1013;
  const nearSquare = ratio < Math.sqrt((740 / 860) * (wideWidth / 720));
  const [w, h] = nearSquare ? [740, 860] : [wideWidth, 720];
  panel.classList.toggle('side-gutters', ratio > w / h);
  if (portrait === nearSquare) return;
  portrait = nearSquare;
  panel.innerHTML = `<svg class="entry-art" viewBox="0 0 ${w} ${h}" fill="currentColor" role="group" aria-label="进入游戏">
    <defs><linearGradient id="entry-tint" x1="0" y1="0" x2="1" y2="1">
      <stop stop-color="#123f2c" stop-opacity=".95"/><stop offset=".5" stop-color="#163d32" stop-opacity=".56"/><stop offset="1" stop-color="#0b2b21" stop-opacity=".98"/>
    </linearGradient></defs>
    <rect width="${w}" height="${h}" rx="12" fill="#3a4537"/><rect x="8" y="8" width="${w-16}" height="${h-16}" rx="6" fill="#18251d"/>
    <image x="15" y="15" width="${w-30}" height="${h-30}" preserveAspectRatio="xMidYMid slice" href="${mapImage}"/>
    <rect x="15" y="15" width="${w-30}" height="${h-30}" fill="url(#entry-tint)"/>
    <svg x="15" y="15" width="${w-30}" height="${h-30}" viewBox="0 0 746 718" preserveAspectRatio="none">
      <defs>
        <image id="entry-frosted-map" width="746" height="718" preserveAspectRatio="none" href="${new URL(portrait ? 'game-entry-glass-tall.jpg' : 'game-entry-glass-wide.jpg', mapImage)}"/>
        <linearGradient id="entry-rim" x2=".8" y2="1">
          <stop stop-color="#fff9e8" stop-opacity=".86"/>
          <stop offset=".54" stop-color="#fff9e8" stop-opacity=".22"/>
          <stop offset="1" stop-color="#f0fff2" stop-opacity=".68"/>
        </linearGradient>
      </defs>
      ${glassPanel('amber', 'M0 0H244C222 23 224 48 251 54C302 65 366 25 410 0H542C475 57 440 89 411 149C386 189 394 219 367 257C349 295 326 328 280 351C236 372 194 379 151 378C85 377 38 400 0 444Z',
        ['#ffe2a4', '#ffad26', '#e7961f'], [.85, .77, .61])}
      ${glassPanel('forest', 'M0 600C73 554 172 578 270 650L220 718H0Z',
        ['#54816f', '#133e33', '#092d25'], [.90, .85, .74])}
      ${glassPanel('lime', 'M746 290C704 326 660 332 595 335C460 335 416 365 378 448C347 512 355 555 317 602C286 642 226 681 170 718H216C273 691 318 695 361 718H746Z',
        ['#f1ffc0', '#d8ee89', '#bdd968'], [.85, .77, .61])}
    </svg>
    <g class="native-single" transform="translate(${w-133} 36)" role="button" tabindex="0">
      <rect width="96" height="30" rx="15" fill="#163a31b0" stroke="#c6d4bb" stroke-opacity=".55"/>
      <text x="48" y="20" text-anchor="middle" font-size="14" fill="#fff6dc">单人游戏</text>
    </g>
    ${cardArtwork('主服', portrait ? '40 80' : '54 86')}
    ${cardArtwork('测试服', portrait ? '405 460' : `${w - 350 - 54} 353`)}
  </svg>`;
  render();
}

function showReading(field, value, pending) {
  if (value == null && pending) {
    if (!field.firstElementChild) field.innerHTML = connecting + '.<tspan class="connecting-dot second">.</tspan><tspan class="connecting-dot third">.</tspan>';
  } else {
    field.textContent = value ?? '—';
  }
}

// Both rows share one timeline. Peeking at a ping only changes visibility.
function scrollReasons(now) {
  scrollFrame = 0;
  if (!active || !gameTab || !skipped || document.hidden) return;
  for (const { motion } of Object.values(rooms)) {
    if (!motion) continue;
    const phase = Math.max(0, now - motion.start) % (2000 + motion.distance / .042);
    const x = -Math.min(motion.distance, Math.max(0, phase - 1000) * .042);
    for (const label of motion.labels) label.setAttribute('x', x);
    if (!scrollFrame) scrollFrame = requestAnimationFrame(scrollReasons);
  }
}

function setReason(room, card, mode, reason) {
  const labels = card.querySelectorAll('.reason');
  for (const label of labels) if (label.textContent !== reason) label.textContent = reason;
  const width = labels[0].parentNode.width.baseVal.value;
  const distance = reason ? labels[0].getComputedTextLength() - width : 0;
  const old = room.motion;
  const same = old && old.reason === reason && old.mode === mode;
  const start = same ? old.start : performance.now();
  room.motion = distance > 0 ? {start, labels, distance, reason, mode} : null;
  for (const label of labels) {
    label.setAttribute('text-anchor', room.motion ? 'start' : 'end');
    if (!room.motion || !same) label.setAttribute('x', room.motion ? 0 : width);
  }
  if (room.motion && !scrollFrame) scrollFrame = requestAnimationFrame(scrollReasons);
}

function acceptReadings(nodes, settings) {
  if (settings) {
    cadence = Math.max(50, Math.min(settings.probeIntervalMs, settings.inactiveTimeoutMs / 2));
    probeTimeout = settings.probeTimeoutMs || 5000;
    sampleLifetime = settings.probeIntervalMs + probeTimeout;
  }
  for (const {id} of endpoints) {
    const sample = nodes?.[id];
    if (!Number.isSafeInteger(sample?.sampledAt) || sample.sampledAt <= (readings[id]?.sampledAt ?? 0)) continue;
    const {ms, players, sampledAt} = sample;
    if (sampledAt <= Date.now()) readings[id] = {
      sampledAt,
      ms: Number.isFinite(ms) && ms >= 0 ? ms : null,
      players: Number.isSafeInteger(players) && players >= 0 ? players : null
    };
  }
}

function currentSample(room, id) {
  const sample = readings[id];
  if (sample && sample.sampledAt > (room.after ?? 0) && Date.now() - sample.sampledAt < sampleLifetime) return sample;
}

function render() {
  clearTimeout(renderTimer);
  const now = performance.now(), visible = active && skipped && gameTab && !document.hidden;
  let next = Infinity;
  for (const card of panel.querySelectorAll('.server-half')) {
    const server = card.dataset.server, room = rooms[server];
    const access = window.niijimaMenuAccess?.(room.id);
    const mode = access?.mode || 'normal', reason = access?.reason || '';
    if (room.mode === 'stop' && mode !== 'stop') {
      room.after = Date.now();
      room.started = null;
    }
    room.mode = mode;
    if (!visible || mode === 'stop') room.started = null;
    else room.started ??= now;
    const elapsed = room.started == null ? 0 : now - room.started;
    const waiting = !local && window.niijimaMenuAccess && !access;
    const hold = waiting && elapsed < 1000;
    if (hold) next = Math.min(next, 1000 - elapsed);
    card.dataset.access = mode;
    let pending = false;
    for (const row of card.querySelectorAll('.route')) {
      const id = row.dataset.node;
      const sample = currentSample(room, id);
      const valid = sample?.ms != null;
      const probing = hold || (!sample && elapsed < probeTimeout) || (!valid && waiting && elapsed < 4000);
      if (sample) next = Math.min(next, sample.sampledAt + sampleLifetime - Date.now());
      if (!sample && elapsed < probeTimeout) next = Math.min(next, probeTimeout - elapsed);
      if (!valid && waiting && elapsed < 4000) next = Math.min(next, 4000 - elapsed);
      // Keep the last count across failed probes, never the latency used for routing.
      if (valid && !hold && sample.players != null &&
          sample.sampledAt > (room.population?.sampledAt ?? 0)) room.population = sample;
      pending ||= probing;
      const value = mode === 'stop' ? '' : probing ? null : valid ? sample.ms + ' ms' : failed;
      const field = row.querySelector('.reading');
      field.setAttribute('font-size', valid ? 20 : 18);
      showReading(field, value, probing);
      row.setAttribute('aria-pressed', String(choices[server] === id));
      row.classList.toggle('has-reason', !!reason);
      const carrier = endpoints.find(e => e.id === id).carrier;
      row.setAttribute('aria-label', [id, carrier, reason, field.textContent].filter(Boolean).join(' '));
    }
    setReason(room, card, mode, reason);
    if (room.population) {
      const remaining = room.population.sampledAt + playerLifetime - Date.now();
      if (remaining > 0) next = Math.min(next, remaining);
      else room.population = null;
    }
    showReading(card.querySelector('.players'), room.population?.players, pending && mode !== 'stop');
    card.querySelector('.automatic text').textContent = choices[server] ? '进入 ' + choices[server] : '自动选择节点';
  }
  if (visible && Number.isFinite(next)) renderTimer = setTimeout(render, Math.max(1, Math.ceil(next)));
}
panel.addEventListener('keydown', event => {
  if ((event.key === 'Enter' || event.key === ' ') && event.target.matches('[role=button]')) {
    event.preventDefault();
    if (!event.repeat) event.target.dispatchEvent(new MouseEvent('click', {bubbles:true}));
  }
});
panel.addEventListener('click', event => {
  const button = event.target.closest('[role=button]');
  if (!button) return;
  if (button.matches('.native-single')) { execute('single'); return; }
  const server = button.closest('[data-server]').dataset.server;
  if (button.matches('.route')) {
    const node = button.dataset.node;
    choices[server] = choices[server] === node ? null : node;
    render(); changed();
  } else {
    const routes = endpoints.filter(e => e.server === server);
    const best = routes.filter(e => currentSample(rooms[server],e.id)?.ms != null)
      .sort((a,b) => readings[a.id].ms - readings[b.id].ms)[0];
    execute(choices[server] || (best || routes[0]).id);
  }
});
const inGameFrame = parent !== window && !document.documentElement.classList.contains('embedded');
const local = document.documentElement.classList.contains('local-home');
const more = document.querySelector('.more-menu');
const multi = document.createElement('button');
multi.className = 'native-multi';
multi.textContent = '多人游戏';
more.querySelector('.more-links').prepend(multi);
const foot = document.createElement('div');
foot.className = 'monitor-foot';
const vent = document.querySelector('.monitor-vent');
vent.before(foot);
foot.append(vent);
const power = document.createElement('button');
power.className = 'game-power';
power.setAttribute('aria-label','进入游戏');
power.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"><path d="M12 2.8v8.6M7.4 6.3a8 8 0 1 0 9.2 0"/></svg>';
foot.append(power);
let gameTab = true, skipped = false, cover, videoFrame, applying = false;
let active = true, ready = false, busy = false, cadence = 1000;
let syncedMore = false;
const post = message => {
  if (parent !== window) parent.postMessage(message, '*');
};
// The shell broadcasts status repeatedly. Only the visible online home checks once.
let checkedPack = false;
function packNumber(key) {
  if (typeof key !== 'string' || !/^[1-9]\d{0,19}$/.test(key)) return 0n;
  const id = BigInt(key);
  return id < 2n ** 64n ? id : 0n;
}
async function checkPack() {
  if (checkedPack || local || !active || !skipped || !gameTab || document.hidden ||
      typeof window.niijimaServerStatus !== 'function') return;
  checkedPack = true;
  try {
    const raw = await new Promise((resolve, reject) => window.niijimaServerStatus({
      request:'homePack', onSuccess:resolve, onFailure:reject
    }));
    const pack = JSON.parse(raw);
    const id = packNumber(pack['pack-id']);
    const {channel, displayVersion} = pack;
    if (!id || typeof channel !== 'string' || !channel || typeof displayVersion !== 'string' ||
        !/^v[0-9][0-9A-Za-z._+-]{0,62}$/.test(displayVersion)) return;
    const response = await fetch('/launcher/packs/latest.json', {cache:'no-cache', signal:AbortSignal.timeout(6000)});
    if (!response.ok) return;
    const {channels} = await response.json();
    if (!channels || !Object.hasOwn(channels, channel)) return;
    const records = channels[channel];
    if (!records || typeof records !== 'object' || Array.isArray(records)) return;
    let newest = id;
    for (const key of Object.keys(records)) {
      const number = packNumber(key);
      if (number > newest) newest = number;
    }
    if (newest === id) return;
    const version = records[newest]?.version;
    if (typeof version !== 'string' || !/^v?[0-9][0-9A-Za-z._+-]{0,62}$/.test(version)) return;
    if (active && skipped && gameTab && !document.hidden) showPackNotice(displayVersion, version.startsWith('v') ? version : 'v' + version);
  } catch {
    // Older clients and offline sessions keep their normal home.
  }
}
function showPackNotice(current, latest) {
  const copy = {
    zh:['当前整合包版本为', '最新版为', '忽略', '关闭'],
    en:['Current modpack version', 'Latest version', 'Ignore', 'Close'],
    ja:['現在のパックバージョン', '最新バージョン', '無視', '閉じる']
  };
  const [installed, available, ignore, close] = copy[document.documentElement.lang.split('-')[0]] || copy.zh;
  const box = document.createElement('dialog');
  box.id = 'pack-notice';
  box.setAttribute('aria-labelledby', 'pack-current');
  box.setAttribute('aria-describedby', 'pack-latest');
  box.innerHTML = `
    <button class="dismiss" aria-label="${close}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 5l14 14M19 5L5 19" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
    <p id="pack-current"><span>${installed}</span> <b></b></p>
    <p id="pack-latest"><span>${available}</span> <b></b></p>
    <div class="notice-actions">
      <button class="ignore">${ignore}</button>
      <button class="exit">${exitLabel}</button>
    </div>`;
  box.querySelector('#pack-current b').textContent = current;
  box.querySelector('#pack-latest b').textContent = latest;
  box.querySelector('.dismiss').onclick = box.querySelector('.ignore').onclick = () => box.close();
  box.querySelector('.exit').onclick = () => {
    box.close();
    if (active && skipped) execute('home-quit');
  };
  box.onkeydown = () => box.classList.add('keys');
  box.onclose = () => box.remove();
  document.body.append(box);
  box.showModal();
}

function selectTab(game) {
  if (game && !gameTab) document.querySelector('#map').dispatchEvent(new Event('leave-map'));
  gameTab = game;
  container.hidden = !game;
  document.querySelector('#map').hidden = game;
  screen.classList.toggle('game-active',game);
  power.setAttribute('aria-pressed',String(game));
  if(game)document.querySelectorAll('.map-switcher .console-key').forEach(b=>b.setAttribute('aria-pressed','false'));
  render();
}
power.onclick = () => selectTab(true);
document.querySelectorAll('.map-switcher .console-key').forEach(b=>b.addEventListener('click',()=>selectTab(false)));
function execute(name) {
  post({type:'niijima:action',name});
}
multi.onclick = () => execute('multi');
const quit = document.createElement('button');
quit.className = 'native-multi native-quit';
quit.textContent = exitLabel;
let quitReady = 0, quitTimeout;
function cancelQuit() {
  if (!quitReady) return;
  clearTimeout(quitTimeout);
  quitReady = 0;
  quit.textContent = exitLabel;
}
quit.onclick = () => {
  if (!active || !skipped || !more.open) return;
  if (!quitReady) {
    quit.textContent = quitLabel;
    quitReady = performance.now() + 450;
    quitTimeout = setTimeout(cancelQuit, 4200);
  } else if (performance.now() >= quitReady) {
    cancelQuit();
    execute('home-quit');
  }
};
quit.addEventListener('pointerleave', e => { if (e.pointerType !== 'touch') cancelQuit(); });
quit.addEventListener('blur', cancelQuit);
window.addEventListener('blur', cancelQuit);
more.addEventListener('toggle', cancelQuit);
document.addEventListener('enter-node',e=>execute(e.detail));
function changed() {
  if(inGameFrame && !applying)post({type:'niijima:selection',choices,more:more.open});
}
more.addEventListener('toggle',()=>{if(more.open!==syncedMore){syncedMore=more.open;changed()}});
function syncOpeningSound() {
  if (!videoFrame) return;
  videoFrame.dataset.silent = String(!active);
  const media = videoFrame.contentDocument?.querySelector('video');
  if (media) media.muted = !active;
}
function skip() {
  const media = videoFrame?.contentDocument?.querySelector('video');
  if (media) {
    media.muted = true;
    media.pause();
  }
  skipped = true;
  document.documentElement.classList.remove('opening-pending');
  cover?.remove();
  cover = null;
  videoFrame = null;
  try { sessionStorage.setItem('niijima-opening-skipped','1'); } catch {}
}
let nativeOpeningActions = false;
function enterHome() {
  skip();
  render();
  if (inGameFrame) post({type:'niijima:skip'});
}
function opening() {
  if(skipped || cover) return;
  cover=document.createElement('div');
  cover.id='game-opening';
  const start = document.createElement('button');
  start.type = 'button';
  start.setAttribute('aria-labelledby', 'opening-start-label');
  start.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;border:0;padding:0;background:transparent;cursor:pointer';
  start.onclick = enterHome;
  cover.append(start);
  if(local){
    const tools = document.querySelector('.opening-tools');
    const change = tools.querySelector('#change-disc');
    change.disabled = false;
    change.setAttribute('aria-disabled', 'true');
    for (const [id, action] of [['settings', 'settings'], ['close', 'quit']]) {
      const button = tools.querySelector('#' + id);
      button.disabled = !nativeOpeningActions;
      button.onclick = () => { if (active) execute(action); };
    }
    tools.hidden = false;
    cover.append(tools);
  } else {
    videoFrame=document.createElement('iframe');
    videoFrame.dataset.silent=String(!active);
    videoFrame.src='/v3/opening.html';
    videoFrame.dataset.openingControls = inGameFrame ? (nativeOpeningActions ? 'native' : 'legacy') : 'web';
    videoFrame.tabIndex=-1;
    cover.append(videoFrame);
  }
  const label = document.createElement('span');
  label.id = 'opening-start-label';
  label.textContent = '单击任意位置开始';
  cover.append(label);
  document.body.append(cover);
  document.documentElement.classList.remove('opening-pending');
}
window.addEventListener('message',e=>{
  if(e.source===document.querySelector('#map').contentWindow && e.origin===location.origin && e.data?.type==='niijima:click'){
    window.niijimaClick?.();
    return;
  }
  if (videoFrame && e.source === videoFrame.contentWindow && e.origin === location.origin && e.data?.type === 'niijima:opening-control') {
    const action = e.data.action;
    if (action === 'ready') {
      videoFrame.style.pointerEvents = 'auto';
      videoFrame.tabIndex = 0;
    } else if (active && action === 'skip') {
      window.niijimaClick?.();
      enterHome();
    } else if (active && nativeOpeningActions && (action === 'settings' || action === 'quit')) {
      execute(action);
    }
    return;
  }
  if(videoFrame && e.source===videoFrame.contentWindow && e.origin===location.origin && e.data==='niijima:opening-ready'){
    if(inGameFrame)post({type:'niijima:playing'});
    return;
  }
  if(!inGameFrame || e.source!==parent || !['null','file://'].includes(e.origin))return;
  const m=e.data;
  if(m?.type!=='niijima:state')return;
  applying=true;
  choices=m.choices;
  syncedMore=Boolean(m.more);
  more.open=syncedMore;
  nativeOpeningActions = m.openingActions === true;
  active=m.active;
  if (m.homeQuit === true && !quit.isConnected) multi.after(quit);
  if (!active || !syncedMore) cancelQuit();
  if(m.skipped)skip();else {opening();syncOpeningSound()}
  acceptReadings(m.readings, m.gameMenu);
  render();
  applying=false;
  if(m.skipped)post({type:'niijima:home-ready'});
  if (m.homeQuit === true) checkPack();
  if(!ready){
    ready=true;
    // Chromium can suspend animation frames until the host reveals this iframe.
    document.fonts.ready.then(()=>post({type:'niijima:ready'}));
  }
});
async function read() {
  if(!active || !skipped || !gameTab || document.hidden || busy)return;
  if(inGameFrame){post({type:'niijima:read'});return}
  if(typeof window.niijimaServerStatus!=='function')return;
  busy=true;
  try{
    const result=await window.readNiijimaStatus();
    if(!result)return;
    acceptReadings(result.nodes, result.gameMenu);
    render();
  }catch{render()}
  finally{busy=false}
}
async function poll(){await read();setTimeout(poll,cadence)}
layout();
new ResizeObserver(layout).observe(panel);
window.addEventListener('niijima:access',render);
document.addEventListener('visibilitychange',render);
document.fonts.ready.then(render);
selectTab(true);
poll();
if(inGameFrame)post({type:'niijima:hello'});
else {
  try{skipped=sessionStorage.getItem('niijima-opening-skipped')==='1'}catch{}
  if(!skipped)opening();
  render();
  read();
}

})();
