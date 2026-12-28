// Du récit envoyé par le serveur aux plans : pour chaque écran, une couleur, une durée, un cadrage, des repères.

import { change, set } from "./format.js";
import { clamp, close, mix, tangled, whole } from "./line.js";
import { COLOR, dashes, disc, label } from "./draw.js";

const MOOD = { climb: "green", hold: "blue", dip: "red" };

function pair(line, beat, tied) {
  const [p, q] = beat.pair.map((i) => line.s[i]);
  const mid = (p[0] + q[0]) / 2;
  const half = Math.max(16, (q[0] - p[0]) * 1.7);
  const all = [p[1], q[1], p[3], q[3]];
  const [lo, hi] = [Math.min(...all), Math.max(...all)];
  const st = {
    ...tangled(line), x0: mid - half, x1: mid + half, y0: lo - (hi - lo) * 1.1, y1: hi + (hi - lo) * 0.35,
    dots: 0.25, line: 0.25, mix: tied ? 1 : 0,
  };
  const over = ({ ctx, view, X, Y, st: now, alpha }) => {
    [p, q].forEach((s, i) => {
      const [x, y] = [X(s[0]), Y(mix(s[1], s[3], now.mix))];
      ctx.globalAlpha = alpha;
      disc(ctx, x, y, 15 * view.u, COLOR.yellow, COLOR.ink, 4 * view.u);
      ctx.globalAlpha = 1;
      label(ctx, view, x, y + (i ? 40 : -36) * view.u, set(s[1], s[2]), { alpha });
    });
  };
  return { st, over, bg: "blue", ms: 1500 };
}

function offDay(line, beat) {
  const s = line.s[beat.session];
  const over = ({ ctx, view, X, Y, top, alpha }) => {
    const [x, y] = [X(s[0]), Y(s[3])];
    ctx.globalAlpha = clamp(alpha * 3);
    disc(ctx, x, mix(top, y, clamp(alpha * 2.5) ** 2), 13 * view.u, COLOR.white, COLOR.ink, 4 * view.u);
    ctx.globalAlpha = 1;
    label(ctx, view, x, y + 36 * view.u, set(s[1], s[2]), { alpha: clamp(alpha * 3 - 2) });
  };
  const from = Math.max(0, beat.to - 130);
  const st = close(line, Math.min(from, s[0] - 40), Math.min(beat.to, s[0] + 60), { flags: 0, least: 0.2 });
  st.y0 = Math.min(st.y0, s[3] * 0.93);
  return { st, over, bg: "blue", ms: 3200, shake: { day: s[0], size: 0.05 } };
}

function proof(line, beat) {
  const s = line.s[beat.session];
  const first = line.level(0);
  const over = ({ ctx, view, X, Y, alpha }) => {
    dashes(ctx, view, X(0), mix(X(0), X(s[0]), alpha), Y(first));
    const up = clamp(alpha * 2 - 1);
    if (!up) return;
    ctx.strokeStyle = COLOR.ink;
    ctx.lineWidth = 4 * view.u;
    ctx.beginPath();
    ctx.moveTo(X(s[0]), Y(first));
    ctx.lineTo(X(s[0]), mix(Y(first), Y(line.level(s[0])) + 16 * view.u, up));
    ctx.stroke();
    const y = Y((first + line.level(s[0])) / 2);
    label(ctx, view, X(s[0]) - 50 * view.u, y, change(first, line.level(s[0])), { alpha: up });
  };
  const st = whole(line, { draw: s[0], x1: Math.max(line.b * 1.07, s[0] + 60), flags: 0 });
  return { st, over, bg: "red", ms: 2400 };
}

function floor(line, beat) {
  const over = ({ ctx, view, X, Y, alpha }) =>
    beat.days.forEach((t, i) => {
      const k = clamp(alpha * beat.days.length - i);
      if (k <= 0) return;
      disc(ctx, X(t), Y(line.level(t)), 12 * k * view.u, COLOR.white, COLOR.ink, 4 * view.u);
    });
  return { st: whole(line, { flags: 0 }), over, bg: "blue", ms: 3000 };
}

function chapter(line, beat) {
  const st = close(line, beat.from, beat.to, beat.mood === "climb" ? {} : { flags: 0, least: 0.2 });
  const length = beat.to - beat.from;
  const plan = { st, bg: MOOD[beat.mood], ms: clamp(length * 16, 2200, 3800) };
  if (beat.mark) {
    // retour au niveau d'avant : un trait à cette hauteur, du début du creux jusqu'au jour où il est repassé
    const [a, b] = beat.mark;
    Object.assign(st, close(line, a, beat.to, { flags: 0 }));
    plan.over = ({ ctx, view, X, Y, alpha }) =>
      dashes(ctx, view, X(a), mix(X(a), X(b), alpha), Y(line.level(a)));
  }
  return plan;
}

const PLANS = {
  raw: (line) => ({ st: tangled(line), bg: "ink", ms: 1600 }),
  quiz: (line, beat) => pair(line, beat, false),
  even: (line, beat) => pair(line, beat, true),
  line: (line) => ({ st: whole(line, { flags: 0, num: 0, dots: 0.5 }), bg: "red", ms: 2600 }),
  start: (line) => ({ st: close(line, -40, 0, { x0: -36, x1: 60 }), bg: "green", ms: 1900 }),
  chapter,
  off: offDay,
  proof,
  floor,
  since: (line, beat) => ({ st: close(line, beat.from, line.b), bg: "blue", ms: 2600 }),
  end: (line) => ({ st: whole(line, { top: 0.51 }), bg: line.level(line.b) >= line.level(0) * 0.97 ? "green" : "blue", ms: 2000 }),
};

export const plan = (line, beat) => ({ ...beat, ...PLANS[beat.kind](line, beat) });
