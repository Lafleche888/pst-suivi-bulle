# PST – Détachement et remontée d'une bulle (imagerie rapide)

Projet Scientifique Transversal (CentraleSupélec, 2026-2027). Nous étudions les **phases 3 et 4** du cycle d'une bulle : le **détachement** de l'orifice et la **remontée** jusqu'à l'interface. L'application visée est le **refroidissement des moteurs de véhicules électriques** : l'air entraîné dans l'huile de refroidissement et de lubrification modifie les échanges thermiques.

À partir d'une banque d'images de caméra rapide, le code :

- repère les bulles distinctes ;
- en choisit une et reconstruit sa séquence d'images, de l'image x à l'image y ;
- trace son contour et calcule son barycentre, sa vitesse, sa déformation et les forces qui s'exercent sur elle.

> **État (9 décembre 2026)** : les mesures sont fiables **en pixels**. L'échelle en mm par pixel n'a pas encore été mesurée : elle est **estimée** à partir d'un modèle de vitesse (±20 %). Les forces et les grandeurs en m/s restent donc **provisoires** tant qu'aucune réglette n'a été filmée.

## Contenu

| Élément | Rôle |
|---|---|
| `2. Code/suivi_bulle.py` | **Script principal** (étapes 1 à 8) : choix de la bulle, suivi, vitesse, forces, figures, statistiques |
| `2. Code/outils_bulles.py` | Bibliothèque de fonctions commentées : lecture des films, fond, détection, catalogue, contour, vitesse, physique |
| `2. Code/etalonnage_reglette.py` | Étalonnage : échelle `mm_par_px` et effet loupe `gx` à partir d'une réglette filmée (voir Calibration) |
| `2. Code/vitesse_fluide.py` | Vitesse du liquide autour de la bulle par flux optique, prévu pour le TP4 avec colorant |
| `2. Code/resultats/<EXPERIENCE>/` | Résultats par expérience (voir ci-dessous) |
| `2. Code/resultats/archive_TP2_novembre/` | Anciens résultats du TP2 (novembre), gardés comme référence |
| `3. Rapport/Diaporamas/Jalon1_decembre/Presentation_Jalon1_bulle.pptx` (+ `.pdf`) | Diaporama du comité de pilotage n°1 (15 min + annexes) |
| `3. Rapport/Diaporamas/Jalon1_decembre/source_diaporama/` | Script `deck.js` et images utilisées pour générer le diaporama |
| `3. Rapport/Diaporamas/Archive_novembre/Presentation_analyse_bulle.pptx` | Ancien diaporama (novembre) |
| `3. Rapport/Historiques/Historique_projet_PST_*.md` | Historiques détaillés et points de reprise |
| `1. Photos/TP2/`, `1. Photos/TP3/` | Films bruts (TIF + `.cihx`), **non versionnés** car trop lourds |

## Installation

Python 3.9 ou plus récent :

```bash
pip install numpy opencv-python scikit-image scipy matplotlib pandas
```

## Utilisation

Lancer depuis le dossier `2. Code` :

```bash
python suivi_bulle.py                        # TP3 (eau + huile d'olive), bulle choisie automatiquement
python suivi_bulle.py TP3_huile 7            # bulle n°7 du catalogue
python suivi_bulle.py TP2_3000 90,673,776    # la bulle visible à l'image 90, au point (x=673, y=776)
```

Les réglages se trouvent en tête de `suivi_bulle.py` :

- `EXPERIENCE` ;
- `BULLE` : `"auto"`, un numéro, ou `(image, x, y)` ;
- `IMAGE_DEBUT` et `IMAGE_FIN` ;
- `ENREGISTRER_SEQUENCE` ;
- les propriétés de chaque expérience dans le dictionnaire `EXPERIENCES` : zone, liquides, position de l'interface, `mm_par_px`, `gx`.

Un calcul complet prend quelques minutes.

**Toujours regarder d'abord `controle_contours.mp4`** (contour rouge et barycentre) avant de croire les courbes.

### Fichiers produits (`resultats/<EXPERIENCE>/`)

| Fichier | Contenu |
|---|---|
| `catalogue_bulles.png`, `catalogue_points.csv` | Toutes les bulles détectées et leurs trajectoires |
| `bulle_XX/suivi_bulle.csv` | Une ligne par image : barycentre, axes, aire, vitesses, accélérations, forces |
| `bulle_XX/analyse_bulle.png` | Six graphiques : trajectoire, vitesse, déformation, forces… |
| `bulle_XX/controle_contours.png` / `.mp4` | Contrôle visuel du contour |
| `bulle_XX/sequence/` | Séquence d'images recadrées sur la bulle (lourde, non versionnée) |
| `bulle_XX/traversee_interface.png` | Passage eau → huile (TP3) |
| `bulle_XX/bilan.json` | Nombres sans dimension (Re, Eo, We, Mo), régime, comparaison aux modèles |
| `statistiques_bulles.csv/.png`, `statistiques_bilan.json` | Fréquence de détachement, temps de croissance, vitesses moyennes, débit d'air |

## Méthode (résumé)

**Fond → détection → catalogue → contour précis → vitesse → forces.**

1. **Fond.** L'image de fond est la médiane de 100 images, avec une correction du scintillement de l'éclairage.
2. **Détection.** On garde ce qui diffère du fond (seuil robuste fondé sur la MAD). Une bulle est dite « distincte » si elle est compacte (solidité ≥ 0,8) et ne touche pas le bord de la zone.
3. **Catalogue.** Chaque bulle reçoit un numéro qu'elle garde d'une image à l'autre. On prédit sa position à vitesse constante, puis on associe les bulles par la méthode hongroise. Les trajectoires coupées sont recollées.
4. **Contour précis.** On garde la méthode du TP2 : la programmation dynamique cherche, sur 360 angles, le contour continu qui suit les bords réellement visibles. Le contour sert à suivre l'image suivante seulement s'il s'appuie à au moins 95 % sur de vrais bords. Ce critère automatique remplace les réglages manuels `REINIT` et `PHASE3`.
5. **Vitesse.** Le déplacement est mesuré au sous-pixel par corrélation d'images, puis fusionné avec le barycentre du contour. On dérive ensuite avec un filtre de Savitzky-Golay. Le bruit sur la vitesse est divisé par 5 au TP3 et par 2,3 au TP2.
6. **Forces.**
   - Poussée d'Archimède, poids et inertie avec masse ajoutée (C_A = 0,5).
   - La **traînée est déduite du bilan** des forces, puis comparée au modèle de Tomiyama (1998).
   - Pour la phase où la bulle remonte librement, on calcule Re, Eo, We et Mo et on situe le régime sur la carte de Clift.

## Principaux résultats

| | TP3 (bulle 7, eau puis huile d'olive) | TP2 (bulle de l'image 90, eau) |
|---|---|---|
| Suivi | images 259 → 622 (182 ms), de la buse à l'interface | images 1 → 376, de la naissance sur la pierre à la mousse |
| Vitesse de montée libre | 1 953 px/s (±23 %, oscillations) | 3 516 px/s |
| Rapport d'axes | ≈ 1,9 (bulle ellipsoïdale qui oscille) | 1,0 → 2,9 |
| Validation | écart centre / barycentre 2,8 % | écart de 1,3 à 1,5 px avec le suivi manuel de novembre |

Statistiques du TP3 :

- **Détachement.** Une bulle toutes les 76 ± 2 ms, soit 13,1 Hz. La croissance dure de 38 à 70 ms.
- **Vitesse eau / huile.** La bulle monte 1,37 fois plus vite dans l'eau que dans l'huile. Ce rapport ne dépend pas de l'échelle ; le modèle prévoit environ 1,2.
- **Huile d'olive.** Sa viscosité est **80 fois** celle de l'eau, donc Re ≈ 18 dans l'huile contre ≈ 2 300 dans l'eau. La formule de Stokes ou Hadamard n'y est pas valable : il faut un modèle comme celui de Tomiyama.

## Calibration (à faire en priorité)

L'échelle actuelle est estimée en ajustant la vitesse mesurée sur un modèle, ce qui rend la comparaison mesure / modèle **circulaire**. Pour la mesurer :

1. Filmer une **réglette** dans le plan de la bulle et renseigner `mm_par_px` dans `EXPERIENCES`, avec l'outil `etalonnage_reglette.py` (protocole ci-dessous).
2. À défaut, utiliser des repères dont on connaît la taille :
   - la bouteille du TP3 mesure environ 625 px de large à y = 800 ;
   - le tube d'injection mesure environ 30 px.
3. **Réfraction** : une paroi courbe remplie d'eau grossit l'image horizontalement. Le paramètre `gx` (1 par défaut) corrige les tailles horizontales. Il se mesure en comparant la réglette filmée dans l'eau et dans l'air.

### Protocole de la réglette

**Matériel** : réglette transparente ou fine graduée au **millimètre** (bien contrastée sous le rétroéclairage), la même bouteille, la caméra rapide.

**Règle d'or** : ne toucher à rien entre le film de bulles et la réglette (position de la caméra, zoom, mise au point, résolution, recadrage). Si un seul réglage change, l'échelle ne vaut plus pour le film. Les films TP2 et TP3 déjà tournés ne peuvent donc être étalonnés que si le montage est remis exactement à l'identique ; sinon, voir « Sans réglette » plus bas.

1. **Placer la réglette dans le plan de la bulle** : à la verticale de la buse, à la même distance de la caméra que la bulle. Une erreur de profondeur de 1 cm change l'échelle d'environ 1 cm / (distance caméra-bulle), soit ≈ 2 % à 50 cm.
2. Filmer quelques images (une seule suffit) dans quatre positions :
   | prise | bouteille | réglette | sert à |
   |---|---|---|---|
   | `eau_verticale` | pleine d'eau | verticale | **`mm_par_px`** (échelle verticale) |
   | `eau_horizontale` | pleine d'eau | horizontale, même hauteur que la bulle | **`gx`** (effet loupe de la paroi courbe) |
   | `air_verticale` | vide | verticale | contrôle |
   | `air_horizontale` | vide | horizontale | contrôle : sans liquide, gx ≈ 1 |
   Pour le TP3, refaire `eau_verticale` / `eau_horizontale` dans l'huile si l'on veut l'échelle au-dessus de l'interface.
3. Pour chaque prise, lancer (une fenêtre s'ouvre : cliquer deux points le long des graduations) :
   ```
   python etalonnage_reglette.py "chemin/image.tif" eau_verticale --mm 50
   ```
   `--mm 50` (facultatif) indique que les deux points cliqués sont deux graduations distantes de 50 mm : le script compare alors cette mesure au clic avec la mesure par transformée de Fourier des graduations (précise au centième de pixel). Une figure de contrôle est écrite dans `resultats/etalonnage/`.
4. Combiner : `python etalonnage_reglette.py --bilan` affiche les valeurs `mm_par_px` et `gx` à recopier dans `EXPERIENCES`, puis relancer `suivi_bulle.py`.

**Sans réglette** (montage démonté) : mesurer au pied à coulisse un objet visible dans le film, situé dans le plan de la bulle (diamètre extérieur du tube d'injection, par exemple), puis cliquer ses deux bords sur une image du film :
`python etalonnage_reglette.py "image_du_film.tif" tube --mm 6.0 --clic-seul`. Précision ≈ 2 px / taille de l'objet en px (≈ 7 % pour un tube de 30 px), donc moins bonne qu'une réglette, mais indépendante du modèle de vitesse. Attention : une largeur mesurée dans l'eau contient l'effet loupe (elle donne mm_par_px / gx) ; préférer une longueur **verticale** connue, ou mesurer gx à part.

## Limites

- L'échelle est estimée, et la réfraction n'est pas corrigée.
- Le contour est faussé quand la bulle glisse contre le tube.
- Dans l'huile, la bulle n'est détectée que partiellement.
- Au TP2, les statistiques sur l'essaim sont peu fiables : on ne garde que les trajectoires qui passent le filtre de qualité R².
- La vitesse du liquide (`vitesse_fluide.py`) attend le **TP4 avec colorant** : sans traceur, le flux optique ne voit que les bords des bulles.

Pour le détail des choix et le point de reprise, voir `3. Rapport/Historiques/Historique_projet_PST_2026-12-09.md`.
