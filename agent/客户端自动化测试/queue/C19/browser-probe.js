// Loaded in the test host and before the unmodified player script in its same-origin iframe.
(async () => {
    'use strict';
    const track = video => (video.currentSrc || video.src).split('/').pop();
    if (window !== parent) {
        // Pin only the random choice and the two game APIs. Media and storage belong to Chrome.
        Math.random = () => 0;
        window.niijimaServerStatus = query => parent.statusQuery(window, query);
        window.niijimaOpeningFrame = query => parent.presented(window, query.request);
        for (const type of ['playing', 'ended', 'error']) {
            document.addEventListener(type, event => {
                const video = event.target;
                if (!event.isTrusted || !(video instanceof HTMLVideoElement)) return;
                const name = track(video);
                parent.mediaEvent(window, type, name);
                if (type === 'playing') {
                    video.requestVideoFrameCallback((_, meta) => {
                        if (track(video) === name && meta.presentedFrames > 0)
                            parent.mediaEvent(window, 'decoded', name);
                    });
                }
            }, true);
        }
        return;
    }

    const debut = 'bg-video-56-zenzenzense.mp4';
    const playlist = ['a.mp4', 'b.mp4', 'c.mp4', debut];
    const historyKey = 'ashbill_bg_video_history_v1';
    const playlistKey = 'niijima_bg_video_playlist_v1';
    const saved = key => JSON.parse(localStorage.getItem(key));
    const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
    const phase = document.body.dataset.phase;
    const report = {phase, marks: Number(document.body.dataset.marks), checks: [], frames: [],
        chromium: navigator.userAgent.match(/Chrome\/([\d.]+)/)?.[1]};
    let frame, record;

    function check(ok, name) {
        if (!ok) throw Error(name);
        report.checks.push(name);
    }
    async function waitFor(predicate, name) {
        const end = performance.now() + 7500;
        while (!predicate()) {
            if (performance.now() >= end) throw Error('Timeout: ' + name);
            await new Promise(resolve => setTimeout(resolve, 25));
        }
    }
    async function post(route, body = {}) {
        const response = await fetch(route, {
            method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body)
        });
        if (!response.ok) throw Error('Fixture HTTP ' + response.status);
    }
    const active = source => frame && source === frame.contentWindow;
    window.statusQuery = (source, query) => {
        if (!active(source)) return;
        record.requests.push(query.request);
        if (query.request === 'firstOpening') query.onSuccess(String(!report.marks));
        else if (query.request === 'openingPlayed') report.marks++;
        else if (query.request === 'openingHistory') query.onFailure(); // Web storage fallback
        else throw Error('Unexpected game request');
    };
    window.presented = (source, event) => {
        if (active(source) && event === 'presented') record.presented = true;
    };
    window.mediaEvent = (source, type, name) => {
        if (active(source)) record[type].push(name);
    };
    window.addEventListener('message', event => {
        if (!active(event.source) || event.origin !== location.origin) return;
        if (event.data?.type === 'niijima:opening-control') record.actions.push(event.data.action);
        if (event.data === 'niijima:opening-ready') record.ready = true;
    });
    const video = () => frame.contentDocument.querySelector('video');
    const change = () => frame.contentDocument.querySelector('#change-disc');
    function discard() {
        if (!frame) return;
        record.history = saved(historyKey);
        frame.remove();
        frame = null;
    }
    async function open(mode) {
        discard();
        await post('/mode/' + mode);
        record = {mode, requests: [], actions: [], playing: [], ended: [], error: [], decoded: []};
        report.frames.push(record);
        frame = document.createElement('iframe');
        frame.dataset.openingControls = 'native';
        frame.dataset.silent = 'true';
        frame.src = '/v3/opening.html?in_game=1';
        document.body.append(frame);
        await waitFor(() => record.actions.includes('ready') && change()?.disabled === false, mode);
        check(record.requests[0] === 'firstOpening', mode + ' queried the game');
    }
    async function playing(name) {
        await waitFor(() => record.playing.includes(name) && record.decoded.includes(name) && track(video()) === name &&
            !video().paused && video().videoWidth > 0 && record.presented && record.ready,
            'decoded frame of ' + name);
        check(video().muted && video().classList.contains('playing'), 'muted playback of ' + name);
    }
    async function skip() {
        video().click();
        await waitFor(() => record.actions.includes('skip'), 'skip message');
        check(!report.marks && saved(historyKey) === null, 'skip did not consume first play');
    }

    async function fresh() {
        check(!report.marks && saved(historyKey) === null && saved(playlistKey) === null, 'empty profile');
        await open('disconnected');
        check(!video().hasAttribute('src') && !record.playing.length, 'no playlist while disconnected');
        await skip();

        await open('broken');
        await playing('a.mp4');
        check(record.error.includes(debut), 'failed debut fell back to a playable clip');
        await skip();

        await open('online');
        await playing(debut);
        check(!report.marks && saved(historyKey) === null, 'silent preload kept first play pending');
        // Fire a real volumechange while the video remains muted. The MP4 has no audio stream.
        frame.dataset.silent = 'false';
        video().volume = 0;
        await waitFor(() => report.marks === 1, 'first visible play');
        check(same(saved(historyKey), [debut]), 'visible play saved debut');
        check(!change().disabled && !record.ended.length, 'change enabled before the debut ended');
        change().click();
        await playing('a.mp4');
        check(!record.ended.length && same(saved(historyKey), [debut, 'a.mp4']),
            'change advanced before natural end');
        await waitFor(() => record.ended.includes('a.mp4'), 'natural end of a.mp4');
        await playing('b.mp4');
        check(same(saved(historyKey), ['a.mp4', 'b.mp4']), 'ended advanced and bounded history');
        check(same(saved(playlistKey), playlist), 'saved clean playlist');
    }

    async function restart() {
        check(report.marks === 1 && same(saved(historyKey), ['a.mp4', 'b.mp4']),
            'history survived browser exit');
        check(same(saved(playlistKey), playlist), 'playlist survived browser exit');
        await open('disconnected');
        await playing('c.mp4');
        frame.dataset.silent = 'false';
        await waitFor(() => saved(historyKey)?.at(-1) === 'c.mp4', 'visible cached play');
        check(same(saved(historyKey), ['b.mp4', 'c.mp4']), 'cached playlist excluded recent clips');
        discard();
        localStorage.clear();
        await open('disconnected');
        check(!video().hasAttribute('src') && saved(playlistKey) === null, 'no stale playlist after clear');
        await open('online');
        await playing('a.mp4');
        frame.dataset.silent = 'false';
        await waitFor(() => saved(historyKey)?.at(-1) === 'a.mp4', 'visible play after clear');
        check(same(saved(historyKey), ['a.mp4']), 'clearing storage did not restore the debut');
    }

    try {
        if (phase === 'fresh') await fresh();
        else if (phase === 'restart') await restart();
        else throw Error('Unknown phase');
        discard();
        check(report.marks === 1, 'exactly one native mark across both launches');
        report.ok = true;
    } catch (error) {
        report.ok = false;
        report.error = String(error);
    }
    await post('/complete', report);
})();
