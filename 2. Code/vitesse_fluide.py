# ============================================================
# PST – VITESSE DU FLUIDE AUTOUR DE LA BULLE (préparation du TP 4, colorant)
#
# Principe : FLOT OPTIQUE (méthode de Farnebäck, OpenCV). Entre deux images successives, on cherche
# de combien de pixels chaque petit motif de l'image (filet de colorant, particule, tache) s'est déplacé.
# Divisé par Δt, cela donne un champ de vitesse du FLUIDE (là où il y a du colorant ou des traceurs).
# C'est la technique utilisée au LGPM / EM2C pour les films liquides (Iyer et al., 2023).
#
# ⚠ Le flot optique ne voit que ce qui est TEXTURÉ : dans de l'eau claire, il ne mesure rien.
#   Il faut du colorant (filets fins, pas une tache uniforme) ou des particules en suspension.
# ⚠ Les pixels occupés par la bulle sont exclus (on veut le liquide, pas la bulle).
#
# Lancement :  python vitesse_fluide.py            (paramètres ci-dessous)
# Sorties    :  resultats/<EXPERIENCE>/fluide/champ_vitesse.png, profil_vitesse.csv
# ============================================================
import os, sys
import numpy as np, cv2, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from outils_bulles import Film, calculer_fond, masque_mouvement

# ------------------------------------------------------------
# PARAMÈTRES
# ------------------------------------------------------------
PHOTOS = os.path.join(ICI, "..", "1. Photos")
EXPERIENCE = "TP3_huile"                                   # nom du dossier de sortie
DOSSIER = "TP3/bulles 2000 avec huile pression 7 v2_C001H001S0001_S1"   # film à analyser (TP 4 : le film avec colorant)
ZONE = (520, 820, 420, 1000)                               # (x1, x2, y1, y2) zone étudiée
IMAGES = range(300, 340)                                   # paires d'images moyennées (n, n+1)
MM_PAR_PX = None                                           # échelle (None = résultats en px/s)
EXCLURE_BULLE = True                                       # masquer les pixels de la bulle
PAS_FLECHES = 16                                           # une flèche tous les 16 px

# ------------------------------------------------------------
film = Film(os.path.join(PHOTOS, DOSSIER))
fps = film.fps or 2000
x1, x2, y1, y2 = ZONE
fond = calculer_fond(film, ZONE, n_echantillons=60) if EXCLURE_BULLE else None
somme = np.zeros((y2 - y1, x2 - x1, 2), np.float64)
poids = np.zeros((y2 - y1, x2 - x1), np.float64)


def en_8bits(im):
    roi = im[y1:y2, x1:x2]
    return (255 * (roi / np.percentile(roi, 99.5)).clip(0, 1)).astype(np.uint8)


for n in IMAGES:
    a, b = film.lire(n, ZONE), film.lire(n + 1, ZONE)
    flot = cv2.calcOpticalFlowFarneback(en_8bits(a), en_8bits(b), None, pyr_scale=0.5, levels=3, winsize=21,
                                        iterations=5, poly_n=7, poly_sigma=1.5, flags=0)
    ok = np.ones(poids.shape, bool)
    if EXCLURE_BULLE:
        bulle = masque_mouvement(a, fond, ZONE)[y1:y2, x1:x2]
        bulle = cv2.dilate(bulle.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
        ok &= ~bulle
    somme[ok] += flot[ok]
    poids[ok] += 1

moy = somme / np.maximum(poids, 1)[..., None]
u, v = moy[..., 0] * fps, -moy[..., 1] * fps                 # px/s ; v > 0 = vers le haut
echelle, unite = (MM_PAR_PX * 1e-3, "m/s") if MM_PAR_PX else (1.0, "px/s")
u, v = u * echelle, v * echelle
norme = np.hypot(u, v)
norme[poids == 0] = np.nan

SORTIE = os.path.join(ICI, "resultats", EXPERIENCE, "fluide")
os.makedirs(SORTIE, exist_ok=True)
fig, ax = plt.subplots(1, 2, figsize=(14, 7))
ax[0].imshow(film.brute(IMAGES[0])[y1:y2, x1:x2], cmap="gray", extent=(x1, x2, y2, y1))
yy, xx = np.mgrid[y1:y2:PAS_FLECHES, x1:x2:PAS_FLECHES]
U = u[::PAS_FLECHES, ::PAS_FLECHES]
V = v[::PAS_FLECHES, ::PAS_FLECHES]
ax[0].quiver(xx, yy, U, V, norme[::PAS_FLECHES, ::PAS_FLECHES], cmap="viridis", angles="xy")
ax[0].set(title=f"Champ de vitesse moyen ({len(IMAGES)} paires d'images)")
im = ax[1].imshow(norme, extent=(x1, x2, y2, y1), cmap="viridis")
plt.colorbar(im, ax=ax[1], label=f"|vitesse| [{unite}]")
ax[1].set(title="Norme de la vitesse (blanc = bulle exclue / pas de mesure)")
fig.tight_layout()
fig.savefig(os.path.join(SORTIE, "champ_vitesse.png"), dpi=130)

# Profil : vitesse verticale moyenne par ligne (utile pour voir le sillage au-dessus/au-dessous de la bulle)
pd.DataFrame(dict(y_px=np.arange(y1, y2), vy_moy=np.nanmean(np.where(poids > 0, v, np.nan), axis=1),
                  n_mesures=poids.sum(1))).to_csv(os.path.join(SORTIE, "profil_vitesse.csv"), index=False)
print("Champ de vitesse enregistré dans", SORTIE)
