# Données brutes (non incluses dans le dépôt)

Les films de caméra rapide (≈ 1,5 Go, TIF 1024×1024, 12 bits) ne sont pas versionnés.

Pour relancer `2. Code/suivi_bulle.py`, placer ici les dossiers fournis par la caméra, rangés par TP, **avec exactement ces noms** (ce sont ceux attendus par le dictionnaire `EXPERIENCES` de `suivi_bulle.py`) :

```
1. Photos/
├── TP2/
│   ├── bulles 2000_C001H001S0001_S1/                        (2000 images/s, expérience « TP2_2000 »)
│   └── bulles 3000_C001H001S0001_S1/                        (3000 images/s, expérience « TP2_3000 »)
└── TP3/
    └── bulles 2000 avec huile pression 7 v2_C001H001S0001_S1/   (eau + huile d'olive, 2000 images/s, « TP3_huile »)
```

Chaque dossier contient les `.tif` numérotés et un fichier `.cihx` (cadence, temps d'exposition), lu automatiquement.

Pour un nouveau film : le placer dans `TPx/`, puis ajouter une entrée dans `EXPERIENCES` (en tête de `suivi_bulle.py`) avec le chemin relatif à ce dossier. Le script `vitesse_fluide.py` utilise la même organisation (variable `DOSSIER`).

Sans les films, on peut quand même vérifier le code avec les tests sur images synthétiques : `pytest` depuis la racine du dépôt.
