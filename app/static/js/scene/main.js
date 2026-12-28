// L'écran du récit : trouver les séances (exemple, Hevy, copie locale), raconter, puis laisser lire la courbe.

import { fontsReady } from "./draw.js";
import { MONTHS, getUnit, level, plural, say, set, setUnit } from "./format.js";
import { makeLine } from "./line.js";
import { createPlayer } from "./player.js";
import { rain, readHevy } from "./reading.js";
import { createShare } from "./share.js";
import { forget, keep, recall } from "./store.js";

const $ = (id) => document.getElementById(id);
const root = $("story");
const endBox = $("end");
const lifts = $("lifts");
let story, lines = [], current = 0, player;

const longDate = (d) => `${d.getDate()}\u00a0${MONTHS[d.getMonth()]}\u00a0${d.getFullYear()}`;

// dernier écran : le bilan, ou la séance sous le doigt
function writeEnd(box, line, day = null) {
  const end = line.lift.beats.at(-1);
  const v = line.lift.verdict;
  $("end-title").textContent = say(end.title);
  if (day !== null) {
    const near = line.s.reduce((a, q) => (Math.abs(q[0] - day) < Math.abs(a[0] - day) ? q : a));
    $("end-text").textContent = `${longDate(line.date(near[0]))}: ${set(near[1], near[2])}.`;
    $("end-more").textContent = `Your level around then: about ${level(line.level(near[0]))}.`;
    return;
  }
  $("end-text").textContent = say(v.text);
  const reps = [5, 10].map((r) => line.lift.same_as.find((x) => x[0] === r));
  const [five, ten] = reps.map(([, w]) => level(w));
  const give = say(`[[gap:${line.level(line.b)}:${line.level(line.b) + v.give}]]`);
  $("end-more").textContent = `About ${level(line.level(line.b))} today, give or take ${give}. That's ${five} × 5 or ${ten} × 10.`;
}

function problem(title, text, { example = true } = {}) {
  $("waiting").hidden = true;
  $("trouble").hidden = false;
  $("trouble-title").textContent = title;
  $("trouble-text").textContent = text;
  $("trouble-example").hidden = !example;
  $("trouble").focus();
}

function since(line, before) {
  const old = before?.story.lifts.find((l) => l.name === line.lift.name);
  if (!old) return null;
  const from = Math.round((Date.parse(old.day0) - Date.parse(line.lift.day0)) / 864e5) + old.sessions.at(-1)[0];
  const fresh = line.s.filter((q) => q[0] > from).length;
  if (!fresh || from < 0) return null;
  const [a, b] = [line.level(from), line.level(line.b)];
  const title = `${plural(fresh, "new session")}`;
  const text = `Since ${longDate(line.date(from))}, your line went from [[kg:${a.toFixed(2)}]] to [[kg:${b.toFixed(2)}]].`;
  const same = `Since ${longDate(line.date(from))}. Your line stays around [[kg:${b.toFixed(2)}]].`;
  return { kind: "since", title, text: level(a) === level(b) ? same : text, from };
}

function tell(newStory, { before = null, straight = false } = {}) {
  story = newStory;
  if (!story.lifts.length) {
    const best = story.almost[0];
    const closest = best
      ? ` Closest so far: ${best.name}, ${plural(best.sessions, "session")}.`
      : " We found no sets with a weight and reps.";
    return problem("Not enough yet", `Aplomb needs six sessions of the same lift, spread over four weeks.${closest}`);
  }
  lines = story.lifts.map(makeLine);
  current = 0;
  lifts.replaceChildren(...lines.map((l, i) => new Option(l.lift.name, i)));
  lifts.closest("label").hidden = lines.length < 2;
  $("waiting").hidden = true;
  $("trouble").hidden = true;
  root.classList.add("is-told");
  player ??= createPlayer({
    scroller: $("scroller"), stage: root, canvas: $("scene"), texts: $("texts"), progress: $("progress"),
    next: $("next"), skip: $("skip"), onEnd: writeEnd,
  });
  endBox.hidden = false;
  const news = since(lines[0], before);
  if (news) player.load(lines[0], endBox, { beats: [news, lines[0].lift.beats.at(-1)] });
  else player.load(lines[0], endBox, { at: straight || before ? -1 : 0 });
}

// ——— commandes du dernier écran ———

const share = createShare($("share-dialog"));
$("share").addEventListener("click", () => share.open(lines[current]));
$("replay").addEventListener("click", () => player.load(lines[current], endBox));
$("menu").addEventListener("click", () => $("menu-dialog").showModal());
document.querySelectorAll("dialog").forEach((d) => {
  d.addEventListener("click", (e) => (e.target === d || e.target.closest("[data-close]")) && d.close());
});
lifts.addEventListener("change", () => {
  current = +lifts.value;
  player.change(lines[current]);
});
function showUnit() {
  document.querySelectorAll("[data-unit]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.unit === getUnit()));
}
document.querySelectorAll("[data-unit]").forEach((b) =>
  b.addEventListener("click", () => {
    setUnit(b.dataset.unit);
    showUnit();
    player.write();
  }),
);
$("forget")?.addEventListener("click", () => {
  forget();
  location.assign("/?forgotten");
});

// ——— départ ———

async function start() {
  showUnit();
  await fontsReady();
  if (root.dataset.source === "example") {
    const r = await fetch("/api/example");
    if (!r.ok) throw new Error("We couldn't load Sam's curve. Check your network and try again.");
    return tell((await r.json()).story);
  }
  const before = recall();
  const arriving = new URLSearchParams(location.search).get("from");
  if (arriving === "hevy") {
    const falling = rain($("scene"), root);
    let seen = 0;
    try {
      const fresh = await readHevy(({ dots, done, total }) => {
        falling.add(dots);
        seen += dots.length;
        $("waiting-text").textContent = done < total ? `${seen} sessions so far.` : `${seen} sessions. Drawing your line.`;
      });
      keep(fresh, "hevy");
      history.replaceState(null, "", "/story");
      await new Promise((ok) => setTimeout(ok, 1500)); // laisser tomber les dernières
      tell(fresh, { before });
    } finally {
      falling.stop();
    }
    return;
  }
  if (!before) return problem("No curve here yet", "This browser has no copy of your sessions. Start from the home page.");
  if (arriving) history.replaceState(null, "", "/story");
  tell(before.story, { straight: arriving !== "file" });
}

start().catch((e) => problem("That didn't work", e.message || "Something went wrong. Try again in a minute."));
