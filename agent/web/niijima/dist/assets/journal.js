(() => {
  const reader = document.querySelector('.journal');
  const rail = reader.querySelector('.issue-rail');
  const articles = Array.from(reader.querySelectorAll('.edition'));
  if (!articles.length) return;
  const strip = rail?.querySelector('div');
  const cards = strip ? Array.from(strip.children) : [];
  const covers = articles.map(article => article.querySelector('.cover'));
  const minis = articles.map(article => article.querySelector('.mini-cover'));
  minis.forEach((mini, i) => {
    const bar = covers[i].querySelector('.edition-bar');
    mini.prepend(bar.querySelector('.edition-name').cloneNode(true));
    mini.append(bar.querySelector('.contribute').cloneNode(true));
    mini.removeAttribute('aria-hidden');
    mini.inert = true;
  });
  // 同一段内并排写两张日期图时，保持图幅和位置，按日期切换。
  for (const p of reader.querySelectorAll('.story > p:not(.picture-pair)')) {
    const images = Array.from(p.children);
    if (images.length !== 2 || !images.every(el => el.matches('img') && /^\d{4}\.\d\d\.\d\d$/.test(el.alt))) continue;
    const pair = document.createElement('figure');
    pair.className = 'map-pair';
    const dates = document.createElement('figcaption');
    const expand = document.createElement('button');
    expand.type = 'button';
    const viewer = document.createElement('dialog');
    viewer.className = 'map-zoom';
    const large = new Image();
    const pane = document.createElement('div');
    pane.append(large);
    large.draggable = false;
    let drag;
    large.addEventListener('pointerdown', e => {
      if (e.pointerType !== 'mouse' || e.button !== 0) return;
      large.setPointerCapture(e.pointerId);
      drag = {x: e.clientX + pane.scrollLeft, y: e.clientY + pane.scrollTop};
    });
    large.addEventListener('pointermove', e => {
      if (drag && large.hasPointerCapture(e.pointerId))
        pane.scrollTo(drag.x - e.clientX, drag.y - e.clientY);
    });
    large.addEventListener('lostpointercapture', () => { drag = null; });
    const close = document.createElement('button');
    close.type = 'button';
    close.textContent = '×';
    viewer.append(close, pane);
    document.body.append(viewer);
    function choose(idx) {
      images.forEach((image, i) => {
        image.hidden = i !== idx;
        dates.children[i].setAttribute('aria-pressed', String(i === idx));
      });
      large.src = images[idx].src;
      large.alt = images[idx].alt;
    }
    for (const [i, img] of images.entries()) {
      const date = document.createElement('button');
      date.type = 'button';
      date.textContent = img.alt;
      date.addEventListener('click', () => choose(i));
      dates.append(date);
      expand.append(img);
    }
    expand.addEventListener('click', () => {
      viewer.showModal();
      pane.scrollTo(0, 0);
    });
    close.addEventListener('click', () => viewer.close());
    viewer.addEventListener('click', e => { if (e.target === viewer) viewer.close(); });
    pair.append(dates, expand);
    p.replaceWith(pair);
    choose(1);
  }
  let scroller, frame;
  const extent = () => Math.max(0, scroller.scrollHeight - scroller.clientHeight);
  const clamp = x => Math.max(0, Math.min(1, x));
  let highlighted = -1;

  function measure() {
    scroller = getComputedStyle(reader).overflowY === 'auto' ? reader : document.scrollingElement;
    sync();
  }
  function sync() {
    frame = null;
    const nested = scroller === reader;
    const box = reader.getBoundingClientRect();
    const scale = box.width / reader.offsetWidth;
    const top = nested ? box.top : Math.max(0, box.top);
    const bottom = Math.min(innerHeight, box.bottom);
    const bounds = articles.map(el => el.getBoundingClientRect());
    const ends = covers.map(el => el.getBoundingClientRect().bottom);
    const bar = minis[0].getBoundingClientRect().height;
    // 随封面最后一段滚动收起，反向滚动时原路展开。篇末由 sticky 自然推出。
    minis.forEach((el, i) => {
      const progress = clamp((top + 2.25 * bar - ends[i]) / (1.5 * bar));
      const visible = progress > 0 && bounds[i].bottom > top + .5;
      if (!visible && !el.classList.contains('pinned')) return;
      el.classList.toggle('pinned', visible);
      const inactive = !visible || progress < .75;
      if (el.inert !== inactive) el.inert = inactive;
      const reveal = (progress * progress * (3 - 2 * progress)).toFixed(3);
      if (visible && el.style.getPropertyValue('--reveal') !== reveal)
        el.style.setProperty('--reveal', reveal);
    });
    // Chromium 116 rounds scroll offsets down to a physical pixel even below 100% zoom.
    const tolerance = Math.max(1, reader.clientWidth / innerWidth);
    const reading = Math.max(0, bounds.findLastIndex(rect => rect.top <= top + tolerance));
    if (reading !== highlighted) {
      highlighted = reading;
      reader.dispatchEvent(new CustomEvent('journal:reading', {detail: reading}));
    }
    if (!rail) return;
    const height = Math.max(1, (bottom - top) / scale);
    const px = height + 'px';
    if (reader.style.getPropertyValue('--window') !== px)
      reader.style.setProperty('--window', px);
    document.documentElement.classList.toggle('journal-scroll', extent() > 0);
    if (cards[reading]?.hasAttribute('aria-current')) return;
    strip.querySelector('[aria-current]')?.removeAttribute('aria-current');
    cards[reading]?.setAttribute('aria-current', 'location');
    if (!hovering && !touched) center();
  }
  function schedule() {
    if (!frame) frame = requestAnimationFrame(sync);
  }
  let hovering = false, touched = null, focusY = 0, step = 67;
  let edge = 0, timer, motion, last, residual = 0, speed = 0, held = false;
  let returnDelay, returning;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  function cancelReturn() {
    clearTimeout(returnDelay);
    cancelAnimationFrame(returning);
  }
  function center(animate = false) {
    cancelReturn();
    const current = cards[highlighted];
    if (!current) return;
    const start = strip.scrollTop;
    const limit = strip.scrollHeight - strip.clientHeight;
    const goal = current.offsetTop + (current.offsetHeight - strip.clientHeight) / 2;
    const distance = Math.min(limit, Math.max(0, goal)) - start;
    if (!animate || reduced.matches || Math.abs(distance) < 2) {
      strip.scrollTop = start + distance;
      return;
    }
    const at = performance.now(), duration = Math.min(530, 285 + Math.abs(distance) * .14);
    function glide(now) {
      const t = clamp((now - at) / duration);
      strip.scrollTop = start + distance * (1 - Math.cos(t * Math.PI)) / 2;
      if (t < 1) returning = requestAnimationFrame(glide);
    }
    returning = requestAnimationFrame(glide);
  }
  function fold() {
    for (const link of cards) {
      link.style.removeProperty('--open');
      link.classList.remove('near');
    }
    touched = null;
    cancelReturn();
    returnDelay = setTimeout(() => {
      if (!hovering && !touched && !strip.querySelector(':focus-visible')) center(true);
    }, 500);
  }
  function fan() {
    const peak = (focusY + strip.scrollTop - cards[0].offsetTop - cards[0].offsetHeight / 2) / step;
    cards.forEach((link, i) => {
      const distance = Math.abs(i - peak);
      const open = distance > 16 ? '0' : Math.exp(-.5 * (distance / 4.35) ** 2).toFixed(3);
      if (link.style.getPropertyValue('--open') !== open) link.style.setProperty('--open', open);
      link.classList.toggle('near', distance < .5);
    });
  }
  function stop() {
    clearTimeout(timer);
    cancelAnimationFrame(motion);
    edge = residual = 0;
    delete strip.dataset.moving;
  }
  function atEnd(sign) {
    return sign < 0 ? strip.scrollTop < .5 : strip.scrollTop + strip.clientHeight >= strip.scrollHeight - .5;
  }
  function travel(now) {
    if (!edge || atEnd(edge)) return stop();
    strip.dataset.moving = edge;
    const amount = edge * speed * Math.min(40, Math.max(0, now - last)) / 1000 + residual;
    last = now;
    strip.scrollTop += Math.trunc(amount);
    residual = amount - Math.trunc(amount);
    if (atEnd(edge)) stop();
    else motion = requestAnimationFrame(travel);
  }
  function point(e) {
    if (e.pointerType === 'touch') return;
    cancelReturn();
    hovering = true;
    const rect = strip.getBoundingClientRect();
    focusY = (e.clientY - rect.top) * strip.clientHeight / rect.height;
    fan();
    const zone = Math.min(300, strip.clientHeight * .265);
    const dist = Math.min(focusY, strip.clientHeight - focusY);
    const sign = focusY < zone ? -1 : 1;
    if (dist > zone || held || atEnd(sign)) return stop();
    const intensity = clamp(1 - dist / zone);
    rail.style.setProperty('--power', .5 + .5 * intensity);
    rail.style.setProperty('--reach', Math.exp(-.5 * ((dist + step * .55) / (step * 4.35)) ** 2));
    speed = 56 + 2280 * intensity ** 2.25;
    if (edge === sign) return;
    stop();
    edge = sign;
    timer = setTimeout(() => {
      last = performance.now();
      motion = requestAnimationFrame(travel);
    }, 140);
  }
  function alignCover(target) {
    const box = reader.getBoundingClientRect();
    const nested = scroller === reader;
    const scale = nested ? box.width / reader.offsetWidth : 1;
    scroller.scrollTop += (target.getBoundingClientRect().top - (nested ? box.top : 0)) / scale;
  }
  const monitor = window.frameElement;
  if (monitor?.id === 'map' && document.documentElement.classList.contains('in-game')) {
    // MCEF 116 still sends wheel events after re-entering the monitor, but can lose native scrolling.
    reader.addEventListener('wheel', e => {
      if (e.defaultPrevented || !e.cancelable || e.ctrlKey || e.metaKey || e.shiftKey || !e.deltaY ||
          strip?.contains(e.target)) return;
      e.preventDefault();
      const unit = e.deltaMode === 1 ? 18 : e.deltaMode === 2 ? reader.clientHeight : reader.clientHeight / innerHeight;
      reader.scrollTop += e.deltaY * unit;
    }, {passive: false});
  }
  function resize() {
    // Older Chromium sizes the child viewport in zoomed pixels without scaling its text.
    if (monitor?.id === 'map' && monitor.clientWidth && innerWidth)
      document.documentElement.style.setProperty('--page-scale', innerWidth / monitor.clientWidth);
    measure();
    if (!rail) return;
    step = cards[1].offsetTop - cards[0].offsetTop;
    if (!hovering && !touched) center();
  }
  window.addEventListener('scroll', schedule);
  reader.addEventListener('scroll', schedule);
  window.addEventListener('resize', resize);
  const observer = new ResizeObserver(resize);
  articles.forEach(a => observer.observe(a));
  resize();
  if (!rail) return;

  // 创刊期先展示 001，保留直达链接、历史位置和手动切期。
  const first = articles.findIndex(article => article.id === 'issue-2026-12-25-nanwan');
  const featureFirst = () => first > 0 && Date.now() < Date.parse('2027-01-10T00:00:00+08:00');
  // 再点首页通讯键时，显示器可能仍在展示同一份合刊，不会重新加载。
  document.addEventListener('journal:open', () => {
    if (!featureFirst()) return;
    alignCover(covers[first]);
    if (location.hash) history.replaceState(null, '', location.pathname + location.search);
  });
  if (featureFirst() && !location.hash && performance.getEntriesByType('navigation')[0]?.type !== 'back_forward') {
    // 图片、字体加载会改变第 002 期高度。读者一旦操作，立即交还滚动控制。
    const opening = new AbortController();
    const stopOpening = () => opening.abort();
    for (const type of ['wheel', 'pointerdown', 'touchstart', 'keydown', 'pagehide']) {
      window.addEventListener(type, stopOpening, {capture: true, passive: true, signal: opening.signal});
    }
    const position = () => {
      if (opening.signal.aborted) return;
      alignCover(covers[first]);
      sync();
    };
    const layout = new ResizeObserver(position);
    articles.slice(0, first).forEach(article => layout.observe(article));
    opening.signal.addEventListener('abort', () => layout.disconnect(), {once: true});
    strip.addEventListener('click', stopOpening, {signal: opening.signal});
    position();
  }

  strip.addEventListener('pointerenter', point);
  strip.addEventListener('pointermove', point);
  strip.addEventListener('pointerleave', e => {
    if (e.pointerType === 'touch') return;
    hovering = false;
    stop();
    fold();
  });
  strip.addEventListener('scroll', () => {
    if (edge && atEnd(edge)) stop();
    if (hovering) fan();
  });
  strip.addEventListener('wheel', e => {
    e.preventDefault();
    stop();
    strip.scrollTop += e.deltaY * (e.deltaMode === 1 ? 18 : 1);
  }, {passive: false});
  strip.addEventListener('pointerdown', () => { held = true; stop(); cancelReturn(); });
  for (const event of ['pointerup','pointercancel']) window.addEventListener(event, () => { held = false; });
  strip.addEventListener('dragstart', e => e.preventDefault());
  strip.addEventListener('click', e => {
    const link = e.target.closest('a');
    if (!link || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    e.preventDefault();
    if (e.pointerType === 'touch' && touched !== link) {
      touched = link;
      focusY = link.offsetTop + link.offsetHeight / 2 - strip.scrollTop;
      fan();
      return;
    }
    if (touched) fold();
    alignCover(articles[cards.indexOf(link)]);
    history.replaceState(null, '', link.hash);
  });
  reader.addEventListener('pointerdown', e => { if (touched && !strip.contains(e.target)) fold(); });
  strip.addEventListener('focusin', cancelReturn);
  strip.addEventListener('focusout', e => { if (!hovering && !strip.contains(e.relatedTarget)) fold(); });
  strip.addEventListener('keydown', e => {
    const delta = e.key === 'ArrowUp' ? -1 : e.key === 'ArrowDown' ? 1 : 0;
    if (delta) {
      e.preventDefault();
      cards[cards.indexOf(e.target) + delta]?.focus();
    }
  });
})();
