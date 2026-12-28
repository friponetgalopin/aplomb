// Poids, dates et petites phrases. Le serveur envoie des balises ([[kg:88.1]]…) ; ici on les écrit en kg ou en lb.

const LB = 0.45359237;
const KEY = "aplomb:unit";
export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

const saved = () => {
  try { return localStorage.getItem(KEY); } catch { return null; }
};
let unit = saved() || (/-(US|LR|MM)$/i.test(navigator.language || "") ? "lb" : "kg");

export const getUnit = () => unit;
export function setUnit(value) {
  unit = value;
  try { localStorage.setItem(KEY, value); } catch { /* navigation privée : l'unité vaut pour cette page */ }
}

const nb = "\u00a0";
export const inUnit = (kg) => (unit === "lb" ? kg / LB : kg);
export const fromUnit = (value) => (unit === "lb" ? value * LB : value);
export const level = (kg) => `${Math.round(inUnit(kg))}${nb}${unit}`;
export const gap = (a, b) => Math.abs(Math.round(inUnit(b)) - Math.round(inUnit(a)));
export const change = (a, b) => {
  const d = Math.round(inUnit(b)) - Math.round(inUnit(a));
  return `${d > 0 ? "+" : d < 0 ? "−" : ""}${Math.abs(d)}${nb}${unit}`;
};
export const percent = (a, b) => {
  const d = Math.round((b / a - 1) * 100);
  return `${d > 0 ? "+" : d < 0 ? "−" : ""}${Math.abs(d)}%`;
};
export const set = (weight, reps) => {
  const w = unit === "lb" ? Math.round((weight / LB) * 2) / 2 : Math.round(weight * 100) / 100;
  return `${w}${nb}${unit}${nb}×${nb}${reps}`;
};

// hide : version sans kilos, pour partager sans dire combien
export const say = (text) =>
  text.replace(/\[\[(\w+):([\d.]+)(?::([\d.]+))?\]\]/g, (_, kind, a, b) => {
    if (kind === "kg") return level(+a);
    if (kind === "diff") return change(+a, +b);
    if (kind === "gap") return `${gap(+a, +b)}${nb}${unit}`;
    return set(+a, +b);
  });

export const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
