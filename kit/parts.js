// Optea reels — illustrated building blocks (all vector, drawn here): program screens, people, video player, tags.
(() => {
  const css = `
  .pscr { position: relative; border-radius: 18px; overflow: hidden; background: #0f2242; }
  .pscr svg { display: block; width: 100%; height: auto; }
  .player { position: absolute; background: #fff; color: var(--t1); border-radius: 28px; box-shadow: 0 30px 80px rgba(0,0,0,0.5); padding: 22px; }
  .player .pscr { border-radius: 16px; }
  .player .pbig { position: absolute; left: 50%; top: 50%; width: 120px; height: 120px; margin: -60px 0 0 -60px; border-radius: 60px; background: rgba(11,27,51,0.72); color: #fff; display: flex; align-items: center; justify-content: center; }
  .player .prow { display: flex; align-items: center; gap: 20px; margin-top: 22px; }
  .player .ptrack { position: relative; flex: 1; height: 12px; border-radius: 6px; background: var(--line); }
  .player .pfill { position: absolute; left: 0; top: 0; bottom: 0; width: 0; border-radius: 6px; background: var(--blue); }
  .player .ppin { position: absolute; top: -9px; width: 30px; height: 30px; margin-left: -15px; border-radius: 15px; background: var(--blue); border: 5px solid #fff; box-shadow: 0 2px 8px rgba(0,0,0,0.3); left: 0; }
  .player .pmark { position: absolute; top: -8px; width: 6px; height: 28px; margin-left: -3px; border-radius: 3px; background: var(--greenm); }
  .player .ptime { font: 500 34px "Geist Mono", monospace; color: var(--t1); min-width: 118px; text-align: right; }
  .player .ptitle { font: 600 30px "Geist", sans-serif; margin-top: 18px; color: var(--t1); white-space: nowrap; overflow: hidden; }
  .player .pquote { font: 500 34px/1.3 "Geist", sans-serif; color: var(--t2); margin-top: 10px; }
  .player .pquote b { color: var(--t1); font-weight: 600; background: #EBF2FD; border-radius: 6px; padding: 0 6px; }
  .mcard { position: absolute; background: #fff; color: var(--t1); border-radius: 22px; box-shadow: 0 20px 60px rgba(0,0,0,0.4); padding: 22px 26px; }
  .mcard .mt { font: 600 30px "Geist", sans-serif; }
  .mcard .ms { font: 500 26px "Geist", sans-serif; color: var(--t3); margin-top: 4px; }
  .lbl { font: 600 32px "Geist", sans-serif; white-space: nowrap; }
  `;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);

  const hsl = (h, s, l) => `hsl(${h} ${s}% ${l}%)`;
  // head-and-shoulders figure, no face (abstract on purpose)
  const person = (x, y, s = 1, tone = "#DCE6F5", shirt = "#6EA8F7") =>
    `<g transform="translate(${x} ${y}) scale(${s})"><path d="M-34 62c0-24 14-38 34-38s34 14 34 38z" fill="${shirt}"/><rect x="-7" y="10" width="14" height="18" rx="6" fill="${tone}"/><circle cx="0" cy="0" r="19" fill="${tone}"/></g>`;
  // a program on screen. kind: studio | radio | desk | street | review | field
  const screen = ({ kind = "studio", hue = 215, label = "", live = false, shirt } = {}) => {
    const bg = hsl(hue, 45, 16), bg2 = hsl(hue, 50, 24), acc = hsl(hue, 70, 62), sh = shirt || hsl(hue, 65, 66);
    let art = "";
    if (kind === "studio") art = `<rect x="20" y="22" width="86" height="70" rx="6" fill="${bg2}"/><rect x="214" y="22" width="86" height="70" rx="6" fill="${bg2}"/><rect x="118" y="16" width="84" height="8" rx="4" fill="${acc}" opacity=".5"/>${person(160, 84, 1.25, "#DCE6F5", sh)}<rect x="0" y="150" width="320" height="30" fill="${bg2}"/>`;
    if (kind === "desk") art = `<rect x="96" y="18" width="128" height="62" rx="6" fill="${bg2}"/><path d="M110 64l22-18 20 10 26-22 32 30z" fill="${acc}" opacity=".45"/>${person(96, 92, 1.0, "#DCE6F5", sh)}${person(224, 92, 1.0, "#E8DCCB", hsl(hue + 40, 45, 60))}<path d="M30 150h260l14 30H16z" fill="${bg2}"/><rect x="30" y="144" width="260" height="8" rx="4" fill="${acc}" opacity=".6"/>`;
    if (kind === "radio") art = `<rect x="20" y="24" width="60" height="26" rx="6" fill="#B91C1C"/><text x="50" y="43" text-anchor="middle" font-family="Geist Mono" font-size="13" font-weight="500" fill="#fff">AIRE</text>${person(176, 88, 1.25, "#DCE6F5", sh)}<path d="M150 80a26 26 0 0 1 52 0" fill="none" stroke="#0B1B33" stroke-width="6"/><rect x="143" y="76" width="12" height="20" rx="5" fill="#0B1B33"/><rect x="197" y="76" width="12" height="20" rx="5" fill="#0B1B33"/><path d="M40 170 92 118l40 6" fill="none" stroke="#9FB3D1" stroke-width="5" stroke-linecap="round"/><rect x="126" y="112" width="30" height="22" rx="10" fill="#C9D6EA"/><rect x="0" y="158" width="320" height="22" fill="${bg2}"/>`;
    if (kind === "street") art = `<rect x="0" y="0" width="320" height="110" fill="${bg2}"/><rect x="18" y="40" width="54" height="70" fill="${bg}"/><rect x="84" y="20" width="60" height="90" fill="${bg}"/><rect x="236" y="34" width="66" height="76" fill="${bg}"/><rect x="0" y="110" width="320" height="70" fill="${hsl(hue, 30, 12)}"/>${person(190, 96, 1.15, "#DCE6F5", sh)}<rect x="166" y="118" width="12" height="26" rx="5" fill="#C9D6EA"/>`;
    if (kind === "review") art = `<rect x="0" y="120" width="320" height="60" fill="${bg2}"/>${person(110, 88, 1.2, "#DCE6F5", sh)}<rect x="204" y="52" width="54" height="92" rx="9" fill="#0B1B33" stroke="${acc}" stroke-width="3"/><rect x="211" y="60" width="40" height="70" rx="4" fill="${acc}" opacity=".55"/>`;
    if (kind === "field") art = `<rect width="320" height="180" fill="#14532D"/><g fill="none" stroke="#86EFAC" stroke-width="2" opacity=".8"><rect x="16" y="14" width="288" height="152"/><path d="M160 14v152"/><circle cx="160" cy="90" r="24"/><rect x="16" y="52" width="40" height="76"/><rect x="264" y="52" width="40" height="76"/></g>`;
    const lower = label ? `<rect x="12" y="140" width="${Math.min(296, 30 + label.length * 9.2)}" height="28" rx="6" fill="#0B1B33" opacity=".88"/><rect x="12" y="140" width="6" height="28" rx="3" fill="${acc}"/><text x="26" y="160" font-family="Geist" font-weight="600" font-size="15" fill="#fff">${label}</text>` : "";
    const dot = live ? `<circle cx="296" cy="22" r="7" fill="#EF4444"/>` : "";
    return `<svg viewBox="0 0 320 180" preserveAspectRatio="xMidYMid slice"><rect width="320" height="180" fill="${bg}"/>${art}${lower}${dot}</svg>`;
  };
  // video player card. Animate with K.playerSet(el, {p, time})
  const player = ({ id, x, y, w, scr, title = "", quote = "", time = "00:00", mark = null }) =>
    `<div class="player" id="${id}" style="left:${x}px;top:${y}px;width:${w}px"><div class="pscr">${screen(scr)}<div class="pbig">${K.icon("play", 64)}</div></div>
      <div class="prow"><div class="ptrack">${mark !== null ? `<i class="pmark" style="left:${mark * 100}%"></i>` : ""}<i class="pfill"></i><b class="ppin"></b></div><span class="ptime">${time}</span></div>
      ${title ? `<div class="ptitle">${title}</div>` : ""}${quote ? `<div class="pquote">${quote}</div>` : ""}</div>`;
  const playerSet = (el, { p, time, playing }) => {
    el.querySelector(".pfill").style.width = p * 100 + "%"; el.querySelector(".ppin").style.left = p * 100 + "%";
    if (time !== undefined) el.querySelector(".ptime").textContent = time;
    if (playing !== undefined) el.querySelector(".pbig").style.opacity = playing ? 0 : 1;
  };
  const mmss = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  const ilus = (x, y, text = "Ejemplo ilustrativo") => `<div class="tag-ilus" style="left:${x}px;top:${y}px">${text}</div>`;
  Object.assign(K, { person, screen, player, playerSet, mmss, ilus, hsl });
})();
