/* Cortinillas SOMOS: 6 efectos de luz neón × 2 fondos. Deterministas cuadro por cuadro.
 * Fondo blanco: logotipo rosa (uso oficial). Fondo rosa: logotipo dentro de la pleca blanca (manual pág. 16-18).
 * El relleno de las letras y de la pleca nunca cambia de color ni de textura: la luz vive alrededor o detrás.
 */
(() => {
  const PINK = '#E4007C';
  const cv = document.getElementById('c');
  const ctx = cv.getContext('2d');
  const W = 2160, H = 3840, FPS = 30;
  let LOGO, letters = [], tex = {};
  let cfg = { variant: 1, bg: 'blanco' };

  const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
  const lerp = (a, b, u) => a + (b - a) * u;
  const easeOutExpo = u => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * u));
  const easeOutCubic = u => 1 - Math.pow(1 - u, 3);
  const easeInOutCubic = u => (u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2);
  const mk = (w, h) => { const c = document.createElement('canvas'); c.width = w; c.height = h; return c; };
  function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

  // ---------- geometría ----------
  let S = 1, LX = 0, LY = 0, PW = 0, PH = 0, PX = 0, PY = 0;
  function bboxOf(d) {
    const n = d.match(/-?\d+\.?\d*/g).map(Number);
    let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9;
    for (let i = 0; i < n.length; i += 2) { x0 = Math.min(x0, n[i]); x1 = Math.max(x1, n[i]); y0 = Math.min(y0, n[i + 1]); y1 = Math.max(y1, n[i + 1]); }
    return { x0, x1, y0, y1, w: x1 - x0, h: y1 - y0, cx: (x0 + x1) / 2, cy: (y0 + y1) / 2 };
  }
  function layout() {
    letters = LOGO.letters.map(d => ({ d, path: new Path2D(d), bb: bboxOf(d) }));
    const pink = cfg.bg === 'rosa';
    const logoW = pink ? 1240 : 1560;
    S = logoW / LOGO.w;
    LX = (W - logoW) / 2; LY = H / 2 - LOGO.h * S / 2;
    // pleca: margen lateral = ancho de la S, margen vertical ≈ 0.56 de la altura del logo (pág. 18)
    const sw = letters[0].bb.w * S;
    PW = logoW + 2 * sw; PH = LOGO.h * S * (1 + 2 * 0.56);
    PX = (W - PW) / 2; PY = H / 2 - PH / 2;
  }
  const pillPath = (grow = 0) => { const p = new Path2D(); p.roundRect(PX - grow, PY - grow, PW + 2 * grow, PH + 2 * grow, PH / 2 + grow); return p; };

  // ---------- capas de dibujo ----------
  function bg(c) {
    c.fillStyle = cfg.bg === 'rosa' ? PINK : '#ffffff';
    c.fillRect(0, 0, W, H);
    // textura de papel solo en el blanco; el rosa queda plano y exacto (#E4007C)
    if (cfg.bg !== 'rosa') { c.save(); c.globalCompositeOperation = 'multiply'; c.globalAlpha = 0.5; c.drawImage(tex.paper, 0, 0, W, H); c.restore(); }
  }
  function letterSet(c, which, alpha = 1) {
    c.save(); c.globalAlpha = alpha; c.translate(LX, LY); c.scale(S, S); c.fillStyle = PINK;
    for (const i of which) c.fill(letters[i].path);
    c.restore();
  }
  function pill(c, alpha = 1) { c.save(); c.globalAlpha = alpha; c.fillStyle = '#ffffff'; c.fill(pillPath()); c.restore(); }
  // la marca completa según el fondo
  function mark(c, alpha = 1) { if (cfg.bg === 'rosa') pill(c, alpha); letterSet(c, [0, 1, 2, 3, 4], alpha); }
  // con zoom alrededor del centro
  function withScale(c, s, fn) { c.save(); c.translate(W / 2, H / 2); c.scale(s, s); c.translate(-W / 2, -H / 2); fn(); c.restore(); }

  // color de la luz: rosa sobre blanco, blanco sobre rosa
  const glowColor = () => (cfg.bg === 'rosa' ? '#ffffff' : PINK);
  const glowOp = () => (cfg.bg === 'rosa' ? 'lighter' : 'source-over');

  // halo (luz detrás) de una figura: se dibuja la figura en un lienzo y se desenfoca
  const halo = mk(W, H), hctx = halo.getContext('2d');
  function drawHalo(shapeFn, intensity, radii = [26, 90], color = glowColor()) {
    if (intensity <= 0.002) return;
    hctx.setTransform(1, 0, 0, 1, 0, 0); hctx.clearRect(0, 0, W, H);
    hctx.save(); hctx.fillStyle = color; hctx.strokeStyle = color; shapeFn(hctx); hctx.restore();
    ctx.save(); ctx.globalCompositeOperation = glowOp();
    radii.forEach((r, k) => {
      ctx.filter = `blur(${r}px)`;
      ctx.globalAlpha = clamp(intensity * (k === 0 ? 0.55 : 0.45));
      ctx.drawImage(halo, 0, 0);
    });
    ctx.filter = 'none'; ctx.restore();
  }
  // trazo neón: núcleo fino + resplandor
  function neonStroke(pathFn, width, intensity, color = glowColor()) {
    if (intensity <= 0.002) return;
    hctx.setTransform(1, 0, 0, 1, 0, 0); hctx.clearRect(0, 0, W, H);
    hctx.save(); hctx.strokeStyle = color; hctx.lineCap = 'round'; hctx.lineJoin = 'round'; pathFn(hctx, width); hctx.restore();
    ctx.save(); ctx.globalCompositeOperation = glowOp();
    ctx.filter = 'blur(40px)'; ctx.globalAlpha = clamp(0.55 * intensity); ctx.drawImage(halo, 0, 0);
    ctx.filter = 'blur(12px)'; ctx.globalAlpha = clamp(0.7 * intensity); ctx.drawImage(halo, 0, 0);
    ctx.filter = 'none'; ctx.globalAlpha = clamp(intensity); ctx.drawImage(halo, 0, 0);
    ctx.restore();
  }
  // longitud de cada trazo (para dibujarlo progresivamente)
  const lenCache = {};
  function pathLen(d) {
    if (lenCache[d]) return lenCache[d];
    const p = document.createElementNS('http://www.w3.org/2000/svg', 'path'); p.setAttribute('d', d);
    return (lenCache[d] = p.getTotalLength());
  }
  const pillD = () => `M ${PX + PH / 2} ${PY} L ${PX + PW - PH / 2} ${PY} A ${PH / 2} ${PH / 2} 0 0 1 ${PX + PW - PH / 2} ${PY + PH} L ${PX + PH / 2} ${PY + PH} A ${PH / 2} ${PH / 2} 0 0 1 ${PX + PH / 2} ${PY} Z`;

  // ---------- variantes ----------
  const V = {};

  // 1) Encendido: cada letra prende con un chispazo (on-off-on) y su halo se apaga después
  V[1] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    const T = [0.32, 0.5, 0.68, 0.86, 1.04];
    if (pink) {
      const p = clamp((t - 0.1) / 0.22);
      drawHalo(c => c.fill(pillPath()), 0.9 * Math.exp(-Math.max(0, t - 0.32) / 0.35) * p);
      const hw = (PW / 2 + 10) * easeOutExpo(p);
      if (hw > 0) { ctx.save(); ctx.beginPath(); ctx.rect(W / 2 - hw, 0, 2 * hw, H); ctx.clip(); pill(ctx); ctx.restore(); }
    }
    const on = [];
    T.forEach((Ti, i) => {
      const fr = Math.round((t - Ti) * FPS);
      if (t < Ti - 0.5 / FPS || fr === 1) return;
      on.push(i);
      const d = Math.max(0, t - Ti);
      const I = (0.35 + 1.1 * Math.exp(-d / 0.16)) * (1 - clamp((t - 1.6) / 0.6));
      drawHalo(c => { c.translate(LX, LY); c.scale(S, S); c.fill(letters[i].path); }, I, [18, 70], PINK);
    });
    letterSet(ctx, on);
  };

  // 2) Trazo de neón: el contorno se dibuja con luz; luego aparece el relleno y el trazo se apaga
  V[2] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    const fillT = pink ? 1.25 : 1.3;
    const fade = 1 - clamp((t - fillT) / 0.35);
    if (pink) {
      const p = easeInOutCubic(clamp((t - 0.15) / 0.95));
      const L = pathLen(pillD());
      neonStroke((c, w) => { c.lineWidth = w; c.setLineDash([L * p, L]); c.stroke(new Path2D(pillD())); }, 9, fade);
      if (t >= fillT - 0.2) pill(ctx);
      if (t >= fillT) letterSet(ctx, [0, 1, 2, 3, 4]);
    } else {
      neonStroke((c, w) => {
        c.translate(LX, LY); c.scale(S, S); c.lineWidth = w / S;
        letters.forEach((L, i) => {
          const p = easeInOutCubic(clamp((t - 0.15 - i * 0.07) / 0.85));
          const len = pathLen(L.d);
          c.setLineDash([len * p, len]); c.stroke(L.path);
        });
      }, 9, fade);
      if (t >= fillT - 0.5 / FPS) letterSet(ctx, [0, 1, 2, 3, 4]);
    }
  };

  // 3) Barrido: una barra de luz recorre de izquierda a derecha y va dejando el logotipo
  V[3] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    const x0 = (pink ? PX : LX) - 180, x1 = W - x0;
    const u = easeInOutCubic(clamp((t - 0.25) / 1.05));
    const bx = lerp(x0, x1, u);
    ctx.save(); ctx.beginPath(); ctx.rect(0, 0, bx, H); ctx.clip(); mark(ctx); ctx.restore();
    const I = clamp((t - 0.2) / 0.1) * (1 - clamp((t - 1.3) / 0.3));
    const bh = (pink ? PH : LOGO.h * S) * 1.7;
    neonStroke((c, w) => {
      const g = c.createLinearGradient(0, H / 2 - bh / 2, 0, H / 2 + bh / 2);
      g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.25, glowColor()); g.addColorStop(0.75, glowColor()); g.addColorStop(1, 'rgba(0,0,0,0)');
      c.fillStyle = g; c.fillRect(bx - w / 2, H / 2 - bh / 2, w, bh);
    }, 12, I);
  };

  // 4) Eco de contornos: tres contornos de luz convergen hacia el logotipo y lo encienden
  V[4] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    const starts = [0.15, 0.32, 0.49], dur = 0.7, fillT = 1.12;
    starts.forEach((t0, k) => {
      const u = clamp((t - t0) / dur);
      if (u <= 0 || u >= 1) return;
      const s = lerp(1.55 - k * 0.12, 1.0, easeOutCubic(u));
      const a = Math.sin(Math.PI * u) * 0.9;
      neonStroke((c, w) => {
        c.translate(W / 2, H / 2); c.scale(s, s); c.translate(-W / 2, -H / 2);
        if (pink) { c.lineWidth = w / s; c.stroke(pillPath()); }
        else { c.translate(LX, LY); c.scale(S, S); c.lineWidth = w / (S * s); letters.forEach(L => c.stroke(L.path)); }
      }, 6, a);
    });
    if (t >= fillT - 0.5 / FPS) {
      const d = Math.max(0, t - fillT);
      drawHalo(c => (pink ? c.fill(pillPath()) : (c.translate(LX, LY), c.scale(S, S), letters.forEach(L => c.fill(L.path)))),
        0.85 * Math.exp(-d / 0.3));
      mark(ctx);
    }
  };

  // 5) Rendija de luz: una línea crece desde el centro y se abre en vertical descubriendo el logotipo
  V[5] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    const full = (pink ? PH : LOGO.h * S) * 1.25;
    const halfW = ((pink ? PW : LOGO.w * S) / 2 + 160) * easeOutExpo(clamp((t - 0.15) / 0.45));
    const open = easeInOutCubic(clamp((t - 0.6) / 0.55));
    const hh = full / 2 * open;
    if (hh > 0) { ctx.save(); ctx.beginPath(); ctx.rect(0, H / 2 - hh, W, 2 * hh); ctx.clip(); mark(ctx); ctx.restore(); }
    const I = clamp((t - 0.15) / 0.08) * (1 - clamp((t - 1.15) / 0.3));
    neonStroke((c, w) => {
      const g = c.createLinearGradient(W / 2 - halfW, 0, W / 2 + halfW, 0);
      g.addColorStop(0, 'rgba(0,0,0,0)'); g.addColorStop(0.12, glowColor()); g.addColorStop(0.88, glowColor()); g.addColorStop(1, 'rgba(0,0,0,0)');
      c.fillStyle = g;
      c.fillRect(W / 2 - halfW, H / 2 - hh - w / 2, 2 * halfW, w);
      if (hh > 1) c.fillRect(W / 2 - halfW, H / 2 + hh - w / 2, 2 * halfW, w);
    }, 10, I);
  };

  // 6) Zumbido: el tubo de neón titubea (parpadeo irregular) y se estabiliza
  V[6] = t => {
    bg(ctx);
    const pink = cfg.bg === 'rosa';
    // patrón de parpadeo por cuadro (encendido/apagado/medio)
    const pat = [0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 1, 1, 0, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1];
    const fr = Math.round(t * FPS);
    const v = fr < pat.length ? pat[fr] : 1;
    const settle = Math.max(0, t - pat.length / FPS);
    const r = rng(fr + 9)();
    let I = v > 0 ? (fr < pat.length ? 0.6 + 0.5 * r : 0.9 * Math.exp(-settle / 0.4)) : 0;
    I *= 1 - clamp((t - 1.8) / 0.5);
    drawHalo(c => (pink ? c.fill(pillPath()) : (c.translate(LX, LY), c.scale(S, S), letters.forEach(L => c.fill(L.path)))), I, [20, 80]);
    if (v > 0) mark(ctx);
  };


  // ---------- serie minimalista (7–12) ----------
  const isPink = () => cfg.bg === 'rosa';
  const box = () => (isPink() ? { x: PX, y: PY, w: PW, h: PH } : { x: LX, y: LY, w: LOGO.w * S, h: LOGO.h * S });
  const markShape = c => (isPink() ? c.fill(pillPath()) : (c.translate(LX, LY), c.scale(S, S), letters.forEach(L => c.fill(L.path))));
  const pulse = (t, t0, rise = 0.08, tau = 0.35) => (t < t0 ? 0 : (1 - Math.exp(-(t - t0) / rise)) * Math.exp(-(t - t0) / tau));

  // 7) Línea: una línea fina de luz se traza y el logotipo sube desde detrás de ella
  V[7] = t => {
    bg(ctx);
    const b = box(), ly = b.y + b.h + 70, half = b.w / 2 + 90;
    const p = easeInOutCubic(clamp((t - 0.2) / 0.45));
    const rise = 1 - easeOutExpo(clamp((t - 0.55) / 0.6));
    if (t >= 0.55 - 0.5 / FPS) {
      ctx.save(); ctx.beginPath(); ctx.rect(0, 0, W, ly - 4); ctx.clip();
      ctx.translate(0, rise * (b.h + 110)); mark(ctx); ctx.restore();
    }
    const I = clamp((t - 0.18) / 0.06) * (1 - clamp((t - 1.0) / 0.4));
    neonStroke((c, w) => { c.fillStyle = glowColor(); c.fillRect(W / 2 - half, ly - w / 2, 2 * half * p, w); }, 5, I * 0.9);
  };

  // 8) Punto: un punto de luz se abre en un destello horizontal y deja el logotipo
  V[8] = t => {
    bg(ctx);
    const b = box();
    const grow = easeOutExpo(clamp((t - 0.45) / 0.3));
    const I = t >= 0.72 - 0.5 / FPS ? 0 : clamp((t - 0.15) / 0.3);  // la línea se convierte en el logotipo
    neonStroke(c => {
      c.fillStyle = glowColor();
      const hw = 9 + (b.w / 2) * grow;
      c.beginPath(); c.roundRect(W / 2 - hw, H / 2 - 9, 2 * hw, 18, 9); c.fill();
    }, 1, I);
    if (t >= 0.72 - 0.5 / FPS) {
      drawHalo(markShape, 0.7 * pulse(t, 0.72, 0.02, 0.3));
      mark(ctx);
    }
  };

  // 9) Escalón: las letras suben una por una desde una máscara; un solo pulso de halo al final
  V[9] = t => {
    bg(ctx);
    const pink = isPink();
    if (pink) {
      const hw = (PW / 2 + 10) * easeOutExpo(clamp((t - 0.15) / 0.35));
      if (hw > 0) { ctx.save(); ctx.beginPath(); ctx.rect(W / 2 - hw, 0, 2 * hw, H); ctx.clip(); pill(ctx); ctx.restore(); }
    }
    const t0 = pink ? 0.42 : 0.25;
    drawHalo(markShape, 0.5 * pulse(t, t0 + 4 * 0.08 + 0.35, 0.1, 0.35));
    letters.forEach((L, i) => {
      const u = clamp((t - (t0 + i * 0.08)) / 0.45);
      if (u <= 0) return;
      const dy = (1 - easeOutExpo(u)) * LOGO.h * S * 1.1;
      ctx.save();
      ctx.beginPath(); ctx.rect(0, LY - 6, W, LOGO.h * S + 12); ctx.clip();
      ctx.translate(0, dy); letterSet(ctx, [i]); ctx.restore();
    });
  };

  // 10) Respiro: el logotipo aparece de corte y su halo respira una sola vez
  V[10] = t => {
    bg(ctx);
    const t0 = 0.35;
    if (t < t0 - 0.5 / FPS) return;
    const u = clamp((t - t0) / 1.4);
    drawHalo(markShape, 0.75 * Math.pow(Math.sin(Math.PI * u), 1.5), [30, 110]);
    withScale(ctx, 1 + 0.035 * (1 - easeOutCubic(clamp((t - t0) / 0.7))), () => mark(ctx));
  };

  // 11) Encuadre: cuatro esquinas finas de luz enmarcan el logotipo y se retiran
  V[11] = t => {
    bg(ctx);
    const b = box(), pad = 110, arm = 150;
    const x0 = b.x - pad, x1 = b.x + b.w + pad, y0 = b.y - pad, y1 = b.y + b.h + pad;
    const a = easeOutCubic(clamp((t - 0.15) / 0.4)) * (1 - easeInOutCubic(clamp((t - 0.95) / 0.35)));
    const I = clamp((t - 0.15) / 0.05) * (1 - clamp((t - 1.15) / 0.2));
    if (a > 0.01) neonStroke((c, w) => {
      c.lineWidth = w; c.lineCap = 'square';
      const L = arm * a;
      c.beginPath();
      c.moveTo(x0, y0 + L); c.lineTo(x0, y0); c.lineTo(x0 + L, y0);
      c.moveTo(x1 - L, y0); c.lineTo(x1, y0); c.lineTo(x1, y0 + L);
      c.moveTo(x1, y1 - L); c.lineTo(x1, y1); c.lineTo(x1 - L, y1);
      c.moveTo(x0 + L, y1); c.lineTo(x0, y1); c.lineTo(x0, y1 - L);
      c.stroke();
    }, 6, I);
    if (t >= 0.5 - 0.5 / FPS) mark(ctx);
  };

  // 12) Cierre: las letras llegan desde un espaciado más abierto y se juntan en su lugar exacto
  V[12] = t => {
    bg(ctx);
    const t0 = 0.2;
    if (t < t0 - 0.5 / FPS) return;
    const e = easeOutExpo(clamp((t - t0) / 0.8));
    const spread = 130 * (1 - e);
    if (isPink()) {
      const ex = 2 * spread;
      ctx.save(); ctx.fillStyle = '#ffffff'; ctx.beginPath(); ctx.roundRect(PX - ex, PY, PW + 2 * ex, PH, PH / 2); ctx.fill(); ctx.restore();
    }
    drawHalo(markShape, 0.45 * pulse(t, t0 + 0.55, 0.1, 0.3));
    letters.forEach((L, i) => {
      ctx.save(); ctx.translate((i - 2) * spread, 0); letterSet(ctx, [i]); ctx.restore();
    });
  };

  window.init = (logo, c) => {
    LOGO = logo; cfg = c; layout();
    const p = mk(1080, 1920), g = p.getContext('2d'), id = g.createImageData(1080, 1920), r = rng(7);
    for (let i = 0; i < id.data.length; i += 4) { const v = 255 - Math.floor(Math.pow(r(), 4) * 16); id.data[i] = id.data[i + 1] = id.data[i + 2] = v; id.data[i + 3] = 255; }
    g.putImageData(id, 0, 0); tex.paper = p;
    return true;
  };
  window.renderFrame = f => {
    const t = f / FPS;
    ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.globalAlpha = 1; ctx.globalCompositeOperation = 'source-over'; ctx.filter = 'none';
    // acercamiento casi imperceptible durante toda la cortinilla
    const s = 1 + 0.025 * t / 3;
    ctx.save(); ctx.translate(W / 2, H / 2); ctx.scale(s, s); ctx.translate(-W / 2, -H / 2);
    V[cfg.variant](t);
    ctx.restore();
    return true;
  };
})();
