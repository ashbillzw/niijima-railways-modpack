(() => {
  const {scenes, layers, keys, mouse} = NiijimaKeys;
  const lang = (new URLSearchParams(location.search).get('lang') || document.documentElement.lang).split('-')[0];
  const ix = ['en', 'ja'].indexOf(lang);
  const t = (name, dict = KeyText) => dict[name]?.[ix] ?? name;
  const label = key => t(NiijimaKeys.label(key));
  function chord(key, layer) {
    const name = NiijimaKeys.chord(key, '普通').replace(/^[左右] /, side => t(side));
    return (layer === '普通' ? '' : layer + ' + ') + t(name);
  }

  function bindings(scene, layer) {
    const map = NiijimaKeys.bindings(scene, layer);
    for (const [id, actions] of map) {
      const driving = scene === 'driver' && layer === '普通' && ['W','A','S','D','Space'].includes(id);
      for (const row of actions) {
        row[0] = t(row[0], KeyHints);
        row[1] = (driving ? t('驾驶时') : '') + t(row[1]);
        row[2] = t(row[2]);
      }
    }
    return map;
  }
  const byId = id => document.getElementById(id);
  if (ix >= 0) {
    document.documentElement.lang = lang;
    document.title = document.title.replace('默认键位', t('默认键位'));
    document.querySelector('.controls h1 span').textContent = t('默认键位');
    document.querySelector('.controls label').textContent = t('场景');
  }
  const printBoard = makeBoard();
  const scene = byId('scene');
  const caps = new Map();
  const banks = ['main-keys', 'nav-keys', 'num-keys'].map(byId);
  const tabs = new Map();
  let active, current, pinned, shown, hoverTimer;

  function add(parent, tag, text) {
    const el = document.createElement(tag);
    if (text) el.textContent = text;
    parent.append(el);
    return el;
  }

  for (const [id, [title]] of Object.entries(scenes)) {
    // The driver's bindings include all passenger actions.
    if (id !== 'car') add(scene, 'option', t(id === 'driver' ? '汽车' : title)).value = id;
  }
  for (const layer of layers) {
    const tab = add(byId('layers'), 'button', t(layer));
    tab.onclick = () => render(scene.value, layer, pinned);
    tabs.set(layer, tab);
  }
  scene.onchange = () => render(scene.value, active);

  for (const {id, bank, x, y, width, height} of keys) {
    const cap = add(banks[bank], 'button');
    cap.className = 'cap';
    cap.style.gridArea = y + ' / ' + (x + 1) + ' / span ' + height + ' / span ' + width;
    if (id === 'F' || id === 'J') cap.classList.add('homing');
    caps.set(id, cap);
  }
  for (const id of mouse) caps.set(id, byId(id));
  for (const [id, cap] of caps) {
    const name = add(cap, 'b', label(id));
    if (label(id).length >= 4) name.className = 'long';
    add(cap, 'span');
    // Recheck on movement if the key became enabled under a stationary pointer.
    cap.onpointerenter = cap.onpointermove = event => {
      if (!pinned && !cap.disabled && event.pointerType !== 'touch') show(id);
    };
    cap.onpointerleave = () => {
      if (pinned) return;
      clearTimeout(hoverTimer);
      hoverTimer = setTimeout(() => show(null), 95);
    };
    cap.onfocus = () => {
      if (!pinned && cap.matches(':focus-visible')) show(id);
    };
    cap.onblur = () => {
      if (!pinned && shown === id) show(null);
    };
    cap.onclick = () => pin(id);
  }

  const roller = document.querySelector('.roller');
  roller.addEventListener('wheel', event => {
    if (pinned || event.ctrlKey || !event.deltaY || !current.has('Wheel')) return;
    event.preventDefault();
    show('Wheel');
  }, { passive: false });
  roller.onmousedown = event => {
    if (event.button !== 1 || !current.has('Middle')) return;
    event.preventDefault();
    pin('Middle');
  };
  roller.onauxclick = event => {
    if (event.button === 1) event.preventDefault();
  };

  document.addEventListener('click', event => {
    if (event.target.closest('button, a, select, label, summary, .readout, .v3-chrome')) return;
    if (shown || pinned) pin(null);
  });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && (shown || pinned) && event.target !== scene) pin(null);
  });

  function show(id) {
    clearTimeout(hoverTimer);
    if (id && !current.has(id)) return;
    if (shown === id) return;
    if (shown) caps.get(shown).classList.remove('preview');
    shown = id;
    if (id && !pinned) caps.get(id).classList.add('preview');
    const actions = current.get(id) || [];
    const title = id ? chord(id, active) : '';
    printBoard(title, actions);
  }

  function pin(id) {
    if (id && !current.has(id)) return;
    if (pinned) caps.get(pinned).setAttribute('aria-pressed', 'false');
    pinned = id;
    if (id) {
      caps.get(id).classList.remove('preview');
      caps.get(id).setAttribute('aria-pressed', 'true');
    }
    show(id);
    const hash = [scene.value, active, id].filter(Boolean).map(encodeURIComponent).join('/');
    if (location.hash !== '#' + hash) history.replaceState(null, '', '#' + hash);
    if (!id) return;
    const cap = caps.get(id);
    const strip = byId('main-keys').parentElement;
    if (strip.contains(cap) && strip.scrollWidth > strip.clientWidth) {
      const left = cap.offsetParent.offsetLeft + cap.offsetLeft;
      if (left < strip.scrollLeft || left + cap.offsetWidth > strip.scrollLeft + strip.clientWidth) {
        strip.scrollLeft = left + cap.offsetWidth / 2 - strip.clientWidth / 2;
      }
    }
  }

  function render(id, layer, preferred) {
    shown = undefined;
    scene.value = id;
    active = layer;
    current = bindings(id, layer);
    for (const [name, tab] of tabs) tab.setAttribute('aria-pressed', name === layer);
    for (const [key, cap] of caps) {
      const actions = current.get(key) || [];
      cap.disabled = !actions.length;
      cap.setAttribute('aria-pressed', 'false');
      cap.classList.remove('preview');
      cap.classList.toggle('held', label(key) === layer);
      cap.lastElementChild.textContent = actions[0]?.[0] || '';
      cap.setAttribute('aria-label', [chord(key, layer), ...actions.map(row => row[1])].join(' · '));
    }
    pin(current.has(preferred) ? preferred : null);
  }

  function restore() {
    let parts = [];
    try { parts = location.hash.slice(1).split('/').map(decodeURIComponent); } catch {}
    const id = Object.hasOwn(scenes, parts[0]) ? parts[0] : 'play';
    const layer = layers.includes(parts[1]) ? parts[1] : '普通';
    render(id === 'car' ? 'driver' : id, layer, parts[2]);
  }
  function makeBoard() {
    // Reuse short, existing legends for the faces passing through the window.
    const reel = {keycard: [], message: [], source: []};
    for (const [key, rows] of bindings('play', '普通')) {
      const [, detail, source] = rows[0];
      const name = chord(key, '普通');
      if (name.length <= 3) reel.keycard.push(name);
      if (detail.length <= 12) reel.message.push(detail);
      if (source.length <= 15 && !reel.source.includes(source)) reel.source.push(source);
    }
    const key = document.getElementById('chord');
    const lines = document.getElementById('actions');
    const reduced = matchMedia('(prefers-reduced-motion: reduce)');
    let last = new Map();

    function print(chord, actions) {
      const now = new Map();
      function plate(parent, role, address, value, delay) {
        const el = document.createElement('span');
        el.className = 'plate ' + role;
        el.textContent = value;
        parent.append(el);
        now.set(address, value);
        const before = last.get(address) ?? '';
        if (!chord || reduced.matches || !last.size || before === value) return;
        // Old lower half stays in place until the new lower half lands.
        const stack = document.createElement('i');
        stack.className = 'turn';
        stack.setAttribute('aria-hidden', 'true');
        function leaf(face, ink, start) {
          const part = document.createElement('i');
          part.className = face;
          part.dataset.ink = ink;
          part.style.setProperty('--lag', start + 'ms');
          // Top faces uncover the next card, lower faces cover the previous one.
          if (face === 'fall') stack.prepend(part);
          else stack.append(part);
        }
        const count = 2 + Math.floor(Math.random() * 3);
        const pool = reel[role].filter(x => x && x !== value && x !== before);
        const offset = Math.floor(Math.random() * pool.length);
        const start = Math.min(18, delay / 5);
        let ink = before;
        leaf('bottom', ink, 0);
        for (let n = 0; n < count; n++) {
          const at = start + n * 92;
          leaf('fall', ink, at);
          ink = !pool.length || n === count - 1 ? value : pool[(offset + n) % pool.length];
          leaf('land', ink, at);
        }
        stack.lastChild.onanimationend = () => stack.remove();
        el.append(stack);
      }
      key.replaceChildren();
      lines.replaceChildren();
      plate(key, 'keycard', 'key', chord, 0);
      const rows = actions.length ? actions : [['','','']];
      rows.forEach(([, detail, source], n) => {
        const row = document.createElement('p');
        lines.append(row);
        plate(row, 'message', 'm'+n, detail, 30 + n*18);
        if (source || !chord) plate(row, 'source', 's'+n, source, 70 + n*18);
      });
      last = now;
    }
    return print;
  }

  window.addEventListener('hashchange', restore);
  restore();
})();
