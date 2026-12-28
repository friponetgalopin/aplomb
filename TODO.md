# TODO

Tailles (charge estimée, temps de travail effectif) :
**XS** < 1 h · **S** ≈ une demi-journée · **M** ≈ une journée · **L** 2 à 3 jours · **XL** plus de 3 jours (à découper).

Une ligne par tâche : `- [ ] [S] Verbe + objet — précision (origine : REVIEW 2026-12-11, raccourci, idée…)`.
Cocher quand c'est fait **et** en ligne. Dans chaque rubrique, du plus urgent au moins urgent.

## Bugs

## Prototype en cours (jusqu'au critère « Fini quand » de PITCH.md)

- [x] [XS] Passer le dépôt en public, puis lancer le premier déploiement : Actions, deploy, Run workflow (Gaëtan)
- [ ] [XS] Trancher les décisions listées dans la demande de fusion de la branche `recit` (Gaëtan)
- [ ] [XS] Lire les Developer Terms de Hevy : partage d'images, copie dans le navigateur, compte Pro (Gaëtan)
- [ ] [XS] Créer l'app « Aplomb, strength curve for Hevy » sur developers.hevy.com : callback `https://aplomb.ebgn.fr/auth/hevy/callback`, scope `read-workout` ; elle ne se modifierait plus ensuite, relire avant de valider (Gaëtan)
- [ ] [XS] Poser `APLOMB_HEVY_CLIENT_ID` et `APLOMB_HEVY_CLIENT_SECRET` dans `/home/aplomb/env` sur le VPS (Eliott)
- [x] [M] Moteur : niveau, chapitres, phrases (`app/courbe/`)
- [x] [M] Connexion Hevy et lecture en flux, sans historique gardé (`app/hevy.py`)
- [x] [M] Récit, lecture au doigt, image et vidéo à partager (`app/static/js/scene/`)
- [ ] [S] Essayer la connexion avec le vrai Hevy : testée seulement contre `tests/faux_hevy.py`
- [ ] [S] Essayer partage et vidéo sur un vrai iPhone et un vrai Android
- [ ] [S] Tester avec quelques potes — 10 comptes Hevy au maximum avant la revue
- [ ] [XS] Demander tôt la revue d'intégration sur le portail Hevy, délai inconnu (Gaëtan)
- [ ] [XS] Comparer les critères de Data visualization et d'Insight avant de candidater
- [ ] [S] Déposer la candidature avant le 16 janvier 2027 : lien, dépôt, trois captures (Gaëtan)

## Améliorations

## Pistes long terme

- [ ] [M] Relier chaque rupture à ce qui a changé dans l'entraînement (fréquence, volume)
- [ ] [M] Onglet volume ou fréquence contre progression
- [ ] [M] Carte de chaleur semaines × groupes musculaires
