const $ = s => document.querySelector(s), cv = $("#sky"), g = cv.getContext("2d"), film = $("#film");
let W, H, stars, flowers, motes = [], start = 0, filmAt = 0, scene = "garden", last = 0;
const R = (a, b) => a + Math.random() * (b - a);
function petal(x, a, len, wid, light, dark, tip) {
  x.save(); x.rotate(a);
  const gr = x.createLinearGradient(0, 0, len, 0); gr.addColorStop(0, dark); gr.addColorStop(1, light);
  x.fillStyle = gr; x.beginPath(); x.moveTo(0, 0);
  x.bezierCurveTo(len * .3, -wid, len * (tip ? .7 : 1.15), -wid, len, 0);
  x.bezierCurveTo(len * (tip ? .7 : 1.15), wid, len * .3, wid, 0, 0);
  x.fill(); x.strokeStyle = dark; x.lineWidth = .7; x.stroke(); x.restore();
}
function ring(x, n, len, wid, light, dark, tip, turn = 0) {
  for (let i = 0; i < n; i++) petal(x, turn + i / n * 6.283 + R(-.12, .12), len * R(.9, 1.08), wid, light, dark, tip);
}
const DRAW = {
  rose(x, [light, dark]) {
    ring(x, 7, 46, 27, light, dark); ring(x, 6, 36, 23, light, dark, false, .5); ring(x, 5, 26, 18, light, dark, false, 1);
    for (let i = 0; i < 9; i++) {          // curled heart of the rose
      x.strokeStyle = i % 2 ? light : dark; x.lineWidth = 3.5;
      x.beginPath(); x.arc(R(-2, 2), R(-2, 2), 19 - i * 2, i * 2.2, i * 2.2 + 3.8); x.stroke();
    }
  },
  lily(x) {
    ring(x, 3, 48, 19, "#ffb38a", "#f27a54", true); ring(x, 3, 44, 14, "#ffd0a8", "#ff8f70", true, 1.05);
    for (let i = 0; i < 40; i++) {
      const a = (i % 3) * 2.09 + 1.05 + R(-.15, .15), r = R(8, 27);
      x.fillStyle = r < 17 ? "#ffd21f" : "#7a1f2b"; x.fillRect(Math.cos(a) * r, Math.sin(a) * r, r < 17 ? 5 : 2, r < 17 ? 5 : 3);
    }
  },
  carnation(x) {
    for (let r = 44; r > 6; r -= 7) for (let i = 0; i < r / 2.5; i++) petal(x, R(0, 7), r, 8, "#ff8a80", "#e0373f", true);
  },
  blossom(x) {
    for (let k = 0; k < 6; k++) {
      x.save(); x.translate(R(-28, 28), R(-28, 28)); ring(x, 5, 18, 11, "#ffa6e0", "#d63ca5", false, R(0, 7));
      x.fillStyle = "#fff3b0"; x.beginPath(); x.arc(0, 0, 3, 0, 7); x.fill(); x.restore();
    }
  },
  sprig(x, [color, size]) {               // purple clusters and fine greenery
    for (let k = 0; k < 7; k++) {
      const ex = R(-42, 42), ey = R(-45, 10);
      x.strokeStyle = "#4f8a32"; x.lineWidth = 2; x.beginPath(); x.moveTo(0, 45); x.quadraticCurveTo(ex / 3, ey / 2 + 20, ex, ey); x.stroke();
      for (let i = 0; i < 16; i++) { x.fillStyle = i % 5 ? color : "#e8f7a0"; x.beginPath(); x.arc(ex + R(-10, 10), ey + R(-10, 10), R(1.5, size), 0, 7); x.fill(); }
    }
  },
  leaf(x) { for (let i = 0; i < 4; i++) petal(x, R(-3.1, 0), R(35, 50), 17, "#5fae3c", "#1f5a26", true); }
};
const KINDS = [                           // [type, options, how often]
  ["rose", ["#ff8a2a", "#d93a06"], 4], ["rose", ["#ff5fb4", "#bd0f6b"], 3], ["lily", 0, 3], ["carnation", 0, 2],
  ["blossom", 0, 3], ["sprig", ["#b45ad6", 4], 4], ["sprig", ["#9ccc3c", 3], 4], ["leaf", 0, 5]
];
let pool;
function sprite([type, options]) {        // painted once, then reused
  const c = document.createElement("canvas"), x = c.getContext("2d");
  c.width = c.height = 100; x.translate(50, 50); DRAW[type](x, options);
  return c;
}
function build() {
  const d = Math.min(devicePixelRatio, 2);
  W = innerWidth; H = innerHeight; cv.width = W * d; cv.height = H * d; g.setTransform(d, 0, 0, d, 0, 0);
  stars = Array.from({ length: Math.min(1600, W * H / 700) }, () => [R(0, W), R(0, H), R(.3, 1.8), R(0, 7)]);
  pool = pool || KINDS.flatMap(k => Array.from({ length: k[2] }, () => sprite(k)));
  const base = Math.max(26, Math.min(W, H) * .06);
  const count = Math.min(750, Math.round(W * H * .4 / (base * base) * 1.6));
  flowers = Array.from({ length: count }, () => {
    const x = R(-20, W + 20), y = H - Math.random() * H * (.34 + .07 * Math.sin(x / 90)), depth = Math.max(.3, 1 - (H - y) / (H * .6));
    return { x, y, depth, size: base * (.6 + depth * .7) * R(.8, 1.2), img: pool[R(0, pool.length) | 0], phase: R(0, 7), delay: R(0, 3) };
  }).sort((a, b) => a.y - b.y);
}
function dot(x, y, r, a) { g.globalAlpha = Math.max(0, Math.min(1, a)); g.fillStyle = "#fff"; g.beginPath(); g.arc(x, y, r, 0, 7); g.fill(); }

function draw(ms) {
  const now = ms / 1000, t = start ? now - start : 0, dt = Math.min(now - last, .05); last = now;
  g.globalAlpha = 1; g.fillStyle = "#000"; g.fillRect(0, 0, W, H);
  for (const [x, y, r, p] of stars) dot(x, y, r * .7, .45 + .4 * Math.sin(now * 1.5 + p));
  const shoot = now % 7;
  if (shoot < .8) for (let i = 0; i < 20; i++) dot(W * .15 + shoot * 420 - i * 7, H * .12 + shoot * 170 - i * 3, 1.4, 1 - i / 20 - shoot);
  const cx = W / 2, cy = H * .45;
  if (scene !== "wishes") {       // the garden stays while the video plays
    const dim = scene === "film" ? Math.min(1, .3 + (now - filmAt) / 3) : Math.max(.3, 1 - Math.max(0, t - 8) / 4);
    for (const f of flowers) {
      const bloom = Math.min(1, Math.max(.05, (now - f.delay) / 2.5)), s = f.size * 2 * bloom;
      g.save(); g.translate(f.x, f.y); g.rotate(Math.sin(now + f.phase) * .09);
      g.globalAlpha = dim * Math.min(1, .6 + .4 * f.depth + (start ? t / 20 : 0));
      g.drawImage(f.img, -s / 2, -s / 2, s, s); g.restore();
      if (f.delay < .5) dot(f.x + Math.cos(now + f.phase) * f.size, f.y + Math.sin(now * 1.3 + f.phase) * f.size * .6, 1.2, dim * .7);
      if (start && t > 2 + f.delay && t < 8.5 && Math.random() < dt * 160 / flowers.length)
        motes.push({ x: f.x, y: f.y, bx: f.x + R(-200, 200), by: f.y - R(100, H * .5), p: 0, v: R(.22, .4) });
    }
  }
  if (scene === "garden") {
    motes = motes.filter(m => m.p < 1);
    for (const m of motes) {
      m.p += dt * m.v * (1 + m.p * 1.5);   // accelerates near the centre
      for (let i = 0; i < 6; i++) {
        const p = Math.max(0, Math.min(1, m.p) - i * .018), q = 1 - p;
        dot(q * q * m.x + 2 * q * p * m.bx + p * p * cx, q * q * m.y + 2 * q * p * m.by + p * p * cy, 2 - i * .25, .9 - i * .14);
      }
    }
    if (t > 4) {
      const power = Math.min(1, (t - 4) / 6), r = 8 + power * 90;
      const glow = g.createRadialGradient(cx, cy, 0, cx, cy, r);
      glow.addColorStop(0, "#fff"); glow.addColorStop(1, "transparent");
      g.globalAlpha = power; g.fillStyle = glow; g.fillRect(cx - r, cy - r, r * 2, r * 2);
      if (t > 9) for (let i = 0; i < 90; i++) dot(cx + Math.cos(i) * (t - 9) * W, cy + Math.sin(i) * (t - 9) * W, 2, 1);
    }
    if (t > 10.3) playFilm();
  }
  if (scene === "wishes") for (let i = 0; i < 50; i++) {
    const p = (now * .04 + i / 50) % 1;
    dot(cx + Math.cos(i * 2.4) * p * W * .7, cy + Math.sin(i * 2.4) * p * H * .7, 1.4, Math.sin(p * 3.14) * .6);
  }
  if (scene === "wishes") flowers.forEach(f => { if (f.y < H * .9) return; g.globalAlpha = .45; g.drawImage(f.img, f.x - f.size, f.y - f.size + Math.sin(now + f.phase) * 3, f.size * 2, f.size * 2); });
  requestAnimationFrame(draw);
}
function playFilm() {
  scene = "film"; filmAt = performance.now() / 1000; film.currentTime = 0; film.classList.add("show");
  film.play().catch(() => { const b = $("#enter"); b.textContent = "Play the video"; b.hidden = false; b.onclick = () => { b.hidden = true; film.play(); }; });
}
$("#enter").onclick = () => {
  $("#enter").hidden = true;
  film.play().then(() => film.pause()).catch(() => {});   // unlocks sound on mobile
  start = performance.now() / 1000;
};
const finish = () => { film.classList.add("gone"); setTimeout(showWishes, 1800); };
film.onended = finish;
film.onerror = () => { if (start) finish(); };

let key = "", data = [], editing = null;
async function api(method = "GET", body, id) {
  const r = await fetch("/api/wishes" + (id ? "?id=" + id : ""), { method, headers: { "x-key": encodeURIComponent(key), "Content-Type": "application/json" }, body: body && JSON.stringify(body) });
  const out = await r.json().catch(() => ({ error: "The server did not respond." }));
  if (!r.ok) { if (r.status === 401) key = ""; throw new Error(out.error); }
  return out;
}
function el(tag, text, parent) { const e = document.createElement(tag); e.textContent = text; parent.append(e); return e; }
let shown = "";
async function load() {
  try {
    if (!key) key = prompt("Our secret passcode") || "";
    const out = await api();
    $("#heading").textContent = out.settings.heading; $("#message").textContent = out.settings.message;
    $("#note").textContent = out.wishes.length ? "" : "No wishes yet. Add the first one.";
    const stamp = JSON.stringify(out.wishes);
    if (stamp === shown) return;
    const before = Object.fromEntries(data.map(w => [w._id, w.status]));
    data = out.wishes; shown = stamp; $("#list").textContent = "";
    for (const w of data) {
      const card = el("article", "", $("#list"));
      card.className = w.status + (before[w._id] === "pending" && w.status === "completed" ? " fresh" : "");
      el("small", w.status === "completed" ? "✓ Completed ✦" : "✧ Pending", card);
      el("h3", w.title, card); el("p", w.description, card);
      el("small", [w.category, w.date].filter(Boolean).join(" · "), card); el("br", "", card);
      el("button", "Edit", card).onclick = () => open(w);
      el("button", "Delete", card).onclick = async () => { if (confirm("Let this wish go?")) await act("DELETE", null, w._id); };
    }
  } catch (e) { $("#note").textContent = e.message; }
}
async function act(method, body, id) { try { await api(method, body, id); await load(); } catch (e) { $("#note").textContent = e.message; } }
function open(w) {
  editing = w?._id; const f = $("#form"); f.reset();
  if (w) for (const n of ["title", "description", "category", "priority", "date"]) f.elements[n].value = w[n];
  $("#modal").returnValue = ""; $("#modal").showModal();
}
$("#add").onclick = () => open();
$("#modal").onclose = () => { if ($("#modal").returnValue === "save") { $("#note").textContent = "Sending to the stars…"; act(editing ? "PATCH" : "POST", Object.fromEntries(new FormData($("#form"))), editing); } };
function showWishes() {
  scene = "wishes"; film.hidden = true; $("#page").hidden = false; load();
  setInterval(() => { if (key && !document.hidden) load(); }, 8000);
}
addEventListener("resize", build); build(); requestAnimationFrame(draw);