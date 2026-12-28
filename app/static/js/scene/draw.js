// Le seul dessin d'Aplomb : la page, l'accueil et les images à partager passent tous par paint().

import { MONTHS, fromUnit, getUnit, inUnit, level } from "./format.js";
import { clamp, ease, mix } from "./line.js";

const css = getComputedStyle(document.documentElement);
const token = (name) => css.getPropertyValue(name).trim();
export const COLOR = {
  ink: token("--color-ink"), red: token("--color-red"), blue: token("--color-blue"),
  yellow: token("--color-yellow"), green: token("--color-green"), white: token("--color-white"),
};
const TEXT = token("--font-sans");
const BIG = token("--font-display");
export const font = (size, big = false, weight = 700) => `${big ? 800 : weight} ${size}px ${big ? BIG : TEXT}`;
export const fontsReady = () =>
  Promise.all([font(20), font(20, false, 500), font(20, true)].map((f) => document.fonts.load(f))).catch(() => {});

const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
export const tint = (a, b, k) => {
  const [p, q] = [rgb(a), rgb(b)];
  return `rgb(${p.map((v, i) => Math.round(mix(v, q[i], clamp(k)))).join()})`;
};

export function disc(ctx, x, y, r, fill, stroke = COLOR.ink, width = 4) {
  ctx.beginPath();
  ctx.arc(x, y, Math.max(0, r), 0, 7);
  ctx.fillStyle = fill;
  ctx.fill();
  if (!width) return;
  ctx.lineWidth = width;
  ctx.strokeStyle = stroke;
  ctx.stroke();
}

// étiquette : reste toujours dans l'image
export function label(ctx, view, x, y, text, { alpha = 1, fill = COLOR.ink, ink = COLOR.white } = {}) {
  if (alpha <= 0.01) return;
  const { u, W } = view;
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.font = font(15 * u);
  const w = ctx.measureText(text).width + 18 * u;
  const left = clamp(x - w / 2, 8 * u, W - w - 8 * u);
  ctx.fillStyle = fill;
  ctx.beginPath();
  ctx.roundRect(left, y - 15 * u, w, 30 * u, 4 * u);
  ctx.fill();
  ctx.fillStyle = ink;
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, left + w / 2, y + u);
  ctx.restore();
}

export function dashes(ctx, view, x1, x2, y) {
  ctx.save();
  ctx.strokeStyle = COLOR.white;
  ctx.lineWidth = 4 * view.u;
  ctx.lineCap = "round";
  ctx.setLineDash([3 * view.u, 9 * view.u]);
  ctx.beginPath();
  ctx.moveTo(x1, y);
  ctx.lineTo(x2, y);
  ctx.stroke();
  ctx.restore();
}

function months(ctx, view, line, st, end, X) {
  const { W, H, u } = view;
  const size = (30.4 * W) / (st.x1 - st.x0);
  const step = [1, 2, 3, 4, 6, 12, 24].find((n) => size * n > 62 * u) || 48;
  const first = line.date(Math.max(st.x0, 0));
  ctx.font = font(14 * u);
  ctx.textAlign = "center";
  ctx.textBaseline = "alphabetic";
  for (let i = 0; i < 80; i++) {
    const d = new Date(first.getFullYear(), Math.ceil(first.getMonth() / step) * step + i * step, step > 1 ? 1 : 15);
    const t = (d - line.date(0)) / 864e5;
    if (t > st.x1) break;
    const x = X(t);
    if (x < 24 * u || x > W - 24 * u) continue;
    ctx.fillStyle = t <= end && t >= 0 && st.fill > 0.5 ? COLOR.ink : COLOR.white;
    ctx.globalAlpha = 0.8;
    const january = d.getMonth() === 0 && line.b > 200;
    ctx.fillText(january ? d.getFullYear() : MONTHS[d.getMonth()], x, H - view.foot);
  }
  ctx.globalAlpha = 1;
}

function flags(ctx, view, line, st, end, hx, X, Y) {
  const { u } = view;
  const [lo, hi] = [inUnit(line.level(0)), inUnit(line.range(0, line.b)[1])];
  const base = getUnit() === "lb" ? 25 : 10;
  const step = [1, 2, 5, 10, 20].map((n) => n * base).find((n) => (hi - lo) / n <= 5) || base * 50;
  let before = -Infinity;
  for (let v = Math.ceil((lo * 1.03) / step) * step; v <= hi; v += step) {
    const t = line.reaches(fromUnit(v));
    if (t === null || t > end) continue;
    const x = X(t);
    const alpha = st.flags * clamp((hx - x - 110 * u) / (40 * u));
    if (alpha <= 0 || x < 34 * u || x - before < 72 * u) continue; // jamais deux étiquettes l'une sur l'autre
    before = x;
    const y = Y(fromUnit(v));
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = COLOR.white;
    ctx.lineWidth = 4 * u;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x, y - 34 * u * alpha);
    ctx.stroke();
    ctx.globalAlpha = 1;
    label(ctx, view, x, y - 44 * u * alpha, `${v}\u00a0${getUnit()}`, { alpha });
  }
}

/* view : { W, H, top, bot, foot, u } ; u agrandit traits et lettres (1 sur téléphone, ~2,7 pour une story).
   opt : { grow 0..1 (entrée des séances), shake (la ligne tremble à un jour donné), at (jour lu au doigt),
   secret (pas de kilos) }. Rend les échelles X et Y pour poser des repères par-dessus. */
export function paint(ctx, view, line, st, opt = {}) {
  const { W, H, bot, u } = view;
  const top = view.top ?? H * st.top;
  const { grow = 1, shake, at = null, secret = false } = opt;
  const X = (t) => ((t - st.x0) / (st.x1 - st.x0)) * W;
  const Y = (v) => bot - ((v - st.y0) / (st.y1 - st.y0)) * (bot - top);
  const value = (t) => {
    const v = st.calm < 1 ? mix(mix(line.raw(t), line.worth(t), st.mix), line.level(t), st.calm) : line.level(t);
    return shake ? v - shake.size * v * Math.exp(-(((t - shake.day) / 9) ** 2)) : v;
  };
  const end = grow < 1 ? mix(0, line.b, ease(grow)) : clamp(st.draw, 0, line.b);
  const lo = Math.max(0, st.x0 - 10);
  const hi = Math.min(end, st.x1 + 10);
  const days = Array.from({ length: 221 }, (_, n) => mix(lo, hi, n / 220));
  if (st.calm < 1) for (const q of line.s) if (q[0] >= lo && q[0] <= hi) days.push(q[0]);
  days.sort((a, b) => a - b);
  const path = new Path2D();
  days.forEach((t, i) => path[i ? "lineTo" : "moveTo"](X(t), Y(value(t))));
  const stroke = tint(COLOR.white, COLOR.ink, st.fill);

  if (st.fill > 0.01 && hi > lo) {
    const ground = new Path2D(path);
    ground.lineTo(X(hi), H * 2);
    ground.lineTo(X(lo), H * 2);
    ctx.save();
    ctx.translate(0, (1 - ease(st.fill)) * (H - top));
    ctx.fillStyle = COLOR.yellow;
    ctx.fill(ground);
    ctx.restore();
  }
  months(ctx, view, line, st, hi, X);

  for (const q of line.s) {
    if (q[0] > end + 0.5 || q[0] < st.x0 - 9 || q[0] > st.x1 + 9) continue;
    const land = grow < 1 ? clamp((end - q[0]) / (line.b * 0.05)) : 1;
    ctx.globalAlpha = st.dots * land * (line.fade ?? 1);
    disc(ctx, X(q[0]), Y(mix(q[1], q[3], st.mix)) - (1 - ease(land)) * 120 * u, 5 * u, stroke, stroke, 0);
  }
  ctx.globalAlpha = st.line;
  ctx.strokeStyle = stroke;
  ctx.lineWidth = mix(3, 8, st.calm) * u;
  ctx.lineJoin = ctx.lineCap = "round";
  if (hi > lo) ctx.stroke(path);
  ctx.globalAlpha = 1;

  const here = at ?? end;
  const [hx, hy] = [X(here), Y(value(here))];
  const room = hx - X(0);
  if (st.num > 0.02 && X(0) > -5 && room > 150 * u) {
    ctx.globalAlpha = st.num * clamp((room - 150 * u) / (60 * u));
    disc(ctx, X(0), Y(value(0)), 8 * u, COLOR.white, COLOR.ink, 4 * u);
    if (!secret) {
      ctx.font = font(28 * u, true);
      ctx.textAlign = "left";
      ctx.fillStyle = COLOR.ink;
      ctx.fillText(level(line.level(0)), Math.max(12 * u, X(0) - 6 * u), Y(value(0)) + 42 * u);
    }
    ctx.globalAlpha = 1;
  }
  if (st.flags > 0.02 && !line.moving && !secret && at === null) flags(ctx, view, line, st, end, hx, X, Y);
  if (st.num > 0.02) {
    // le grand nombre passe au-dessus de la ligne, sans jamais la couvrir
    const nx = clamp(hx + 14 * u, 124 * u, W - 14 * u);
    let ny = hy;
    for (let x = Math.max(nx - 130 * u, X(lo)); x <= Math.min(nx, X(hi)); x += 6 * u) {
      ny = Math.min(ny, Y(value(st.x0 + (x / W) * (st.x1 - st.x0))));
    }
    ctx.globalAlpha = st.num;
    disc(ctx, hx, hy, 15 * u, COLOR.white, COLOR.ink, 6 * u);
    if (!secret) {
      ctx.font = font(52 * u, true);
      ctx.textAlign = "right";
      ctx.textBaseline = "alphabetic";
      ctx.fillStyle = COLOR.white;
      ctx.fillText(level(line.level(here)), nx, Math.max(ny - 28 * u, top - 14 * u));
    }
    ctx.globalAlpha = 1;
  }
  return { X, Y, value, top };
}
