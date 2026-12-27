// Run the repository's actual opening.html script against in-memory browser and MCEF adapters.
// No browser, network, clock, media stream or audio device is opened.
'use strict';

async function checkOpening(html) {
    const source = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
    if (source.length !== 1) throw Error('Expected one inline opening script');
    const debut = 'bg-video-56-zenzenzense.mp4';
    const files = ['bg-video-01-a.mp4', 'bg-video-02-b.mp4', 'bg-video-03-c.mp4', debut];
    const historyKey = 'ashbill_bg_video_history_v1';
    const playlistKey = 'niijima_bg_video_playlist_v1';
    const checks = [];
    function check(condition, label) {
        if (!condition) throw Error(label);
        checks.push(label);
    }
    function instance() {
        return {storage: new Map(), requests: [], marks: 0, tracks: ''};
    }
    async function open(game, {offline = false, owner = 'native', listing = files, bridge = true, nativeHistory = true} = {}) {
        const events = new Map(), messages = [];
        const frameElement = {dataset: {openingControls: owner, silent: 'true'}};
        const video = {
            paused: true, classList: {add() {}, remove() {}},
            play: async () => {}, pause() { this.paused = true; },
            addEventListener(name, fn) {
                if (!events.has(name)) events.set(name, []);
                events.get(name).push(fn);
            },
            emit(name) {
                for (const fn of events.get(name) ?? []) fn();
            }
        };
        const change = {};
        const controls = {'video': video, '#change-disc': change, '.video-credit': {}, '.opening-tools': {},
                          '#settings': {}, '#close': {setAttribute() {}}};
        const parent = {postMessage(message) { messages.push(message); }};
        const window = {parent, frameElement};
        if (bridge) window.niijimaServerStatus = query => {
            game.requests.push(query.request);
            if (query.request === 'firstOpening') query.onSuccess(String(game.marks === 0));
            else if (query.request === 'openingPlayed') {
                game.marks++;
                query.onSuccess('ok');
            } else if (query.request === 'openingHistory') {
                if (nativeHistory) query.onSuccess(game.tracks);
                else query.onFailure();
            } else if (nativeHistory && query.request.startsWith('openingHistory:')) {
                game.tracks = query.request.slice('openingHistory:'.length);
                query.onSuccess('ok');
            }
            else throw Error('Unexpected native request: ' + query.request);
        };
        const document = {
            querySelector: key => controls[key],
            addEventListener(name, fn) { this[name] = fn; }
        };
        const scope = {
            window, document, parent,
            location: {origin: 'https://example.invalid', search: '?in_game=1'},
            URLSearchParams: class { get(name) { return name === 'in_game' ? '1' : null; } },
            localStorage: {getItem: key => game.storage.get(key) ?? null, setItem: (key, val) => game.storage.set(key, val)},
            Math: Object.assign(Object.create(Math), {random: () => 0}),
            AbortController: class { abort() {} },
            setTimeout: () => 1, clearTimeout() {},
            console: {warn() {}, error(error) { throw error; }},
            async fetch(path) {
                if (path !== '/bg-video-album/') throw Error('Unexpected fetch');
                if (offline) throw Error('offline');
                return {ok: true, text: async () => listing};
            },
            DOMParser: class {
                parseFromString(names) {
                    return {querySelectorAll: () => names.map(name => ({getAttribute: () => name}))};
                }
            }
        };
        // The inline script schedules its initial refresh without exporting a promise.
        new Function(...Object.keys(scope), source[0][1])(...Object.values(scope));
        for (let i = 0; change.disabled && i < 20; i++) await Promise.resolve();
        if (change.disabled) throw Error('Initial refresh did not complete');
        return {
            file: () => video.src?.split('/').pop(),
            show() { frameElement.dataset.silent = 'false'; video.muted = false; video.emit('volumechange'); },
            start() { video.paused = false; video.emit('playing'); },
            skip() { document.click({target: {closest: () => null}}); return messages.at(-1).action; },
            change: () => change.onclick(),
            end: () => video.emit('ended'),
            error: () => video.onerror()
        };
    }

    const a = instance(), b = instance();
    const first = await open(a);
    check(first.file() === debut, 'new instance A chooses 56');
    first.start();
    check(a.marks === 0 && !a.storage.has(historyKey) && !a.tracks, 'hidden preload does not consume first play');
    first.show();
    first.start();
    check(a.marks === 1 && JSON.parse(a.storage.get(historyKey))[0] === debut, 'visible playback commits once');
    await first.change();
    check(first.file() === files[0], 'change skips recently played 56');
    check(a.tracks === debut, 'selecting the next clip alone does not count as playback');
    first.start();
    first.end();
    check(first.file() === files[1], 'ended advances to a different track');
    check((await open(a)).file() === files[1], 'not yet playing clip stays eligible on restart');
    first.start();
    check(a.tracks === files.slice(0, 2).join('\n'), 'native history keeps the two played clips');
    const restart = await open(a);
    check(restart.file() === files[2] && a.marks === 1, 'restart respects recent history');
    a.storage.clear();
    check((await open(a)).file() === files[2] && a.marks === 1, 'native history survives cleared web storage');
    check(JSON.parse(a.storage.get(historyKey)).join('\n') === a.tracks, 'restored web history matches game');
    const old = instance();
    const legacy = await open(old, {nativeHistory:false});
    legacy.show();
    legacy.start();
    old.storage.clear();
    check((await open(old, {nativeHistory:false})).file() === files[0] && old.marks === 1, 'marker-only game keeps debut consumed');
    const second = await open(b);
    check(second.file() === debut && b.marks === 0, 'new instance B is independent');
    second.show();
    check(second.skip() === 'skip' && b.marks === 0 && !b.storage.has(historyKey), 'skip before playback preserves first play');
    const retry = await open(b);
    check(retry.file() === debut, 'retry after skip chooses 56 again');
    retry.show();
    retry.start();
    check(b.marks === 1, 'playback after visibility commits');

    const network = instance();
    check(!(await open(network, {offline:true})).file() && network.marks === 0, 'offline without cache keeps first play');
    check((await open(network)).file() === debut, 'network recovery retries 56');
    check(JSON.parse(network.storage.get(playlistKey)).length === files.length, 'successful fetch caches playlist');
    const cached = await open(network, {offline:true});
    check(cached.file() === debut && network.marks === 0, 'offline cache alone does not commit');
    cached.error();
    check(cached.file() === files[0] && network.marks === 0, 'failed debut falls back without false playback');
    const partial = instance();
    const playing = await open(partial);
    playing.show();
    playing.start();
    await playing.change();
    playing.start();
    partial.storage.set(historyKey, JSON.stringify([debut]));
    check((await open(partial)).file() === files[1], 'stale web copy after quick exit uses newer native history');
    const existing = instance();
    existing.storage.set(historyKey, JSON.stringify([files[0]]));
    check((await open(existing)).file() === files[1] && existing.marks === 1, 'prior web history migrates to native marker');
    const web = instance();
    check((await open(web, {owner:'legacy'})).file() === files[0] && !web.requests.length, 'legacy page does not call native bridge');
    const noBridge = instance();
    check((await open(noBridge, {bridge:false})).file() === files[0] && !noBridge.requests.length, 'missing bridge uses ordinary playlist');
    return {count: checks.length, checks};
}

if (typeof module !== 'undefined') {
    module.exports = checkOpening;
    if (require.main === module) {
        const page = require('node:path').resolve(__dirname, '../../../web/niijima/dist/opening.html');
        checkOpening(require('node:fs').readFileSync(page, 'utf8'))
            .then(result => console.log(JSON.stringify(result, null, 2)))
            .catch(error => { console.error(error); process.exitCode = 1; });
    }
}
