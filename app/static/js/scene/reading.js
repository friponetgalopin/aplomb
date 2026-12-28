// Pendant que Hevy envoie les séances : elles tombent à l'écran, page après page. L'attente est la première scène.

import { COLOR, disc } from "./draw.js";
import { clamp, ease, mix } from "./line.js";

export async function readHevy(onPage) {
  const r = await fetch("/api/hevy", { method: "POST" });
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || "Something went wrong. Try again in a minute.");
  const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
  let rest = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    const parts = (rest + value).split("\n");
    rest = parts.pop();
    for (const part of parts) {
      const event = JSON.parse(part);
      if (event.error) throw new Error(event.error);
      if (event.story) return event.story;
      onPage(event);
    }
  }
  throw new Error("The connection dropped halfway. Try again.");
}

export function rain(canvas, stage) {
  const ctx = canvas.getContext("2d");
  const dots = [];
  let raf = 0, x0 = null, lo = 0, hi = 100;
  const frame = (now) => {
    const [W, H, dpr] = [stage.clientWidth, stage.clientHeight, Math.min(3, devicePixelRatio || 1)];
    if (canvas.width !== Math.round(W * dpr)) [canvas.width, canvas.height] = [Math.round(W * dpr), Math.round(H * dpr)];
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = COLOR.ink;
    ctx.fillRect(0, 0, W, H);
    if (dots.length) {
      const today = Date.now();
      const first = Math.min(...dots.map((d) => d.t));
      const w = dots.map((d) => d.w);
      x0 = x0 === null ? first : mix(x0, first, 0.06);
      lo = mix(lo, Math.min(...w), 0.06);
      hi = mix(hi, Math.max(...w), 0.06);
      for (const d of dots) {
        const k = clamp((now - d.born) / 700); // chacune tombe à son tour
        const x = 24 + ((d.t - x0) / (today - x0 || 1)) * (W - 48);
        const y = H - 100 - ((d.w - lo) / (hi - lo || 1)) * H * 0.4;
        ctx.globalAlpha = k;
        disc(ctx, x, mix(H * 0.45, y, ease(k) ** 2), 5, COLOR.white, COLOR.white, 0);
      }
      ctx.globalAlpha = 1;
    }
    raf = requestAnimationFrame(frame);
  };
  raf = requestAnimationFrame(frame);
  return {
    add: (list) => list.forEach(([day, w], i) => dots.push({ t: Date.parse(day), w, born: performance.now() + i * 40 })),
    stop: () => cancelAnimationFrame(raf),
  };
}
