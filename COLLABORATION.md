# COLLABORATION

Journal de tout ce qui est fait sur le projet, en particulier les décisions techniques. Il sert à ne jamais se
poser deux fois la même question : le lire avant de commencer une session, ajouter une entrée à la fin.
La plus récente en haut. Une décision qui s'écarte d'un défaut de STACK.md (§5) est obligatoirement notée ici.

Format d'une entrée :

```
## AAAA-MM-JJ — sujet (qui)

- Fait : ce qui a changé, du point de vue de l'utilisateur puis des données (tables, routes, tâches).
- Décision : ce qui a été choisi — pourquoi — ce qui a été écarté.
- Question ouverte : ce qui reste à trancher, et par qui.
- À suivre : → TODO.md
```

<!-- entrées -->

## 2026-12-26 — Première mise en ligne

- Fait : dépôt passé en public par Gaëtan, premier déploiement réussi sur https://aplomb.ebgn.fr (page d'accueil seule).

## 2026-12-26 — Pitch validé (Gaëtan)

- Fait : textes visibles passés en anglais (accueil, page d'erreur, messages réseau, langue de la page et du manifeste).
- Décision : interface en anglais — le concours et le public Hevy sont internationaux — français écarté.
- Décision : nom affiché chez Hevy « Aplomb, strength curve for Hevy » ; catégorie Data visualization plutôt
  qu'Insight, critères des deux à comparer avant de candidater.
- Décision : fini quand le site est en ligne et la candidature déposée ; pas de nombre minimal de testeurs.
- Décision : première version limitée au pitch ; lien entre ruptures et entraînement, volume contre progression et
  carte de chaleur reportés (TODO.md, « Pistes long terme »).
- Fait : le nom `aplomb` est libre sur le VPS (confirmé par Gaëtan).

## 2026-12-26 — Création

- Projet `aplomb` initialisé depuis friponetgalopin/boilerplate v1.6.2, domaine `aplomb.ebgn.fr`.
- Fait : PITCH.md et TODO.md remplis d'après le bilan du projet ; la page d'accueil n'a qu'un titre et une phrase.
- Décision (validée par Eliott le 19 décembre) : la connexion OAuth Hevy remplace le verrou par code d'accès (STACK.md
  §1 règle 11) — chacun ne voit que ses propres données — session en cookie signé (§8).
- Décision : rafraîchissement des jetons Hevy sous verrou SQLite (`BEGIN IMMEDIATE`) — chaque refresh token ne sert
  qu'une fois et deux instances tournent sur le VPS.
- Décision : historique Hevy mis en cache dans SQLite — le quota d'appels est partagé entre les projets du VPS.
- Question ouverte : ce que les Developer Terms de Hevy autorisent à stocker — à vérifier avant d'écrire le cache.
