// Le récit au doigt : la page défile écran par écran, la ligne suit à son rythme, le texte est du vrai HTML.

import { plan } from "./beats.js";
import { COLOR, paint, tint } from "./draw.js";
import { say } from "./format.js";
import { blend, clamp, ease, mix } from "./line.js";

const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

export function createPlayer({ scroller, stage, canvas, texts, progress, next, skip, onEnd }) {
  const ctx = canvas.getContext("2d");
  let line, plans = [], boxes = [], ticks = [];
  let s = 0; // où en est l'image, en écrans ; elle poursuit le défilement sans jamais sauter
  let raf = 0, last = 0, born = 0, finger = null, was = -1;
  let morph = null; // { from, k } pendant qu'un exercice se change en un autre
  let view = { W: 390, H: 760, bot: 0, foot: 0, u: 1 };

  const end = () => plans.length - 1;
  const target = () => scroller.scrollTop / (scroller.clientHeight || 1);
  const go = (i, smooth = true) =>
    scroller.scrollTo({ top: clamp(i, 0, end()) * scroller.clientHeight, behavior: calm || !smooth ? "auto" : "smooth" });

  function box(beat) {
    const el = document.createElement("section");
    el.className = "beat";
    const h = document.createElement("h2");
    const p = document.createElement("p");
    el.append(h, p);
    if (beat.choices) {
      const row = document.createElement("div");
      row.className = "row";
      beat.choices.forEach(() => {
        const b = document.createElement("button");
        b.type = "button";
        b.addEventListener("click", () => go(plans.findIndex((x) => x.kind === "even")));
        row.append(b);
      });
      el.append(row);
    }
    return el;
  }

  function write() { // aussi quand on passe de kg à lb
    plans.forEach((beat, i) => {
      if (beat.kind === "end") return onEnd(boxes[i], line);
      boxes[i].querySelector("h2").textContent = say(beat.title);
      boxes[i].querySelector("p").textContent = say(beat.text);
      boxes[i].querySelectorAll("button").forEach((b, j) => (b.textContent = say(beat.choices[j])));
    });
  }

  function load(newLine, endBox, { at = 0, beats = newLine.lift.beats } = {}) {
    line = newLine;
    finger = morph = null;
    plans = beats.map((b) => plan(line, b));
    boxes = plans.map((b) => (b.kind === "end" ? endBox : box(b)));
    texts.replaceChildren(...boxes);
    ticks = plans.map(() => document.createElement("i"));
    progress.replaceChildren(...ticks);
    scroller.replaceChildren(...plans.map(() => document.createElement("i")));
    write();
    s = at < 0 ? end() : at;
    was = -1;
    born = performance.now();
    go(s, false);
    wake();
  }

  function change(newLine) { // sur le dernier écran : la même ligne devient celle d'un autre exercice
    morph = { from: line, k: calm ? 1 : 0 };
    line = newLine;
    finger = null;
    const box = boxes[end()];
    plans = [plan(line, line.lift.beats.at(-1))];
    boxes = [box];
    texts.replaceChildren(box);
    ticks = [];
    progress.replaceChildren();
    scroller.replaceChildren(document.createElement("i"));
    s = 0;
    was = -1;
    write();
    wake();
  }

  function resize() {
    const [W, H] = [stage.clientWidth, stage.clientHeight];
    const dpr = Math.min(3, devicePixelRatio || 1);
    const at = Math.round(s);
    canvas.width = W * dpr;
    canvas.height = H * dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    view = { W, H, bot: H - 100, foot: 84, u: W < 760 ? 1 : 1.25 };
    if (!raf && plans.length) scroller.scrollTop = at * scroller.clientHeight;
    wake();
  }

  function draw(now) {
    const i = Math.min(end(), Math.floor(s + 1e-6));
    const f = s - i;
    const j = Math.min(end(), i + 1);
    const [A, B] = [plans[i], plans[j]];
    const shaking = B.shake && i !== j;
    const k = ease(shaking ? f / 0.6 : (f - 0.08) / 0.92);
    const st = {};
    for (const key in A.st) st[key] = mix(A.st[key], B.st[key], k);
    let shown = line;
    if (morph && i === end()) {
      const from = plan(morph.from, { kind: "end" }).st;
      for (const key in st) st[key] = mix(from[key], st[key], ease(morph.k));
      shown = blend(morph.from, line, ease(morph.k));
    }
    ctx.fillStyle = tint(COLOR[A.bg], COLOR[B.bg], ease(f * 1.6));
    ctx.fillRect(0, 0, view.W, view.H);
    const wave = shaking && f > 0.76 ? clamp((f - 0.76) / 0.24) : 0;
    const shake = wave ? { day: B.shake.day, size: B.shake.size * Math.sin(wave * Math.PI * 3) * (1 - wave) } : null;
    const grow = s < 0.001 && plans[0].kind === "raw" && !calm ? clamp((now - born) / 2200) : 1;
    const scale = paint(ctx, view, shown, st, { grow, shake, at: i === end() ? finger : null });
    const over = (beat, alpha) => beat.over && alpha > 0.01 && beat.over({ ctx, view, ...scale, st, alpha });
    if (i === j) over(A, 1);
    else if (A.kind === "quiz") over(f > 0.5 ? B : A, 1);
    else {
      over(A, clamp(1 - f * 4));
      over(B, B.kind === "quiz" ? clamp(f * 2 - 1) : shaking ? clamp((f - 0.6) / 0.4) : clamp((f - 0.45) / 0.55));
    }
    boxes.forEach((el, n) => {
      const o = n === i && n !== j ? clamp(1 - f / 0.26) : n === j && n !== i ? clamp((f - 0.34) / 0.3) : n === i ? 1 : 0;
      el.style.opacity = o;
      el.style.visibility = o > 0.02 ? "visible" : "hidden";
      el.style.transform = `translateY(${n === i && i !== j ? -f * 60 : (1 - o) * 40}px)`;
    });
    ticks.forEach((t, n) => t.classList.toggle("is-past", n <= s + 0.5));
    const current = Math.round(s);
    if (current !== was) {
      was = current;
      const last = current === end();
      next.hidden = skip.hidden = last;
      stage.classList.toggle("is-end", last);
    }
  }

  function wake() {
    if (raf || !plans.length) return;
    last = performance.now();
    raf = requestAnimationFrame(tick);
  }

  function tick(now) {
    const dt = clamp(now - last, 0, 60);
    last = now;
    const d = target() - s;
    const ahead = plans[clamp(Math.floor(s + 1e-6) + 1, 0, end())];
    const step = (dt / ahead.ms) * (d < 0 ? 2 : 1) * Math.max(1, Math.abs(d) * 1.4);
    s = clamp(calm || Math.abs(d) <= step ? target() : s + Math.sign(d) * step, 0, end());
    if (morph) {
      morph.k = Math.min(1, morph.k + dt / 1100);
      if (morph.k >= 1) morph = null;
    }
    draw(now);
    const busy = Math.abs(target() - s) > 1e-4 || morph || (!calm && now - born < 2400);
    raf = busy ? requestAnimationFrame(tick) : 0;
  }

  // ——— lire la courbe au doigt, sur le dernier écran ———
  const atEnd = () => plans.length > 0 && Math.round(s) === end();
  function read(t) {
    finger = t === null ? null : clamp(t, 0, line.b);
    onEnd(boxes[end()], line, finger);
    wake();
  }
  function touch(e) {
    if (!atEnd()) return;
    if (e.clientY < view.H * 0.47) return finger === null ? undefined : read(null); // hors de la courbe : le bilan revient
    if (e.type === "pointermove" && e.pointerType === "mouse" && e.clientY > view.H - 70) return;
    const st = plans[end()].st;
    read(st.x0 + (e.clientX / view.W) * (st.x1 - st.x0));
  }
  scroller.addEventListener("pointerdown", touch);
  scroller.addEventListener("pointermove", touch);
  scroller.addEventListener("pointerleave", () => atEnd() && finger !== null && read(null));

  document.addEventListener("keydown", (e) => {
    if (e.target.closest?.("select, dialog, input")) return;
    const way = { ArrowDown: 1, PageDown: 1, ArrowRight: 1, ArrowUp: -1, PageUp: -1, ArrowLeft: -1 }[e.key];
    if (!way || !plans.length) return;
    e.preventDefault();
    if (atEnd() && e.key.match(/Left|Right/)) {
      const now = finger ?? line.b;
      const days = line.s.map((q) => q[0]);
      const day = way > 0 ? days.find((d) => d > now) : days.findLast((d) => d < now);
      return read(day ?? now);
    }
    go(Math.round(target()) + way);
  });
  scroller.addEventListener("scroll", wake, { passive: true });
  next.addEventListener("click", () => go(Math.round(target()) + 1));
  skip.addEventListener("click", () => {
    go(end(), false);
    s = Math.max(s, end() - 1); // seulement le dernier mouvement, pas tout le film en accéléré
    wake();
  });
  new ResizeObserver(resize).observe(stage);
  resize();

  return { load, change, write: () => (write(), wake()), replay: (box) => load(line, box) };
}
