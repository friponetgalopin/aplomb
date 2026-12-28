// La copie du récit dans ce navigateur : c'est la seule. Elle s'efface seule après 30 jours, ou sur demande.

const KEY = "aplomb:story";
const DAYS = 30;

export function recall() {
  try {
    const copy = JSON.parse(localStorage.getItem(KEY));
    if (copy?.v === 1 && Date.now() - copy.saved < DAYS * 864e5 && copy.story.lifts.length) return copy;
    localStorage.removeItem(KEY);
  } catch { /* stockage bloqué ou copie illisible : comme une première visite */ }
  return null;
}

export function keep(story, from) {
  try {
    localStorage.setItem(KEY, JSON.stringify({ v: 1, saved: Date.now(), from, story }));
    return true;
  } catch {
    return false;
  }
}

export function forget() {
  try { localStorage.removeItem(KEY); } catch { /* rien à effacer */ }
}
