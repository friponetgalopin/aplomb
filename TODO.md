# TODO

Tailles (charge estimée, temps de travail effectif) :
**XS** < 1 h · **S** ≈ une demi-journée · **M** ≈ une journée · **L** 2 à 3 jours · **XL** plus de 3 jours (à découper).

Une ligne par tâche : `- [ ] [S] Verbe + objet — précision (origine : REVIEW 2026-12-11, raccourci, idée…)`.
Cocher quand c'est fait **et** en ligne. Dans chaque rubrique, du plus urgent au moins urgent.

## Bugs

## Prototype en cours (jusqu'au critère « Fini quand » de PITCH.md)

- [x] [XS] Passer le dépôt en public, puis lancer le premier déploiement : Actions, deploy, Run workflow (Gaëtan)
- [ ] [XS] Lire les Developer Terms de Hevy, surtout ce qu'on a le droit de stocker (Gaëtan)
- [ ] [XS] Créer l'app « Aplomb, strength curve for Hevy » sur developers.hevy.com : callback `https://aplomb.ebgn.fr/auth/hevy/callback`, scopes `read-workout` et `read-exercise` (Gaëtan)
- [ ] [XS] Poser `APLOMB_HEVY_CLIENT_ID` et `APLOMB_HEVY_CLIENT_SECRET` dans `/home/aplomb/env` sur le VPS (Eliott)
- [ ] [M] Prototyper l'analyse sur un export Hevy : tendance, zone probable, ruptures datées, projection à 8 semaines
- [ ] [M] Écrire `app/hevy.py` : connexion OAuth, session, rafraîchissement des jetons sous verrou SQLite
- [ ] [M] Mettre l'historique en cache dans SQLite — 1 000 requêtes / 5 min par IP, partagées avec les autres projets du VPS
- [ ] [S] Plan de design (couleurs, polices, mise en page), icône et écran de référence
- [ ] [M] Construire l'écran de la courbe — dates en anglais, `date_fr` ne convient pas
- [ ] [S] Soigner les comptes peu remplis (moins de 10 séances, aucun grand mouvement) et le refus d'accès
- [ ] [S] Tester avec quelques potes — 10 comptes Hevy au maximum avant la revue
- [ ] [XS] Demander tôt la revue d'intégration sur le portail Hevy, délai inconnu (Gaëtan)
- [ ] [XS] Comparer les critères de Data visualization et d'Insight avant de candidater
- [ ] [S] Déposer la candidature avant le 16 janvier 2027 : lien, dépôt, trois captures (Gaëtan)

## Améliorations

## Pistes long terme

- [ ] [M] Relier chaque rupture à ce qui a changé dans l'entraînement (fréquence, volume)
- [ ] [M] Onglet volume ou fréquence contre progression
- [ ] [M] Carte de chaleur semaines × groupes musculaires
