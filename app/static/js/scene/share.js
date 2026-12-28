// Les images à partager, au format story (1080 × 1920). Dessinées et enregistrées dans le navigateur : rien n'est
// envoyé au serveur, rien ne part sans que la personne choisisse où.

import { plan } from "./beats.js";
import { COLOR, disc, font, fontsReady, label, paint, tint } from "./draw.js";
import { MONTHS, change, level, percent, set } from "./format.js";
import { clamp, ease, mix, tangled, whole } from "./line.js";

const [W, H] = [1080, 1920];
const VIEW = { W, H, top: 900, bot: 1560, foot: 200, u: 2.6 };
const EDGE = 84;
const TOP = 270; // Instagram et consorts couvrent environ 250 px en haut et en bas

function write(ctx, text, y, { size = 58, big = false, max = W - 2 * EDGE, alpha = 1 } = {}) {
  ctx.globalAlpha = alpha;
  ctx.fillStyle = COLOR.white;
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";
  ctx.font = font(size, big, 600);
  const lines = [];
  for (const word of text.split(" ")) {
    const last = lines.at(-1);
    if (last !== undefined && ctx.measureText(`${last} ${word}`).width <= max) lines[lines.length - 1] = `${last} ${word}`;
    else lines.push(word);
  }
  const leading = size * (big ? 0.95 : 1.25);
  lines.forEach((l, i) => ctx.fillText(l, EDGE, y + size * 0.8 + i * leading));
  ctx.globalAlpha = 1;
  return y + lines.length * leading;
}

const period = (line) => {
  const f = (t) => `${MONTHS[line.date(t).getMonth()]} ${line.date(t).getFullYear()}`;
  return `${f(0)} to ${f(line.b)}`;
};

function sign(ctx, ink = COLOR.ink) {
  ctx.fillStyle = ink;
  ctx.font = font(40, false, 700);
  ctx.textAlign = "left";
  ctx.fillText("Aplomb", EDGE, H - 110);
  ctx.textAlign = "right";
  ctx.fillText(location.host.replace(/^www\./, ""), W - EDGE, H - 110);
}

// k : 0 = séances en vrac, 1 = ligne rangée (l'image fixe montre 1, la vidéo va de 0 à 1)
function curve(ctx, line, { secret, k = 1, grow = 1 }) {
  const [a, b] = [line.level(0), line.level(line.b)];
  const [from, to] = [tangled(line), whole(line, { flags: 0 })];
  const st = {};
  for (const key in to) st[key] = mix(from[key], to[key], ease(k));
  ctx.fillStyle = tint(COLOR.ink, b >= a * 0.97 ? COLOR.green : COLOR.blue, ease(k * 1.6));
  ctx.fillRect(0, 0, W, H);
  paint(ctx, VIEW, line, st, { secret, grow });
  const after = clamp(k * 3 - 2);
  const before = clamp(1 - k * 3);
  const up = b > a * 1.03;
  const title = up ? (secret ? percent(a, b) : change(a, b)) : secret ? "Still here" : level(b);
  if (after) {
    let y = write(ctx, title, TOP, { size: 250, big: true, alpha: after });
    y = write(ctx, line.lift.short, y + 24, { size: 92, big: true, alpha: after });
    write(ctx, `${period(line)}. ${line.s.length} sessions, one line.`, y + 24, { alpha: after });
  }
  if (before) {
    const y = write(ctx, line.lift.short, TOP, { size: 150, big: true, alpha: before });
    write(ctx, `${line.s.length} sessions, as I logged them.`, y + 24, { alpha: before });
  }
  sign(ctx, k > 0.5 ? COLOR.ink : COLOR.white);
}

function quiz(ctx, line) {
  const beat = line.lift.beats.find((b) => b.kind === "quiz");
  ctx.fillStyle = COLOR.blue;
  ctx.fillRect(0, 0, W, H);
  write(ctx, "Which one is stronger?", TOP, { size: 190, big: true });
  beat.pair.forEach((i, n) => {
    const s = line.s[i];
    const y = 960 + n * 270;
    ctx.fillStyle = n ? COLOR.yellow : COLOR.white;
    ctx.beginPath();
    ctx.roundRect(EDGE, y, W - 2 * EDGE, 220, 14);
    ctx.fill();
    ctx.fillStyle = COLOR.ink;
    ctx.font = font(150, true);
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(set(s[1], s[2]), W / 2, y + 118);
  });
  ctx.textBaseline = "alphabetic";
  write(ctx, `My ${line.lift.short.toLowerCase()}, days apart.`, 1520);
  sign(ctx, COLOR.white);
}

function proof(ctx, line) {
  const beat = line.lift.beats.find((b) => b.kind === "proof");
  const s = line.s[beat.session];
  const scene = plan(line, beat);
  ctx.fillStyle = COLOR.red;
  ctx.fillRect(0, 0, W, H);
  const scale = paint(ctx, VIEW, line, { ...scene.st, num: 0, x1: line.b * 1.07 });
  scene.over({ ctx, view: VIEW, ...scale, st: scene.st, alpha: 1 });
  disc(ctx, scale.X(s[0]), scale.Y(line.level(s[0])), 40, COLOR.white, COLOR.ink, 15);
  const when = (t) => line.date(t).toLocaleDateString("en-GB", { month: "long", year: "numeric" });
  let y = write(ctx, `${when(0)}: ${level(line.level(0))} was my max.`, TOP, { size: 120, big: true });
  y = write(ctx, `${when(s[0])}: ${set(s[1], s[2])}.`, y + 40, { size: 120, big: true });
  write(ctx, `${line.lift.short}. Estimated max.`, y + 24, { size: 52 });
  sign(ctx);
}

const CARDS = {
  curve: { name: "My line", draw: curve },
  quiz: { name: "Quiz", draw: quiz },
  proof: { name: "Then and now", draw: proof },
};

const videoType = () =>
  ["video/mp4;codecs=avc1.42E01F", "video/mp4"].find((t) => window.MediaRecorder?.isTypeSupported(t));

async function film(canvas, line, options, onProgress) {
  const ctx = canvas.getContext("2d");
  const recorder = new MediaRecorder(canvas.captureStream(30), { mimeType: videoType(), videoBitsPerSecond: 8e6 });
  const parts = [];
  recorder.ondataavailable = (e) => e.data.size && parts.push(e.data);
  const stopped = new Promise((ok) => (recorder.onstop = ok));
  const LENGTH = 7000;
  curve(ctx, line, { ...options, k: 0, grow: 0.001 });
  recorder.start(500);
  const born = performance.now();
  await new Promise((ok) => {
    const step = (now) => {
      const t = Math.max(0, now - born);
      curve(ctx, line, { ...options, grow: clamp(t / 1700 + 0.001), k: clamp((t - 2300) / 2300) });
      onProgress(clamp(t / LENGTH));
      if (t < LENGTH) requestAnimationFrame(step);
      else ok();
    };
    requestAnimationFrame(step);
  });
  recorder.stop();
  await stopped;
  return new File(parts, "aplomb.mp4", { type: "video/mp4" });
}

export function createShare(dialog) {
  const $ = (name) => dialog.querySelector(`[data-share="${name}"]`);
  const [canvas, kinds, secret, send, video, hint] = ["canvas", "kinds", "secret", "send", "video", "hint"].map($);
  canvas.width = W;
  canvas.height = H;
  const notify = (message) => (hint.textContent = message);
  let line, kind = "curve", file = null, busy = false, round = 0;

  async function refresh() {
    const mine = ++round;
    file = null;
    send.disabled = true;
    await fontsReady();
    if (busy || mine !== round) return;
    secret.closest("label").hidden = kind !== "curve";
    video.hidden = kind !== "curve" || !videoType();
    video.textContent = "Make a video";
    CARDS[kind].draw(canvas.getContext("2d"), line, { secret: secret.checked });
    canvas.setAttribute("aria-label", `Preview of the picture: ${CARDS[kind].name}, ${line.lift.short}`);
    const blob = await new Promise((ok) => canvas.toBlob(ok, "image/png")); // prêt avant le tap : iOS l'exige
    if (mine !== round) return;
    offer(new File([blob], "aplomb.png", { type: "image/png" }));
  }

  function offer(made) {
    file = made;
    const what = made.type.startsWith("video") ? "video" : "picture";
    send.textContent = navigator.canShare?.({ files: [made] }) ? `Share ${what}` : `Save ${what}`;
    send.disabled = false;
  }

  function open(newLine) {
    line = newLine;
    const has = (k) => k === "curve" || line.lift.beats.some((b) => b.kind === k);
    if (!has(kind)) kind = "curve";
    kinds.replaceChildren(
      ...Object.keys(CARDS).filter(has).map((k) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = CARDS[k].name;
        b.setAttribute("aria-pressed", k === kind);
        b.addEventListener("click", () => {
          if (busy) return;
          kind = k;
          [...kinds.children].forEach((x) => x.setAttribute("aria-pressed", x === b));
          refresh();
        });
        return b;
      }),
    );
    hint.textContent = "";
    dialog.showModal();
    refresh();
  }

  secret.addEventListener("change", refresh);
  video.addEventListener("click", async () => {
    if (busy) return;
    busy = true;
    round++;
    let failed = false;
    [send, video, secret].forEach((x) => (x.disabled = true));
    try {
      const made = await film(canvas, line, { secret: secret.checked }, (k) => {
        video.textContent = `Recording ${Math.round(k * 100)}%`;
      });
      video.hidden = true;
      offer(made);
      hint.textContent = "Your 7-second video is ready.";
    } catch {
      hint.textContent = "This browser couldn't record the video. The picture still works.";
      failed = true;
    }
    busy = false;
    [video, secret].forEach((x) => (x.disabled = false));
    if (failed) refresh();
  });

  send.addEventListener("click", async () => {
    if (!file) return;
    if (navigator.canShare?.({ files: [file] })) {
      try {
        await navigator.share({ files: [file] });
        dialog.close();
      } catch (e) {
        if (e.name !== "AbortError") notify("Sharing didn't work here. Try again, or take a screenshot.");
      }
      return;
    }
    const a = document.createElement("a");
    a.href = URL.createObjectURL(file);
    a.download = file.name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000);
    notify("Saved to your downloads.");
  });
  return { open };
}
