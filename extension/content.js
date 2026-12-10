// YouTube Clipper: a 1-minute trim editor under the player.
(() => {
  const WINDOW = 60;       // seconds shown in the strip
  const STEP = 30;         // how far the arrows move the strip
  const MIN_CLIP = 0.5;

  const SCISSORS =
    '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="currentColor" d="M9.64 7.64c.23-.5.36-1.05.36-1.64 0-2.21-1.79-4-4-4S2 3.79 2 6s1.79 4 4 4c.59 0 1.14-.13 1.64-.36L10 12l-2.36 2.36C7.14 14.13 6.59 14 6 14c-2.21 0-4 1.79-4 4s1.79 4 4 4 4-1.79 4-4c0-.59-.13-1.14-.36-1.64L12 14l7 7h3v-1L9.64 7.64zM6 8c-1.1 0-2-.89-2-2s.9-2 2-2 2 .89 2 2-.9 2-2 2zm0 12c-1.1 0-2-.89-2-2s.9-2 2-2 2 .89 2 2-.9 2-2 2zm6-7.5c-.28 0-.5-.22-.5-.5s.22-.5.5-.5.5.22.5.5-.22.5-.5.5zM19 3l-6 6 2 2 7-7V3h-3z"/></svg>';

  let state = null;   // { video, ws, win, a, b, previewing, busy }
  let panel = null;
  let raf = 0;

  const $ = (sel, root = document) => root.querySelector(sel);
  const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

  function fmt(t, decimals = 1) {
    const neg = t < 0;
    t = Math.round(Math.abs(t) * 10 ** decimals) / 10 ** decimals;   // 119.97 -> 2:00,0, not 1:60,0
    const h = Math.floor(t / 3600);
    const m = Math.floor((t % 3600) / 60);
    const s = t % 60;
    let ss = s.toFixed(decimals).padStart(decimals ? 3 + decimals : 2, "0").replace(".", ",");
    const mm = h ? String(m).padStart(2, "0") : String(m);
    return (neg ? "-" : "") + (h ? h + ":" : "") + mm + ":" + ss;
  }

  function videoId() {
    return new URL(location.href).searchParams.get("v");
  }
  function videoTitle() {
    const h1 = $("ytd-watch-metadata h1, h1.ytd-watch-metadata");
    return (h1 && h1.textContent.trim()) || document.title.replace(/ - YouTube$/, "");
  }
  function mainVideo() { return $("#movie_player video.html5-main-video") || $("#movie_player video"); }
  function adShowing() { const p = $("#movie_player"); return !!(p && p.classList.contains("ad-showing")); }

  // ---------- player button ----------
  function addButton() {
    if (!location.pathname.startsWith("/watch")) return;
    const controls = $("#movie_player .ytp-right-controls");
    if (!controls || $(".ytc-open", controls)) return;
    const btn = document.createElement("button");
    btn.className = "ytp-button ytc-open";
    btn.title = "Recortar";
    btn.setAttribute("aria-label", "Recortar");
    btn.innerHTML = SCISSORS;
    btn.addEventListener("click", (e) => { e.stopPropagation(); panel ? close() : open(); });
    controls.prepend(btn);
  }

  // ---------- panel ----------
  function open() {
    const video = mainVideo();
    if (!video || adShowing() || !isFinite(video.duration) || !videoId()) return;
    if (document.fullscreenElement) document.exitFullscreen().catch(() => {});
    const dur = video.duration;
    const win = Math.min(WINDOW, dur);
    const t = video.currentTime;
    const ws = clamp(t - win / 2, 0, dur - win);
    state = { video, dur, win, ws, a: t, b: Math.min(t + win / 2, dur), previewing: false, busy: false };
    if (state.b - state.a < MIN_CLIP) state.a = Math.max(0, state.b - Math.min(10, win));
    build();
    render();
    tick();
  }

  function close() {
    cancelAnimationFrame(raf);
    stopPreview();
    if (panel) panel.remove();
    panel = null;
    if (state && state.port) try { state.port.disconnect(); } catch (_) {}
    state = null;
  }

  function build() {
    panel = document.createElement("section");
    panel.className = "ytc-panel";
    panel.innerHTML = `
      <div class="ytc-strip" tabindex="0" aria-label="Ventana de un minuto">
        <div class="ytc-shade ytc-shade-l"></div>
        <div class="ytc-shade ytc-shade-r"></div>
        <div class="ytc-ticks"></div>
        <div class="ytc-sel"><span class="ytc-h ytc-h-a" aria-label="Entrada"></span><span class="ytc-h ytc-h-b" aria-label="Salida"></span></div>
        <div class="ytc-head"></div>
      </div>
      <div class="ytc-bar">
        <div class="ytc-group">
          <button class="ytc-btn ytc-icon ytc-prev" title="30 s antes" aria-label="30 segundos antes">‹</button>
          <button class="ytc-btn ytc-icon ytc-next" title="30 s después" aria-label="30 segundos después">›</button>
          <button class="ytc-btn ytc-set-a">Entrada</button>
          <button class="ytc-btn ytc-set-b">Salida</button>
        </div>
        <div class="ytc-range"><span class="ytc-a"></span> – <span class="ytc-b"></span><span class="ytc-len"></span></div>
        <div class="ytc-group">
          <span class="ytc-msg" role="status"></span>
          <button class="ytc-btn ytc-play">Probar</button>
          <button class="ytc-btn ytc-primary ytc-go">Bajar</button>
          <button class="ytc-btn ytc-icon ytc-close" title="Cerrar" aria-label="Cerrar">✕</button>
        </div>
      </div>`;
    const anchor = $("ytd-watch-flexy #below") || $("#below");
    if (anchor) anchor.parentNode.insertBefore(panel, anchor);
    else $("#movie_player").after(panel);

    // YouTube listens to keys globally; keep them inside the panel.
    panel.addEventListener("keydown", (e) => {
      e.stopPropagation();
      if (e.target.classList.contains("ytc-strip") && !locked()) stripKeys(e);
    });

    $(".ytc-prev", panel).onclick = () => shift(-STEP);
    $(".ytc-next", panel).onclick = () => shift(STEP);
    $(".ytc-set-a", panel).onclick = () => { if (!locked()) setA(state.video.currentTime); };
    $(".ytc-set-b", panel).onclick = () => { if (!locked()) setB(state.video.currentTime); };
    $(".ytc-play", panel).onclick = () => (state.previewing ? stopPreview() : !locked() && startPreview());
    $(".ytc-go", panel).onclick = download;
    $(".ytc-close", panel).onclick = close;
    drawTicks();
    bindDrag();
  }

  function timeAt(clientX) {
    const r = $(".ytc-strip", panel).getBoundingClientRect();
    return state.ws + clamp((clientX - r.left) / r.width, 0, 1) * state.win;
  }
  const pct = (t) => ((t - state.ws) / state.win) * 100;

  function bindDrag() {
    const strip = $(".ytc-strip", panel);
    strip.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 || locked()) return;
      e.preventDefault();
      strip.focus({ preventScroll: true });
      const t0 = timeAt(e.clientX);
      let mode = "seek";
      if (e.target.classList.contains("ytc-h-a")) mode = "a";
      else if (e.target.classList.contains("ytc-h-b")) mode = "b";
      else if (e.target.classList.contains("ytc-sel")) mode = "move";
      const a0 = state.a, b0 = state.b;
      // Where on the handle it was grabbed, so a click without moving changes nothing.
      const grab = mode === "a" ? t0 - a0 : mode === "b" ? t0 - b0 : 0;
      stopPreview();
      const onMove = (ev) => {
        const t = timeAt(ev.clientX) - grab;
        if (mode === "a") { setA(t); seek(state.a); }
        else if (mode === "b") { setB(t); seek(state.b); }
        else if (mode === "move") {
          const d = clamp(t - t0, -a0, state.dur - b0);
          state.a = a0 + d; state.b = b0 + d; seek(state.a); render();
        } else seek(t);
      };
      const end = () => {
        strip.removeEventListener("pointermove", onMove);
        strip.removeEventListener("pointerup", end);
        strip.removeEventListener("pointercancel", end);
      };
      if (mode === "seek") onMove(e);
      strip.setPointerCapture(e.pointerId);
      strip.addEventListener("pointermove", onMove);
      strip.addEventListener("pointerup", end);
      strip.addEventListener("pointercancel", end);
    });
  }

  function stripKeys(e) {
    const v = state.video;
    const step = e.shiftKey ? 1 : 1 / 30;
    if (e.key === "ArrowLeft") { e.preventDefault(); seek(v.currentTime - step); }
    else if (e.key === "ArrowRight") { e.preventDefault(); seek(v.currentTime + step); }
    else if (e.key === "i" || e.key === "I") { setA(v.currentTime); seek(state.a); }
    else if (e.key === "o" || e.key === "O") { setB(v.currentTime); seek(state.b); }
    else if (e.key === " ") { e.preventDefault(); state.previewing ? stopPreview() : startPreview(); }
  }

  // Never seek to the very end: that fires "ended" and YouTube's autoplay moves on.
  const lastFrame = () => state.dur - 0.1;
  function seek(t) {
    state.video.currentTime = clamp(t, state.ws, Math.min(state.ws + state.win, lastFrame()));
  }
  // During an ad or a download the marks stay as they are.
  const locked = () => state.busy || adShowing();
  // In and out are absolute times: they stay put when the window moves, so a
  // clip can start in one window and end in a later one.
  function setA(t) {
    t = clamp(t, 0, state.dur - MIN_CLIP);
    if (t > state.b - MIN_CLIP) state.b = Math.min(state.dur, Math.max(t + MIN_CLIP, state.ws + state.win));
    state.a = t;
    render();
  }
  function setB(t) {
    t = clamp(t, MIN_CLIP, state.dur);
    if (t < state.a + MIN_CLIP) state.a = Math.max(0, Math.min(t - MIN_CLIP, state.ws));
    state.b = t;
    render();
  }
  function shift(d) {
    const ws = clamp(state.ws + d, 0, state.dur - state.win);
    if (ws === state.ws) return;
    state.ws = ws;
    stopPreview();
    drawTicks();
    const t = state.video.currentTime;
    if (t < ws || t > ws + state.win) seek(t);
    render();
  }

  function startPreview() {
    state.previewing = true;
    state.video.currentTime = state.a;
    state.video.play();
    render();
  }
  function stopPreview() {
    if (!state || !state.previewing) return;
    state.previewing = false;
    state.video.pause();
    render();
  }

  function tick() {
    if (!state) return;
    const v = state.video;
    if (state.previewing && !adShowing() && v.currentTime >= Math.min(state.b, lastFrame())) {
      v.currentTime = state.a;   // loop the selection
    }
    const head = $(".ytc-head", panel);
    const t = v.currentTime;
    head.style.left = pct(clamp(t, state.ws, state.ws + state.win)) + "%";
    head.hidden = t < state.ws || t > state.ws + state.win;
    raf = requestAnimationFrame(tick);
  }

  function drawTicks() {
    const box = $(".ytc-ticks", panel);
    box.textContent = "";
    const first = Math.ceil(state.ws / 5) * 5;
    for (let t = first; t <= state.ws + state.win + 1e-6; t += 5) {
      const tk = document.createElement("span");
      tk.className = "ytc-tick" + (t % 10 === 0 ? " ytc-tick-major" : "");
      tk.style.left = pct(t) + "%";
      if (t % 10 === 0 && pct(t) < 95) tk.dataset.label = fmt(t, 0);
      box.appendChild(tk);
    }
  }

  function render() {
    if (!panel) return;
    const sel = $(".ytc-sel", panel);
    const lo = state.ws, hi = state.ws + state.win;
    const pa = pct(clamp(state.a, lo, hi)), pb = pct(clamp(state.b, lo, hi));
    sel.style.left = pa + "%";
    sel.style.width = pb - pa + "%";
    sel.hidden = state.b <= lo || state.a >= hi;
    sel.classList.toggle("ytc-cut-a", state.a < lo);
    sel.classList.toggle("ytc-cut-b", state.b > hi);
    $(".ytc-shade-l", panel).style.width = pa + "%";
    $(".ytc-shade-r", panel).style.left = pb + "%";
    $(".ytc-a", panel).textContent = fmt(state.a);
    $(".ytc-b", panel).textContent = fmt(state.b);
    const len = state.b - state.a;
    $(".ytc-len", panel).textContent = len < 60 ? len.toFixed(1).replace(".", ",") + " s" : fmt(len, 0);
    $(".ytc-prev", panel).disabled = state.busy || state.ws <= 0;
    $(".ytc-next", panel).disabled = state.busy || state.ws >= state.dur - state.win;
    $(".ytc-play", panel).textContent = state.previewing ? "Pausa" : "Probar";
    for (const b of panel.querySelectorAll(".ytc-set-a, .ytc-set-b, .ytc-play")) b.disabled = state.busy;
    panel.classList.toggle("ytc-busy", state.busy);
  }

  function setMsg(text, kind) {
    const m = $(".ytc-msg", panel);
    m.textContent = text || "";
    m.className = "ytc-msg" + (kind ? " ytc-msg-" + kind : "");
  }

  function download() {
    if (state.busy) return;
    stopPreview();
    state.busy = true;
    const go = $(".ytc-go", panel);
    go.disabled = true;
    go.textContent = "Bajando";   // yt-dlp first spends a few seconds reading the video page
    go.style.setProperty("--p", "0%");
    setMsg("");
    render();
    let port;
    try {
      port = chrome.runtime.connect({ name: "clip" });
    } catch (_) {
      state.busy = false;
      go.disabled = false; go.textContent = "Bajar"; go.style.removeProperty("--p");
      render();
      setMsg("La extensión se actualizó: recargá la página.", "err");
      return;
    }
    state.port = port;
    const finish = () => {
      if (!state) return;
      state.busy = false; state.port = null;
      go.disabled = false; go.textContent = "Bajar"; go.style.removeProperty("--p");
      render();
    };
    port.onMessage.addListener((msg) => {
      if (!state) return;
      if (msg.type === "progress") {
        if (msg.pct > 0) go.textContent = msg.pct + " %";
        go.style.setProperty("--p", msg.pct + "%");
      } else if (msg.type === "done") {
        finish();
        const name = msg.path.split("/").pop();
        const m = $(".ytc-msg", panel);
        setMsg("");
        const link = document.createElement("button");
        link.className = "ytc-link";
        link.textContent = /Mac/.test(navigator.platform) ? "Mostrar en Finder" : "Mostrar en la carpeta";
        link.title = name;
        link.onclick = () => chrome.runtime.sendMessage({ cmd: "reveal", path: msg.path });
        m.appendChild(link);
        port.disconnect();
      } else if (msg.type === "error") {
        finish();
        setMsg(msg.message, "err");
        port.disconnect();
      }
    });
    port.onDisconnect.addListener(() => { if (state && state.busy) { finish(); setMsg("Se cortó la conexión con el ayudante.", "err"); } });
    port.postMessage({ videoId: videoId(), title: videoTitle(), start: +state.a.toFixed(3), end: +state.b.toFixed(3) });
  }

  // ---------- lifecycle ----------
  document.addEventListener("yt-navigate-start", close);
  document.addEventListener("yt-navigate-finish", addButton);
  // The player's controls are rebuilt at times; re-add the button at most once per frame.
  let queued = false;
  new MutationObserver(() => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; addButton(); });
  }).observe(document.documentElement, { childList: true, subtree: true });
  addButton();
})();
