// L'accueil : la courbe de Sam se range toute seule, en boucle. Et le chemin sans connexion : un fichier exporté.

import { COLOR, fontsReady, paint, tint } from "./draw.js";
import { clamp, ease, makeLine, mix, tangled, whole } from "./line.js";
import { keep, recall } from "./store.js";

const $ = (id) => document.getElementById(id);
const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const LOOP = 9000;

async function demo() {
  const [r] = await Promise.all([fetch("/api/example"), fontsReady()]);
  if (!r.ok) return; // l'accueil se suffit sans l'animation
  const line = makeLine((await r.json()).story.lifts[0]);
  const canvas = $("demo");
  const ctx = canvas.getContext("2d");
  const [from, to] = [tangled(line), whole(line, { flags: 0 })];
  let seen = true;
  let raf = 0;
  const born = performance.now();
  const frame = (now) => {
    raf = 0;
    const [W, H, dpr] = [canvas.clientWidth, canvas.clientHeight, Math.min(3, devicePixelRatio || 1)];
    if (canvas.width !== Math.round(W * dpr) || canvas.height !== Math.round(H * dpr)) {
      canvas.width = Math.round(W * dpr);
      canvas.height = Math.round(H * dpr);
    }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const t = calm ? 6000 : (now - born) % LOOP;
    const k = ease((t - 2600) / 2000) * (1 - ease((t - 8200) / 800));
    const st = {};
    for (const key in to) st[key] = mix(from[key], to[key], k);
    ctx.fillStyle = tint(COLOR.ink, COLOR.red, k);
    ctx.fillRect(0, 0, W, H);
    const wide = W > 900;
    const view = { W, H, top: H * (wide ? 0.47 : 0.6), bot: H - 70, foot: 28, u: wide ? 1.25 : 1 };
    const grow = calm || now - born > LOOP ? 1 : clamp(t / 1800);
    paint(ctx, view, line, st, { grow });
    if (seen && !calm) raf = requestAnimationFrame(frame);
  };
  const wake = () => (raf ||= requestAnimationFrame(frame));
  new IntersectionObserver(([e]) => ((seen = e.isIntersecting), seen && wake())).observe(canvas);
  new ResizeObserver(wake).observe(canvas);
}

const say = (message) => {
  $("file-status").textContent = message;
};

$("file").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  say("Reading your sessions…");
  try {
    const r = await fetch("/api/file", { method: "POST", headers: { "Content-Type": "text/csv" }, body: file });
    const body = await r.json();
    if (!r.ok) return say(body.detail || "Something went wrong. Try again.");
    if (!body.story.lifts.length) {
      return say("Not enough yet: Aplomb needs six sessions of the same lift, spread over four weeks.");
    }
    if (!keep(body.story, "file")) return say("This browser blocks storage. Leave private browsing and try again.");
    location.assign("/story?from=file");
  } catch {
    say("Can't connect. Check your network and try again.");
  } finally {
    e.target.value = "";
  }
});

if (recall()) $("resume").hidden = false;
if (location.search === "?forgotten") {
  // le toast est un composant Alpine : attendre qu'il soit là
  document.addEventListener("alpine:initialized", () =>
    window.dispatchEvent(new CustomEvent("toast", { detail: "Erased. Nothing is left on this device." })),
  );
}
if (location.search) history.replaceState(null, "", "/");
demo().catch(() => {});
