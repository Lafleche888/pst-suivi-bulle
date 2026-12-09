# Historique du projet PST : point de reprise du 9 décembre 2026

Ce fichier suit `Historique_projet_PST_2026-11-09.md`.

## Demande traitée

- **Code.** Enrichir le code du TP2 avec la même méthode et l'appliquer à toutes les images (TP2 et TP3, où l'eau est surmontée d'huile d'olive). Le code doit identifier une bulle distincte, en extraire une séquence d'images, et donner son contour, son barycentre, sa vitesse et les forces.
- **Diaporama.** L'enrichir selon les consignes du mail du professeur :
  - 15 min de présentation puis 10 min de discussion ;
  - contenu : enjeux, expériences et enseignements, traitements de données, suites avec un objectif clair ;
  - envoi des diapositives avant le **15 décembre à 13 h 30** ;
  - comité de pilotage n°2 le **2 février à partir de 9 h 30**.

## Ce qui a été fait

### Code

- Les fonctions ont été déplacées dans `outils_bulles.py` ; `suivi_bulle.py` devient le script principal, organisé en étapes 1 à 8.
- Un **catalogue automatique** des bulles distinctes remplace la sélection manuelle. Il associe les bulles par la méthode hongroise et recolle les trajectoires coupées.
- Les réglages manuels `REINIT` et `PHASE3` sont remplacés par un critère automatique : le contour sert au suivi s'il s'appuie à au moins 95 % sur de vrais bords.
- La vitesse fusionne la corrélation sous-pixel avec le barycentre (filtre complémentaire). Le bruit est divisé par 5 au TP3.
- Ajouts physiques : calcul des forces, détection de la phase de montée libre, nombres sans dimension, régime de Clift, comparaison à 5 modèles de vitesse.
- Les propriétés de l'huile d'olive sont prises en compte (viscosité 80 mPa·s), ainsi que la tension interfaciale eau / huile.
- Statistiques sur tout le catalogue : fréquence de détachement, temps de croissance, débit d'air.
- Nouveau script `vitesse_fluide.py` (flux optique), en attente du TP4.

### Diaporama

`Presentation_Jalon1_bulle.pptx` contient 15 diapositives et 4 annexes, avec les notes de l'orateur.

### Validation

Sur le TP2, le barycentre automatique est à **1,3–1,5 px** du suivi manuel de novembre (images 90 à 240).

## Lien entre le TP1 (film liquide) et les bulles

Au TP1, on mesurait l'épaisseur d'un film liquide grâce à un bloc de résine contenant des particules immobiles. Le lien avec les bulles : quand une bulle s'écrase sous l'interface eau / huile (pendant environ 15 ms au TP3), un **film d'eau** se draine entre la bulle et l'huile. C'est l'épaisseur de ce film qui décide si la bulle traverse et combien d'eau elle entraîne. La même technique de mesure pourrait servir à suivre ce film.

## Points ouverts, par priorité

1. **Mesurer l'échelle** : filmer une réglette dans le plan de la bulle, et mesurer la réfraction `gx`. Tant que ce n'est pas fait, les m/s et les forces restent provisoires.
2. **TP4 avec colorant** : mesurer la vitesse du liquide autour de la bulle avec `vitesse_fluide.py`.
3. Mesurer la viscosité réelle de l'huile et la température de l'essai.
4. Améliorer la détection dans l'huile et le contour quand la bulle touche le tube.
5. Faire varier la pression d'injection, pour étudier la taille et la fréquence des bulles.

## Sources principales

- LGPM, fiche du dispositif d'étude des films liquides (HCERES 2024).
- STLE, *Tribology & Lubrication Technology*, juillet 2024 : « Bubble trouble in electric vehicle fluids ».
- MDPI, *Lubricants* 13(2), article 53 (2025) : aération des fluides de transmission électrique.
- Tomiyama et al. (1998), JSME Int. J. B 41(2) : traînée des bulles.
- Kemiha et al. ; Dietrich et al. (2008) : passage d'une bulle à travers une interface liquide / liquide.
- Propriétés et viscosité de l'huile d'olive : *Grasas y Aceites* ; O'Meara 2017.

La thèse HAL tel-04506431 n'a pas pu être lue, car le site bloque les accès automatisés : il faut la consulter à la main.
