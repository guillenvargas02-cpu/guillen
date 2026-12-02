/* Highlights SOMOS — composición 4K vertical, determinista cuadro por cuadro.
 * window.init(edl, logo) prepara texturas; window.renderFrame(f) dibuja el cuadro f.
 * Todo depende solo de t = f / fps (sin azar ni reloj).
 */
(() => {
  const PINK = '#E4007C';
  const cv = document.getElementById('c');
  const ctx = cv.getContext('2d');
  let W, H, FPS, EDL, LOGO;
  let letters = [];         // {path, counter, bbox}
  let LS = 1, LX = 0, LY = 0; // escala y origen del logo en pantalla (pose base)
  const tex = {};

  // ---------- utilidades ----------
  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const easeOutExpo = u => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));
  const easeOutCubic = u => 1 - Math.pow(1 - u, 3);
  const easeInCubic = u => u * u * u;
  const easeInOutSine = u => -(Math.cos(Math.PI * u) - 1) / 2;
  function rng(seed) { // mulberry32
    let a = seed >>> 0;
    return () => {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function mk(w, h) { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; }

  // ---------- imágenes ----------
  const cache = new Map();
  async function img(url) {
    if (cache.has(url)) return cache.get(url);
    const im = new Image();
    im.src = url;
    await im.decode();
    cache.set(url, im);
    if (cache.size > 24) cache.delete(cache.keys().next().value);
    return im;
  }

  // ---------- logo ----------
  function bboxOf(d) {
    const n = d.match(/-?\d+\.?\d*/g).map(Number);
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let i = 0; i < n.length; i += 2) {
      x0 = Math.min(x0, n[i]); x1 = Math.max(x1, n[i]);
      y0 = Math.min(y0, n[i + 1]); y1 = Math.max(y1, n[i + 1]);
    }
    return { x0, x1, y0, y1, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2, w: x1 - x0, h: y1 - y0 };
  }
  function setupLogo() {
    letters = LOGO.letters.map(d => {
      const subs = d.split(/(?=M )/).map(s => s.trim()).filter(Boolean);
      let counter = null;
      if (subs.length > 1) {
        const bs = subs.map(bboxOf);
        const k = bs[0].w * bs[0].h < bs[1].w * bs[1].h ? 0 : 1;
        counter = { path: new Path2D(subs[k]), bbox: bs[k] };
      }
      return { path: new Path2D(d), counter, bbox: bboxOf(d) };
    });
    const logoW = 1720;
    LS = logoW / LOGO.w;
    LX = (W - logoW) / 2;
    LY = H * 0.5 - (LOGO.h * LS) / 2;
  }
  // centro de la letra i en pantalla (pose base)
  const letterCenter = i => [LX + letters[i].bbox.cx * LS, LY + letters[i].bbox.cy * LS];

  function drawLogo(c, which = [0, 1, 2, 3, 4], alpha = 1) {
    c.save();
    c.translate(LX, LY);
    c.scale(LS, LS);
    c.fillStyle = PINK;
    c.globalAlpha = alpha;
    for (const i of which) c.fill(letters[i].path);
    c.restore();
  }

  // ---------- texturas ----------
  function buildTextures() {
    // Papel: blanco con fibra muy sutil (se aplica en multiply)
    {
      const c = mk(1080, 1920), g = c.getContext('2d');
      const id = g.createImageData(1080, 1920), r = rng(7);
      for (let i = 0; i < id.data.length; i += 4) {
        const v = 255 - Math.floor(Math.pow(r(), 4) * 16);
        id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255;
      }
      g.putImageData(id, 0, 0);
      const c2 = mk(1080, 1920), g2 = c2.getContext('2d');
      g2.filter = 'blur(0.6px)'; g2.drawImage(c, 0, 0);
      tex.paper = c2;
    }
    // Viñeta para footage
    {
      const c = mk(W, H), g = c.getContext('2d');
      const grad = g.createRadialGradient(W / 2, H * 0.46, H * 0.22, W / 2, H * 0.5, H * 0.72);
      grad.addColorStop(0, 'rgba(0,0,0,0)');
      grad.addColorStop(1, 'rgba(0,0,0,0.42)');
      g.fillStyle = grad; g.fillRect(0, 0, W, H);
      tex.vignette = c;
    }
    // Destello de luz desde arriba (transiciones)
    {
      const c = mk(W, H), g = c.getContext('2d');
      const grad = g.createRadialGradient(W / 2, -H * 0.08, 0, W / 2, -H * 0.08, H * 1.05);
      grad.addColorStop(0, 'rgba(255,250,252,1)');
      grad.addColorStop(0.45, 'rgba(255,236,246,0.75)');
      grad.addColorStop(1, 'rgba(255,220,238,0.0)');
      g.fillStyle = grad; g.fillRect(0, 0, W, H);
      tex.flash = c;
    }
    tex.overlay = mk(W, H);
  }

  function paperFill(c, alpha = 1) {
    c.save();
    c.globalAlpha = alpha;
    c.fillStyle = '#ffffff';
    c.fillRect(0, 0, W, H);
    c.globalCompositeOperation = 'multiply';
    c.globalAlpha = alpha * 0.55;
    c.drawImage(tex.paper, 0, 0, W, H);
    c.restore();
  }

  // ---------- intro: letras que se encienden ----------
  // Cada letra se enciende como una luz: chispazo (on-off-on), destello de su propia luz
  // detrás y un pulso que se expande. El relleno de la letra siempre es rosa plano.
  function buildLetterLight() {
    tex.letterLight = letters.map((L, i) => {
      const pad = 420;
      const w = Math.ceil(L.bbox.w * LS + pad * 2), h = Math.ceil(L.bbox.h * LS + pad * 2);
      const ox = LX + L.bbox.x0 * LS - pad, oy = LY + L.bbox.y0 * LS - pad;
      const shape = mk(w, h), g = shape.getContext('2d');
      g.translate(-ox, -oy); g.translate(LX, LY); g.scale(LS, LS);
      g.fillStyle = PINK; g.fill(L.path);
      const blurred = (r) => { const c = mk(w, h), q = c.getContext('2d'); q.filter = `blur(${r}px)`; q.drawImage(shape, 0, 0); return c; };
      return { ox, oy, w, h, soft: blurred(110), mid: blurred(34), tight: blurred(9) };
    });
  }

  // envolvente de encendido: [visibilidad de la letra, intensidad de su luz]
  function power(d) {
    if (d < -0.5 / FPS) return [0, 0];
    const fr = Math.round(d * FPS);
    if (fr === 1) return [0, 0.06];             // parpadeo: se apaga un cuadro
    const light = 0.42 + 1.5 * Math.exp(-Math.max(0, d) / 0.13);
    return [1, light];
  }

  function drawLightGlow(c, i, light, scale = 1, alpha = 1) {
    const L = tex.letterLight[i];
    const [cx, cy] = letterCenter(i);
    c.save();
    c.translate(cx, cy); c.scale(scale, scale); c.translate(-cx, -cy);
    c.globalAlpha = clamp(alpha * light * 0.55); c.drawImage(L.soft, L.ox, L.oy);
    c.globalAlpha = clamp(alpha * light * 0.65); c.drawImage(L.mid, L.ox, L.oy);
    c.restore();
  }

  function drawStage(t, boost) {
    const I = EDL.intro;
    ctx.fillStyle = '#060305';
    ctx.fillRect(0, 0, W, H);
    const st = I.letters.map(T => power(t - T));
    // luz ambiental que las letras derraman sobre el fondo
    const amb = st.reduce((a, [, l]) => a + l, 0) / 5 * boost;
    if (amb > 0) {
      const g = ctx.createRadialGradient(W / 2, H / 2, 0, W / 2, H / 2, H * 0.55);
      g.addColorStop(0, `rgba(228,0,124,${clamp(0.20 * amb, 0, 0.5)})`);
      g.addColorStop(0.45, `rgba(228,0,124,${clamp(0.06 * amb, 0, 0.2)})`);
      g.addColorStop(1, 'rgba(228,0,124,0)');
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    }
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    I.letters.forEach((T, i) => {
      const [vis, light] = st[i];
      if (light <= 0) return;
      drawLightGlow(ctx, i, light * boost);
      // pulso que sale de la letra al encenderse
      const d = t - T;
      if (d >= 0 && d < 0.4) {
        const u = d / 0.4;
        const L = tex.letterLight[i];
        const [cx, cy] = letterCenter(i);
        const sc = 1 + 0.32 * easeOutCubic(u);
        ctx.save();
        ctx.translate(cx, cy); ctx.scale(sc, sc); ctx.translate(-cx, -cy);
        ctx.globalAlpha = clamp(0.9 * Math.pow(1 - u, 2)); ctx.drawImage(L.tight, L.ox, L.oy);
        ctx.restore();
      }
    });
    ctx.restore();
    // letras: rosa plano, misma forma; solo cambia si están encendidas
    I.letters.forEach((T, i) => {
      const [vis] = st[i];
      if (vis > 0) drawLogo(ctx, [i], vis);
    });
  }

  // ---------- footage ----------
  function shotAt(t) {
    for (const s of EDL.shots) if (t >= s.t0 && t < s.t1) return s;
    return null;
  }
  async function shotImage(s, t) {
    if (s.kind === 'video') {
      const n = s.frames;
      let k = Math.floor((t - s.t0) * FPS + 1e-4);
      k = clamp(k, 0, n - 1);
      return img(`../build/frames/${s.id}/${String(k + 1).padStart(4, '0')}.jpg`);
    }
    return img(`../build/photos/${s.src}.jpg`);
  }
  function zoomOf(s, t) {
    const u = clamp((t - s.t0) / (s.t1 - s.t0));
    const e = s.ease === 'in' ? easeInCubic(u) : s.ease === 'inout' ? easeInOutSine(u) : easeInOutSine(u) * 0.35 + u * 0.65;
    let z = lerp(s.z[0], s.z[1], e);
    if (s.punch && t >= s.punch[0]) {
      const v = clamp((t - s.punch[0]) / (s.t1 - s.punch[0]));
      z = lerp(s.punch[1], s.punch[2], v);
    }
    return z;
  }
  // dibuja la imagen cubriendo el rect (x,y,w,h) con zoom z alrededor del ancla
  function drawCover(c, im, x, y, w, h, z, ax = 0.5, ay = 0.5, ox = 0, oy = 0) {
    const base = Math.max(w / im.width, h / im.height);
    const s = base * z;
    const iw = im.width * s, ih = im.height * s;
    // ancla en coordenadas del rect
    const px = x + ax * w, py = y + ay * h;
    // posición sin zoom (centrada), luego zoom alrededor del ancla
    const cx0 = x + (w - im.width * base) / 2, cy0 = y + (h - im.height * base) / 2;
    let dx = px + (cx0 - px) * z + ox, dy = py + (cy0 - py) * z + oy;
    // nunca mostrar bordes
    dx = Math.min(x, Math.max(x + w - iw, dx));
    dy = Math.min(y, Math.max(y + h - ih, dy));
    c.drawImage(im, dx, dy, iw, ih);
  }
  function blurDraw(c, fn, off, vel, samples = 7) {
    if (Math.abs(vel) < 2) { fn(off); return; }
    for (let k = 0; k < samples; k++) {
      c.globalAlpha = 1 / (k + 1);
      fn(off + vel * (k / (samples - 1) - 0.5));
    }
    c.globalAlpha = 1;
  }

  async function drawFullShot(s, t, ox = 0, vel = 0) {
    const tt = clamp(t, s.t0, s.t1 - 0.5 / FPS);
    const im = await shotImage(s, tt);
    let z = zoomOf(s, tt);
    if (s.id === 'S01' && tt < 3.6) z *= lerp(1.32, 1.0, easeOutCubic(clamp((tt - 3.0) / 0.6)));
    const [ax, ay] = s.anchor || [0.5, 0.5];
    const base = Math.max(W / im.width, H / im.height) * z;
    const iw = im.width * base, ih = im.height * base;
    const px = ax * W, py = ay * H;
    let dx = px + ((W - im.width * base / z) / 2 - px) * z, dy = py + ((H - im.height * base / z) / 2 - py) * z;
    dx = Math.min(0, Math.max(W - iw, dx));
    dy = Math.min(0, Math.max(H - ih, dy));
    blurDraw(ctx, o => ctx.drawImage(im, dx + o, dy, iw, ih), ox, vel, Math.abs(vel) > 2 ? 26 : 1);
    ctx.save(); ctx.translate(ox, 0); ctx.drawImage(tex.vignette, 0, 0); ctx.restore();
  }

  // barrido (whip pan) entre dos tomas: ambas se desplazan juntas con desenfoque
  const WHIP_PRE = 0.14, WHIP_POST = 0.16;
  function whipAt(t) {
    for (let k = 1; k < EDL.shots.length; k++) {
      const B = EDL.shots[k];
      if (B.whip && t >= B.t0 - WHIP_PRE && t < B.t0 + WHIP_POST) return [EDL.shots[k - 1], B];
    }
    return null;
  }
  async function drawWhip(A, B, t) {
    const d = WHIP_PRE + WHIP_POST;
    const ease = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
    const u = clamp((t - (B.t0 - WHIP_PRE)) / d);
    const X = B.whip * W * ease(u);
    const du = 1 / (d * FPS);
    const v = B.whip * W * (ease(clamp(u + du / 2)) - ease(clamp(u - du / 2)));
    await drawFullShot(A, t, -X, -v * 0.9);
    ctx.save();
    ctx.beginPath();
    if (B.whip > 0) ctx.rect(W - X - 2, 0, W, H); else ctx.rect(0, 0, -X + 2, H);
    ctx.clip();
    await drawFullShot(B, t, -X + B.whip * W, -v * 0.9);
    ctx.restore();
  }

  // paneles (tríptico / split) sobre blanco
  async function drawPanels(s, t) {
    paperFill(ctx);
    const ims = await Promise.all(s.srcs.map(n => img(`../build/photos/${n}.jpg`)));
    const gap = 36;
    const hs = ims.map(im => W * im.height / im.width);
    const total = hs.reduce((a, b) => a + b, 0) + gap * (ims.length - 1);
    let y = (H - total) / 2;
    const u = clamp((t - s.t0) / (s.t1 - s.t0));
    ims.forEach((im, i) => {
      const h = hs[i];
      const tin = s.ins[i];
      if (t >= tin - 0.5 / FPS) {
        const p = clamp((t - tin) / 0.24);
        const dir = i % 2 === 0 ? -1 : 1;
        const e = easeOutExpo(p);
        const off = dir * W * (1 - e);
        const vel = dir * W * 10 * Math.log(2) * Math.pow(2, -10 * p) / (0.24 * FPS) * (p < 1 ? 1 : 0);
        ctx.save();
        ctx.beginPath(); ctx.rect(0, y, W, h); ctx.clip();
        const z = 1.08 + 0.06 * u;
        const drift = (i % 2 === 0 ? 1 : -1) * W * 0.03 * (u - 0.5);
        blurDraw(ctx, o => drawCover(ctx, im, o, y, W, h, z, 0.5, 0.5, drift, 0), off, -vel * 0.6, 14);
        ctx.restore();
      }
      y += h + gap;
    });
  }

  function flashAt(t, t0, strength = 0.7, tau = 0.075) {
    const d = t - t0;
    if (d < 0 || d > 0.4) return;
    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = clamp(strength * Math.exp(-d / tau));
    ctx.drawImage(tex.flash, 0, 0);
    ctx.restore();
  }

  // ---------- intro: luz total y zoom a través de la O ----------
  function drawWhiteLogo(c, t, scale, cxp = W / 2, cyp = H / 2) {
    c.save();
    c.translate(cxp, cyp); c.scale(scale, scale); c.translate(-W / 2, -H / 2);
    drawLogo(c);
    c.restore();
  }

  function drawZoomOverlay(t) {
    const I = EDL.intro;
    const u = clamp((t - I.zoomStart) / (I.zoomEnd - I.zoomStart));
    const sBase = 1 + 0.03;                       // donde quedó el empuje lento
    const sEnd = 70;
    const e = Math.pow(u, 2.4);
    const s = Math.exp(Math.log(sBase) + (Math.log(sEnd) - Math.log(sBase)) * e);
    const oi = 3; // segunda O
    const cb = letters[oi].counter.bbox;
    const ocx = LX + cb.cx * LS, ocy = LY + cb.cy * LS;
    // el centro del hueco viaja al centro del cuadro mientras crece
    const m = easeOutCubic(clamp(u * 1.4));
    const px = lerp(W / 2, ocx, m), py = lerp(H / 2, ocy, m);
    const ov = tex.overlay, o = ov.getContext('2d');
    o.setTransform(1, 0, 0, 1, 0, 0);
    o.globalCompositeOperation = 'source-over';
    o.clearRect(0, 0, W, H);
    paperFill(o);
    // transformación: punto (ocx,ocy) -> (px,py) con escala s
    const A = (c) => { c.translate(px, py); c.scale(s, s); c.translate(-ocx, -ocy); };
    o.save(); A(o);
    o.globalCompositeOperation = 'destination-out';
    o.translate(LX, LY); o.scale(LS, LS);
    o.fill(letters[oi].counter.path);
    o.restore();
    o.save(); A(o);
    o.globalCompositeOperation = 'source-over';
    drawLogo(o);
    o.restore();
    ctx.drawImage(ov, 0, 0);
  }

  // ---------- textos de contexto (sobre el footage) ----------
  const TX = { x: 170, maxW: 1820, bottom: 2840 };
  function fontFor(L) {
    if (L.kind === 'tag') return `700 ${L.size}px Hind`;
    return `800 ${L.size}px FiraC`;
  }
  function fitLine(L) {
    ctx.save();
    let size = L.size;
    // la etiqueta lleva espaciado entre letras: se mide igual que se dibuja (sin el espacio final)
    const measure = () => {
      ctx.font = fontFor({ ...L, size });
      const ls = L.kind === 'tag' ? Math.round(size * 0.08) : 0;
      if ('letterSpacing' in ctx) ctx.letterSpacing = `${ls}px`;
      return ctx.measureText(L.text).width - ls;
    };
    let w = measure();
    const limit = TX.maxW - (L.kind === 'plain' ? 0 : 80);
    if (w > limit) { size = Math.floor(size * limit / w); w = measure(); }
    ctx.restore();
    return { ...L, size, w };
  }
  function pinPath(c, x, y, h) {
    // marcador de ubicación simple
    const r = h * 0.32;
    c.beginPath();
    c.arc(x, y - h + r, r, Math.PI * 0.82, Math.PI * 2.18);
    c.lineTo(x, y);
    c.closePath();
    c.moveTo(x + r * 0.42, y - h + r);
    c.arc(x, y - h + r, r * 0.42, 0, Math.PI * 2, true);
  }

  function drawTextBlock(b, t) {
    if (t < b.t0 - 0.5 / FPS || t > b.t1 + 0.6) return;
    const lines = b.lines.map(fitLine);
    // degradado inferior para legibilidad
    const sa = clamp((t - b.t0) / 0.3) * (1 - clamp((t - b.t1 - 0.1) / 0.4));
    if (sa > 0) {
      const g = ctx.createLinearGradient(0, 1650, 0, H);
      g.addColorStop(0, 'rgba(0,0,0,0)');
      g.addColorStop(0.55, `rgba(0,0,0,${0.42 * sa})`);
      g.addColorStop(1, `rgba(0,0,0,${0.62 * sa})`);
      ctx.fillStyle = g; ctx.fillRect(0, 1650, W, H - 1650);
    }
    // apilar de abajo hacia arriba
    const geo = [];
    let y = TX.bottom;
    for (let i = lines.length - 1; i >= 0; i--) {
      const L = lines[i];
      const asc = L.size * (L.kind === 'tag' ? 0.72 : 0.74), desc = L.size * (L.kind === 'tag' ? 0.22 : 0.2);
      const padY = L.kind === 'box' ? L.size * 0.13 : L.kind === 'tag' ? L.size * 0.42 : 0;
      const base = y - desc - padY;
      geo[i] = { L, base, top: base - asc - padY, bot: base + desc + padY };
      y = geo[i].top - (L.kind === 'plain' ? L.size * 0.07 : L.size * 0.1) - (i > 0 && lines[i - 1].kind === 'tag' ? 70 : 0);
    }
    geo.forEach((G, i) => {
      const L = G.L;
      const ti = b.t0 + i * (b.stagger ?? 0.12);
      const to = b.t1 + i * 0.05;
      if (t < ti - 0.5 / FPS) return;
      const eIn = easeOutExpo(clamp((t - ti) / 0.5));
      const eOut = easeInCubic(clamp((t - to) / 0.28));
      if (eOut >= 1) return;
      const lh = G.bot - G.top;
      const padX = L.kind === 'tag' ? L.size * 0.55 : L.kind === 'box' ? L.size * 0.2 : 0;
      const pin = L.kind === 'tag' ? L.size * 0.9 : 0;
      const bw = L.w + padX * 2 + pin;
      const x0 = TX.x;
      ctx.save();
      // caja rosa: se barre de izquierda a derecha y sale hacia la derecha
      if (L.kind !== 'plain') {
        const ew = easeOutExpo(clamp((t - (ti - 0.05)) / 0.4));
        const bx = x0 + bw * eOut, bwid = bw * ew * (1 - eOut);
        ctx.fillStyle = PINK;
        ctx.beginPath();
        if (L.kind === 'tag') ctx.roundRect(bx, G.top, bwid, lh, lh / 2); else ctx.rect(bx, G.top, bwid, lh);
        ctx.fill();
      }
      // texto: sube desde una máscara
      ctx.beginPath(); ctx.rect(0, G.top - 6, W, lh + 12); ctx.clip();
      const dy = (1 - eIn) * lh * 1.05 - eOut * lh * 1.05;
      ctx.translate(0, dy);
      ctx.fillStyle = '#ffffff';
      if (L.kind === 'plain') { ctx.shadowColor = 'rgba(0,0,0,0.5)'; ctx.shadowBlur = 40; ctx.shadowOffsetY = 6; }
      if (L.kind === 'tag') {
        ctx.fillStyle = '#ffffff';
        pinPath(ctx, x0 + padX + pin * 0.32, G.base + L.size * 0.08, L.size * 0.86);
        ctx.fill('evenodd');
        ctx.font = fontFor(L);
        if ('letterSpacing' in ctx) ctx.letterSpacing = `${Math.round(L.size * 0.08)}px`;
        ctx.fillText(L.text, x0 + padX + pin, G.base);
      } else {
        ctx.font = fontFor(L);
        ctx.fillText(L.text, x0 + padX, G.base);
      }
      ctx.restore();
    });
  }

  // ---------- cierre: "Porque juntos SOMOS" -> "SOMOS Miguel Hidalgo" -> SOMOS ----------
  // El logo SOMOS entra una sola vez y se queda hasta el final; las frases entran y salen a su alrededor.
  const easeInOutCubic = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);

  // texto que entra subiendo desde una máscara y sale (dirOut: -1 hacia arriba, 1 hacia abajo)
  function maskedText(c, text, x, base, size, tIn, tOut, dirOut, t) {
    if (t < tIn - 0.5 / FPS) return;
    const eIn = easeOutExpo(clamp((t - tIn) / 0.5));
    const eOut = tOut == null ? 0 : easeInCubic(clamp((t - tOut) / 0.26));
    if (eOut >= 1) return;
    c.save();
    c.beginPath(); c.rect(0, base - size * 1.02, W, size * 1.34); c.clip();
    c.fillText(text, x, base + (1 - eIn) * size * 1.2 + dirOut * eOut * size * 1.25);
    c.restore();
  }

  function drawClose(t) {
    const C = EDL.close;
    paperFill(ctx);
    if (t < C.porque - 0.5 / FPS) return;
    const LH = LOGO.h * LS;
    // bloque "SOMOS + Miguel Hidalgo" (logotipo local): el logo sube un poco para centrar el conjunto
    const up = 150;
    const m1 = easeInOutCubic(clamp((t - (C.mh - 0.05)) / 0.5));
    const m2 = easeInOutCubic(clamp((t - (C.final - 0.26)) / 0.26));
    const S = C.socials || [];
    const lift = S.length ? 300 * easeInOutCubic(clamp((t - (S[0].t - 0.42)) / 0.55)) : 0;
    const cy = H / 2 - up * m1 * (1 - m2) - lift;
    // escala del logo: llegada, empujes del ta-ta y golpe final
    let sc = 1, sx = 0, sy = 0;
    if (t >= C.somos1 - 0.5 / FPS) sc += 0.1 * (1 - easeOutExpo(clamp((t - C.somos1) / 0.45)));
    for (const h of C.ta) if (t >= h - 0.5 / FPS) sc += 0.03 * Math.exp(-Math.max(0, t - h) / 0.07);
    if (t >= C.final - 0.5 / FPS) {
      const e = Math.max(0, t - C.final);
      sc += 0.12 * (1 - easeOutExpo(clamp(e / 0.5)));
      sc *= 1 + 0.02 * clamp(e / (EDL.total - C.final));
      const A = 26 * Math.exp(-e / 0.07);
      sx = A * Math.sin(e * 95); sy = A * 0.6 * Math.cos(e * 120);
    }
    ctx.save();
    ctx.translate(sx, sy);
    ctx.fillStyle = PINK;
    // "Porque juntos" (itálica rosa) sobre el logo; sale hacia arriba cuando entra "Miguel Hidalgo"
    {
      const size = 200;
      ctx.font = `600 italic ${size}px FiraC`;
      const w1 = ctx.measureText('Porque ').width, w2 = ctx.measureText('juntos').width;
      const x = (W - (w1 + w2)) / 2, base = cy - LH / 2 - 190;
      maskedText(ctx, 'Porque', x, base, size, C.porque, C.mh - 0.14, -1, t);
      maskedText(ctx, 'juntos', x + w1, base, size, C.juntos, C.mh - 0.10, -1, t);
    }
    // SOMOS: se queda hasta el final
    if (t >= C.somos1 - 0.5 / FPS) drawWhiteLogo(ctx, t, sc, W / 2, cy);
    // "Miguel Hidalgo": en el manual Bernino Narrow Extrabold (aquí Fira Sans Condensed), rosa cívico,
    // altura x = 0.38 del logo y separación de 1.5 veces la altura x (pág. 59)
    {
      const xh = 0.38 * LH, size = Math.round(xh / 0.527);
      ctx.font = `800 ${size}px FiraC`;
      ctx.textAlign = 'center';
      const base = cy + LH / 2 + 1.5 * xh + xh;
      maskedText(ctx, 'Miguel Hidalgo', W / 2, base, size, C.mh, C.final - 0.24, 1, t);
      ctx.textAlign = 'left';
    }
    ctx.restore();
    if (S.length && t >= S[0].t - 0.5 / FPS) drawSocials(t, cy + LH / 2 + 230);
  }

  // redes sociales de la cortinilla final: aparecen una por una (ícono + usuario), bloque centrado
  function drawSocials(t, top) {
    const S = EDL.close.socials;
    const icon = 132, gap = 44, rowH = 178, size = 96;
    ctx.save();
    ctx.font = `600 ${size}px Hind`;
    const tw = Math.max(...S.map(it => ctx.measureText(it.handle).width));
    const x0 = (W - (icon + gap + tw)) / 2;
    S.forEach((it, i) => {
      const d = t - it.t;
      if (d < -0.5 / FPS) return;
      const y = top + i * rowH;
      const e = easeOutExpo(clamp(d / 0.45));
      // ícono: crece desde el centro con un leve rebote
      const u = clamp(d / 0.32);
      const k = u < 1 ? 1 + 2.2 * Math.pow(u - 1, 3) + 1.2 * Math.pow(u - 1, 2) : 1;
      const sc = clamp(k, 0, 1.2);
      ctx.save();
      ctx.globalAlpha = clamp(d / 0.08);
      ctx.translate(x0 + icon / 2, y + icon / 2); ctx.scale(sc, sc);
      ctx.drawImage(tex.social[it.icon], -icon / 2, -icon / 2, icon, icon);
      ctx.restore();
      // usuario: entra desde la izquierda dentro de una máscara
      ctx.save();
      ctx.beginPath(); ctx.rect(x0 + icon + gap * 0.6, y - 20, tw + 200, icon + 40); ctx.clip();
      ctx.fillStyle = '#1a1a1a';
      ctx.textBaseline = 'middle';
      ctx.fillText(it.handle, x0 + icon + gap - (1 - e) * 180, y + icon / 2 + size * 0.06);
      ctx.restore();
    });
    ctx.restore();
  }

  // ---------- cuadro ----------
  window.init = async (edl, logo) => {
    EDL = edl; LOGO = logo; W = edl.width; H = edl.height; FPS = edl.fps;
    await Promise.all(['800 100px FiraC', '700 100px FiraC', '500 100px FiraC', 'italic 800 100px FiraC',
      'italic 600 100px FiraC', '700 100px Hind', '500 100px Hind', '400 100px Hind'].map(f => document.fonts.load(f)));
    setupLogo();
    buildTextures();
    buildLetterLight();
    tex.social = {};
    for (const it of EDL.close.socials || []) tex.social[it.icon] = await img(`../assets/brand/social/${it.icon}.png`);
    return true;
  };

  window.renderFrame = async (f) => {
    const t = f / FPS;
    const I = EDL.intro, C = EDL.close;
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.globalAlpha = 1;
    ctx.globalCompositeOperation = 'source-over';

    if (t < I.zoomStart) {
      if (t < I.flood + 0.2) {
        // anticipación: los haces crecen justo antes del golpe
        let boost = 1;
        if (t > I.flood - 0.18) boost = 1 + 1.4 * Math.pow(clamp((t - (I.flood - 0.18)) / 0.18), 2);
        drawStage(t, boost);
      }
      if (t >= I.flood - 0.5 / FPS) {
        const w = easeOutCubic(clamp((t - I.flood) / 0.12));
        ctx.save(); ctx.globalAlpha = Math.max(w, 0.85); paperFill(ctx); ctx.restore();
        if (w < 1) { ctx.save(); ctx.globalAlpha = 1 - w; ctx.globalCompositeOperation = 'lighter'; ctx.drawImage(tex.flash, 0, 0); ctx.restore(); }
        const s = 1 + 0.03 * easeOutCubic(clamp((t - I.flood) / (I.zoomStart - I.flood)));
        drawWhiteLogo(ctx, t, s);
      }
      return true;
    }
    if (t >= C.white) { drawClose(t); return true; }

    const s = shotAt(t);
    const wp = whipAt(t);
    if (wp) await drawWhip(wp[0], wp[1], t);
    if (s) {
      if (wp) { /* ya dibujado */ }
      else if (s.kind === 'video' || s.kind === 'photo') await drawFullShot(s, t);
      else await drawPanels(s, t);
      if (s.flash) flashAt(t, s.t0);
      if (s.punch) flashAt(t, s.punch[0], 0.45, 0.06);
      if (s.toWhite) {
        // disolución luminosa a blanco: la luz crece, destella en el golpe y se asienta en blanco
        const u = clamp((t - (s.t1 - s.toWhite)) / s.toWhite);
        const a = u * u * (3 - 2 * u);
        if (a > 0) {
          let glow = a * 0.75;
          if (s.bloomAt) glow += 0.6 * Math.exp(-Math.pow((t - s.bloomAt) / 0.06, 2));
          ctx.save();
          ctx.globalCompositeOperation = 'lighter'; ctx.globalAlpha = clamp(glow); ctx.drawImage(tex.flash, 0, 0);
          ctx.globalCompositeOperation = 'source-over'; paperFill(ctx, Math.pow(a, 1.6));
          ctx.restore();
        }
      }
    }
    for (const b of EDL.texts || []) drawTextBlock(b, t);
    if (t < I.zoomEnd) drawZoomOverlay(t);
    return true;
  };
})();
