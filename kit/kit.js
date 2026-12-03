// Optea reels — shared helpers. Every reel defines window.render(t) (deterministic) and window.DUR.
const K = (() => {
  const OFF = 0.3;                                    // the voice starts 0.3 s into the video
  const $ = (id) => document.getElementById(id);
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const ease = (x) => { x = clamp(x); return 1 - Math.pow(1 - x, 3); };
  const io = (x) => { x = clamp(x); return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  const back = (x) => { x = clamp(x); if (x <= 0) return 0; if (x >= 1) return 1; const c = 1.70158; return 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
  const seg = (t, a, d) => clamp((t - a) / d);
  const lerp = (a, b, p) => a + (b - a) * p;
  // element appears (fade + rise) with progress p
  const rise = (el, p, dy = 36) => { el.style.opacity = ease(p); el.style.transform = `translateY(${(1 - ease(p)) * dy}px)`; };
  const pop = (el, p) => { el.style.opacity = ease(clamp(p * 2)); el.style.transform = `scale(${0.6 + 0.4 * back(p)})`; };
  // visible between a and b with crossfades
  const win = (t, a, b, xf = 0.35) => Math.min(seg(t, a, xf), 1 - seg(t, b - xf, xf));
  const show = (el, o) => { el.style.opacity = o; el.style.visibility = o <= 0.001 ? "hidden" : "visible"; };
  // cue times (video time) from the voice timings
  const cues = () => { const c = {}; VO.chunks.forEach((k) => { if (k.cue) c[k.cue] = k.start + OFF; }); c._end = VO.duration + OFF; return c; };
  const duration = (tail = 1.9) => Math.ceil((VO.duration + OFF + tail) * 2) / 2;
  // deterministic pseudo-random
  const rnd = (seed) => { let s = seed >>> 0; return () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; }; };
  const shuffle = (arr, seed) => { const r = rnd(seed), a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; };

  // end card: logo + one call to action. Returns render(u) with u = seconds since the card starts.
  const endCard = ({ headline, button, url, size = 72 }) => {
    const el = $("end");
    el.innerHTML = `<img class="logo" src="../../lib/brand/optea-logo-blanco.svg"><div class="endh" style="font-size:${size}px">${headline}</div><div class="cta">${button} →</div><div class="url">${url}</div>`;
    const [logo, h, cta, u2] = el.children;
    return (u) => { rise(logo, seg(u, 0.1, 0.6), 30); rise(h, seg(u, 0.4, 0.5)); rise(cta, seg(u, 0.8, 0.5)); rise(u2, seg(u, 1.1, 0.5)); };
  };

  // line icons, 24 px grid, stroke = currentColor
  const P = {
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>',
    coin: '<circle cx="12" cy="12" r="9"/><path d="M14.8 9.2c-.5-.9-1.5-1.4-2.8-1.4-1.6 0-2.8.8-2.8 2.1 0 3 5.8 1.3 5.8 4.3 0 1.3-1.3 2.1-3 2.1-1.4 0-2.5-.6-3-1.6M12 6v1.8M12 16.3V18"/>',
    home: '<path d="M4 11.5 12 4l8 7.5"/><path d="M6.5 10v9.5h11V10"/><path d="M10 19.5v-5h4v5"/>',
    shield: '<path d="M12 3.5 5 6v5.5c0 4.2 2.9 7.4 7 9 4.1-1.6 7-4.8 7-9V6z"/>',
    doc: '<path d="M7 3.5h7l4 4V20.5H7z"/><path d="M14 3.5v4h4M9.8 12h5.4M9.8 15.5h5.4"/>',
    play: '<path d="M8 5.5v13l10.5-6.5z" fill="currentColor"/>',
    search: '<circle cx="11" cy="11" r="6.5"/><path d="m16 16 4.5 4.5"/>',
    up: '<path d="M12 19V5M6 11l6-6 6 6"/>',
    down: '<path d="M12 5v14M6 13l6 6 6-6"/>',
    check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    user: '<circle cx="12" cy="8.5" r="3.5"/><path d="M5 20c.6-3.6 3.4-5.5 7-5.5s6.4 1.9 7 5.5"/>',
    mic: '<rect x="9" y="3.5" width="6" height="10.5" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v2.5"/>',
    tv: '<rect x="3.5" y="5" width="17" height="11.5" rx="2"/><path d="M8.5 20h7"/>',
    tag: '<path d="M4 4h7.5l8.5 8.5-7.5 7.5L4 11.5z"/><circle cx="8.3" cy="8.3" r="1.3"/>',
    box: '<path d="M4 8 12 4l8 4v8.5l-8 4-8-4z"/><path d="M4 8l8 4 8-4M12 12v8.5"/>',
    battery: '<rect x="3.5" y="8" width="15" height="8.5" rx="2"/><path d="M21 11v2.5M6.5 11v2.5M9.5 11v2.5"/>',
    bolt: '<path d="M13 3 5.5 13.5H11L10 21l7.5-10.5H12z"/>',
    ball: '<circle cx="12" cy="12" r="9"/><path d="m12 7.5 4 3-1.5 4.5h-5L8 10.5zM12 3v4.5M20.5 10l-4.5.5M17 19l-2.5-4M7 19l2.5-4M3.5 10l4.5.5"/>',
    cal: '<rect x="4" y="5.5" width="16" height="14.5" rx="2"/><path d="M4 10h16M8.5 3.5v4M15.5 3.5v4"/>',
    chat: '<path d="M4.5 5.5h15v10.5h-8l-4.5 4v-4h-2.5z"/>',
    bars: '<path d="M5 20V11M12 20V5M19 20v-6"/>',
    link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3A4 4 0 0 0 11 18.700l1-1"/>',
    alert: '<path d="M12 4 3 19.500h18z"/><path d="M12 10v4.500M12 17v.5"/>',
    share: '<path d="M14 5.500 20 11l-6 5.500V13c-5 0-8 1.500-10 5 .5-5.500 3.500-9.500 10-10z"/>',
    home2: '<path d="M4 11.500 12 4l8 7.500V20H4z"/>',
  };
  const icon = (name, size = 48, sw = 2) => `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round">${P[name]}</svg>`;
  const loop = () => { if (!location.search.includes("render")) { const t0 = performance.now(); (function f() { window.render(((performance.now() - t0) / 1000) % window.DUR); requestAnimationFrame(f); })(); } };
  return { OFF, $, clamp, ease, io, back, seg, lerp, rise, pop, win, show, cues, duration, rnd, shuffle, endCard, icon, loop };
})();
