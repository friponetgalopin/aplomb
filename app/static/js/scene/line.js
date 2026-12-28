// Une courbe : ses séances, sa ligne, et les cadrages de caméra qui la montrent.

export const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
export const mix = (a, b, k) => a + (b - a) * k;
export const ease = (k) => ((k = clamp(k)), k * k * (3 - 2 * k));

// lecture d'une valeur entre deux points d'une liste triée [[jour, …valeurs]]
const between = (points, j) => (t) => {
  let lo = 0;
  let hi = points.length - 1;
  while (hi - lo > 1) {
    const m = (lo + hi) >> 1;
    if (points[m][0] < t) lo = m;
    else hi = m;
  }
  const [a, b] = [points[lo], points[hi]];
  return mix(a[j], b[j], clamp((t - a[0]) / (b[0] - a[0] || 1)));
};

export function makeLine(lift) {
  const [y, m, d] = lift.day0.split("-").map(Number);
  const s = lift.sessions;
  const line = {
    lift,
    s,
    a: 0,
    b: s[s.length - 1][0],
    level: between(lift.curve, 1),
    raw: between(s, 1), // la charge notée
    worth: between(s, 3), // ce qu'elle vaut sur une rep
    date: (t) => new Date(y, m - 1, d + Math.round(t)),
  };
  line.range = (from, to) => {
    let lo = Infinity;
    let hi = 0;
    for (let i = 0; i <= 80; i++) {
      const v = line.level(clamp(mix(from, to, i / 80), 0, line.b));
      lo = Math.min(lo, v);
      hi = Math.max(hi, v);
    }
    return [lo, hi];
  };
  line.reaches = (v) => {
    for (let t = 0; t <= line.b; t++) if (line.level(t) >= v) return t;
    return null;
  };
  return line;
}

// passage d'un exercice à l'autre : la même ligne se déforme
export function blend(A, B, k) {
  if (k >= 1) return B;
  const b = mix(A.b, B.b, k);
  const at = (t) => mix(A.level((t / b) * A.b), B.level((t / b) * B.b), k);
  return { ...B, b, s: k > 0.5 ? B.s : A.s, fade: Math.abs(k * 2 - 1) ** 2, level: at, raw: at, worth: at, moving: true };
}

// ——— cadrages : x0..x1 en jours, y0..y1 en kilos, et à quel point la ligne est dépliée ———

export function whole(line, more = {}) {
  const [lo, hi] = line.range(0, line.b);
  const w = line.b;
  const h = Math.max(hi - lo, hi * 0.09);
  return {
    x0: -w * 0.04, x1: w * 1.07, y0: lo - h * 0.9, y1: hi + h * 0.12,
    mix: 1, calm: 1, fill: 1, draw: w, dots: 0.28, num: 1, flags: 1, line: 1, top: 0.43, ...more,
  };
}

export function tangled(line) {
  const w = line.s.map((q) => q[1]);
  const [lo, hi] = [Math.min(...w), Math.max(...w)];
  const h = Math.max(hi - lo, hi * 0.09);
  return whole(line, {
    x1: line.b * 1.04, y0: lo - h * 0.16, y1: hi + h * 0.08, mix: 0, calm: 0, fill: 0, dots: 1, num: 0, flags: 0,
  });
}

export function close(line, from, to, { least = 0.09, ...more } = {}) {
  const w = Math.max(90, (to - from) * 1.35);
  const x1 = to + w * 0.24;
  const x0 = x1 - w;
  const [lo, hi] = line.range(Math.max(0, x0), to);
  const h = Math.max(hi - lo, hi * least); // de près, une petite vague ne doit pas avoir l'air d'une montagne
  return whole(line, { x0, x1, y0: lo - h * 0.8, y1: hi + h * 0.2, draw: to, ...more });
}
