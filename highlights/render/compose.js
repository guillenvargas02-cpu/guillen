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
    // Humo para volumen de luz (alfa)
    {
      const r = rng(11);
      const out = mk(1080, 1920), go = out.getContext('2d');
      [[18, 32, 60, 0.9], [36, 64, 26, 0.6], [72, 128, 12, 0.35]].forEach(([w, h, blur, a]) => {
        const s = mk(w, h), gs = s.getContext('2d');
        const id = gs.createImageData(w, h);
        for (let i = 0; i < id.data.length; i += 4) {
          id.data[i] = id.data[i + 1] = id.data[i + 2] = 255; id.data[i + 3] = Math.floor(r() * 255);
        }
        gs.putImageData(id, 0, 0);
        go.save(); go.globalAlpha = a; go.filter = `blur(${blur}px)`; go.imageSmoothingQuality = 'high';
        go.drawImage(s, -60, -60, 1200, 2040); go.restore();
      });
      tex.haze = out;
    }
    // Cono de luz (blanco cálido rosado), vertical: arriba estrecho, abajo ancho
    {
      const bw = 1000, bh = 4600, c = mk(bw, bh), g = c.getContext('2d');
      g.globalCompositeOperation = 'lighter';
      const layers = 7;
      for (let k = 0; k < layers; k++) {
        const f = 1 - k / layers;               // ancho relativo
        const top = 26 * f + 6, bot = (bw * 0.5 - 20) * f;
        const grad = g.createLinearGradient(0, 0, 0, bh);
        grad.addColorStop(0.0, 'rgba(255,240,248,0.34)');
        grad.addColorStop(0.18, 'rgba(255,232,244,0.20)');
        grad.addColorStop(0.55, 'rgba(255,228,242,0.10)');
        grad.addColorStop(1.0, 'rgba(255,228,242,0.0)');
        g.fillStyle = grad;
        g.beginPath();
        g.moveTo(bw / 2 - top, 0); g.lineTo(bw / 2 + top, 0);
        g.lineTo(bw / 2 + bot, bh); g.lineTo(bw / 2 - bot, bh); g.closePath();
        g.fill();
      }
      const c2 = mk(bw, bh), g2 = c2.getContext('2d');
      g2.filter = 'blur(22px)'; g2.drawImage(c, 0, 0);
      tex.beam = c2;
    }
    // Charco de luz (radial)
    {
      const s = 512, c = mk(s, s), g = c.getContext('2d');
      const grad = g.createRadialGradient(s / 2, s / 2, 0, s / 2, s / 2, s / 2);
      grad.addColorStop(0, 'rgba(255,238,247,0.85)');
      grad.addColorStop(0.35, 'rgba(255,226,241,0.42)');
      grad.addColorStop(0.7, 'rgba(255,214,235,0.12)');
      grad.addColorStop(1, 'rgba(255,214,235,0)');
      g.fillStyle = grad; g.fillRect(0, 0, s, s);
      tex.pool = c;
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
    // versiones rosadas (eco del reflector en el cierre sobre blanco)
    for (const k of ['beam', 'pool']) {
      const src = tex[k], c = mk(src.width, src.height), g = c.getContext('2d');
      g.drawImage(src, 0, 0);
      g.globalCompositeOperation = 'source-in';
      g.fillStyle = PINK; g.fillRect(0, 0, c.width, c.height);
      tex[k + 'Pink'] = c;
    }
    tex.beamLayer = mk(W, H);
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

  // ---------- intro: escenario ----------
  // Envolvente de un reflector que se enciende (clack): sube seco, sobrepico y parpadeo breve
  function lamp(d, i) {
    if (d < 0) return 0;
    let v = 1 - Math.exp(-d / 0.012);
    v *= 1 + 0.55 * Math.exp(-d / 0.08);
    if (d > 0.045 && d < 0.075) v *= 0.62;
    if (d > 0.11 && d < 0.13) v *= 0.85;
    v *= 1 + 0.025 * Math.sin(d * 31 + i * 1.7) + 0.015 * Math.sin(d * 77 + i);
    return v;
  }

  function beamSource(i) {
    const [cx] = letterCenter(i);
    return [cx + (cx - W / 2) * 0.42, -260];
  }

  function drawStage(t, boost) {
    const I = EDL.intro;
    ctx.fillStyle = '#060305';
    ctx.fillRect(0, 0, W, H);
    const lit = I.letters.map((T, i) => lamp(t - T, i) * boost);

    const bl = tex.beamLayer, b = bl.getContext('2d');
    b.setTransform(1, 0, 0, 1, 0, 0);
    b.globalCompositeOperation = 'source-over';
    b.clearRect(0, 0, W, H);
    b.globalCompositeOperation = 'lighter';
    const floorY = LY + LOGO.h * LS + 760;
    for (let i = 0; i < 5; i++) {
      const L = lit[i];
      if (L <= 0) continue;
      const [cx, cy] = letterCenter(i);
      const [sx, sy] = beamSource(i);
      const ang = Math.atan2(cx - sx, cy - sy);
      // cono: termina en el piso
      b.save();
      b.beginPath(); b.rect(0, 0, W, floorY); b.clip();
      b.translate(sx, sy); b.rotate(-ang);
      b.globalAlpha = clamp(0.78 * L, 0, 1);
      b.drawImage(tex.beam, -tex.beam.width / 2, 0);
      if (L > 1.28) { b.globalAlpha = clamp((L - 1.28) * 0.8, 0, 1); b.drawImage(tex.beam, -tex.beam.width / 2, 0); }
      b.restore();
      // charco en el fondo detrás de la letra
      const lw = letters[i].bbox.w * LS, lh = letters[i].bbox.h * LS;
      b.globalAlpha = clamp(0.5 * L, 0, 1);
      b.drawImage(tex.pool, cx - lw * 1.3, cy - lh * 2.0, lw * 2.6, lh * 4.0);
      // donde el haz toca el piso
      const k = (floorY - sy) / (cy - sy);
      const fx = sx + (cx - sx) * k;
      b.globalAlpha = clamp(0.42 * L, 0, 1);
      b.drawImage(tex.pool, fx - 560, floorY - 150, 1120, 300);
      // brillo de la lámpara en el borde superior
      b.globalAlpha = clamp(0.7 * L, 0, 1);
      b.drawImage(tex.pool, sx - 330, -330, 660, 520);
    }
    // volumen: el humo recorta el haz
    b.globalCompositeOperation = 'destination-out';
    b.globalAlpha = 0.62;
    const dx = (t * 38) % W, dy = (t * 22) % H;
    b.drawImage(tex.haze, -dx, -dy, W, H); b.drawImage(tex.haze, W - dx, -dy, W, H);
    b.drawImage(tex.haze, -dx, H - dy, W, H); b.drawImage(tex.haze, W - dx, H - dy, W, H);
    b.globalAlpha = 1;
    b.globalCompositeOperation = 'source-over';

    ctx.save();
    ctx.globalCompositeOperation = 'lighter';
    ctx.drawImage(bl, 0, 0);
    // polvo suspendido dentro de los haces
    for (let i = 0; i < 5; i++) {
      const L = lit[i];
      if (L <= 0) continue;
      const [cx, cy] = letterCenter(i);
      const [sx, sy] = beamSource(i);
      const ang = Math.atan2(cx - sx, cy - sy);
      const r = rng(100 + i);
      ctx.save();
      ctx.translate(sx, sy); ctx.rotate(-ang);
      for (let k = 0; k < 90; k++) {
        const s0 = r(), lat = r() * 2 - 1, ph = r() * 6.28, sz = 1.6 + r() * 3.4, sp = 0.4 + r();
        const y = ((s0 * 3300 + t * 55 * sp) % 3300) + 300;
        const half = 26 + (y / 4600) * (tex.beam.width * 0.5 - 20) * 0.75;
        const x = lat * half + 14 * Math.sin(t * 0.9 * sp + ph);
        const tw = 0.55 + 0.45 * Math.sin(t * 3.1 * sp + ph * 3);
        const a = clamp(L, 0, 1.4) * 0.55 * (1 - lat * lat) * tw * (1 - y / 4200);
        if (a <= 0.01) continue;
        ctx.globalAlpha = clamp(a, 0, 1);
        ctx.fillStyle = '#fff3f9';
        ctx.beginPath(); ctx.arc(x, y, sz, 0, 6.2832); ctx.fill();
      }
      ctx.restore();
    }
    ctx.restore();
    // letras: rosa plano, sin iluminar
    const on = [];
    I.letters.forEach((T, i) => { if (t >= T - 0.5 / FPS) on.push(i); });
    drawLogo(ctx, on);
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
    const e = s.ease === 'in' ? easeInCubic(u) : easeInOutSine(u) * 0.35 + u * 0.65;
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

  // ---------- cierre ----------
  function drawClose(t) {
    const C = EDL.close;
    paperFill(ctx);
    if (t < C.hit - 0.5 / FPS) return;
    const d = Math.max(0, t - C.hit);
    // aparición en el golpe: entra grande y se asienta, con estela breve
    const p = clamp(d / 0.55);
    const push = 1 + 0.03 * clamp(d / (EDL.total - C.hit));
    const s = (1 + 0.12 * (1 - easeOutExpo(p))) * push;
    drawWhiteLogo(ctx, t, s);
  }

  // ---------- cuadro ----------
  window.init = (edl, logo) => {
    EDL = edl; LOGO = logo; W = edl.width; H = edl.height; FPS = edl.fps;
    setupLogo();
    buildTextures();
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
        const a = clamp((t - (s.t1 - s.toWhite)) / s.toWhite);
        if (a > 0) { ctx.save(); ctx.globalAlpha = a * a; paperFill(ctx); ctx.restore(); }
      }
    }
    if (t < I.zoomEnd) drawZoomOverlay(t);
    return true;
  };
})();
