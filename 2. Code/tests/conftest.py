# ============================================================
# Outils communs aux tests : fabrication de FILMS SYNTHÉTIQUES de bulles.
#
# Les vrais films (1,5 Go) ne sont pas dans le dépôt. Pour vérifier le code sans eux, on fabrique
# un petit film dont on connaît la vérité exacte : position du centre, demi-axes, vitesse.
# Le film est écrit comme celui de la caméra Photron : des .tif 16 bits numérotés + un fichier .cihx.
# ============================================================
import os, sys

import cv2
import numpy as np
import pytest

CODE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, CODE)

TAILLE = 256                    # images carrées de 256 × 256 px
FOND = 0.6                      # niveau du fond (fraction de la pleine échelle)
CONTRASTE = 0.30                # la bulle est plus sombre que le fond de 0,30 (ombroscopie)
BRUIT = 0.004                   # bruit gaussien (écart-type) ajouté à chaque image


def image_bulles(bulles, taille=TAILLE, bruit=BRUIT, graine=0):
    """Image synthétique (valeurs 0-1) : fond légèrement dégradé + bulles sombres elliptiques à bord doux.
    bulles = liste de (xc, yc, a, b) : centre et demi-axes horizontal / vertical, en pixels."""
    rng = np.random.default_rng(graine)
    yy, xx = np.mgrid[:taille, :taille].astype(np.float64)
    im = FOND + 0.05 * (xx / taille - 0.5)                       # éclairage non uniforme (absorbé par le fond)
    for xc, yc, a, b in bulles:
        r = np.sqrt(((xx - xc) / a) ** 2 + ((yy - yc) / b) ** 2)
        dist = (r - 1) * np.sqrt(a * b)                          # distance au bord (approchée), en px
        couverture = np.clip(0.5 - dist, 0, 1)                   # bord anti-crénelé sur 1 px
        im = im - CONTRASTE * couverture
        im = im + 0.15 * np.clip(0.5 - (np.hypot(xx - xc, yy - yc) - 0.25 * min(a, b)), 0, 1)  # reflet central
    im = cv2.GaussianBlur(im, (0, 0), 0.8)                       # flou optique
    return np.clip(im + rng.normal(0, bruit, im.shape), 0, 1)


def ecrire_film(dossier, images, fps=1000, obturation=20000):
    """Écrit les images comme la caméra : TIF 16 bits (12 bits utiles décalés, plein échelle 65520) + .cihx."""
    os.makedirs(dossier, exist_ok=True)
    for n, im in enumerate(images, start=1):
        cv2.imwrite(os.path.join(dossier, f"synthese_{n:06d}.tif"), np.round(im * 65520).astype(np.uint16))
    with open(os.path.join(dossier, "synthese.cihx"), "w", encoding="utf-8") as f:
        f.write(f"<cih><recordInfo><recordRate>{fps}</recordRate>"
                f"<shutterSpeed>{obturation}</shutterSpeed></recordInfo></cih>")
    return dossier


# Vérité du film « une bulle qui monte » : centre (X0, Y0 - V_PX_IMAGE × (n - 1)), demi-axes A × B
N_IMAGES = 50
FPS = 1000
X0, Y0 = 128.0, 215.0
V_PX_IMAGE = 3.0                 # montée de 3 px par image, soit 3000 px/s à 1000 images/s
A, B = 16.0, 12.0                # bulle ellipsoïdale aplatie (rapport d'axes 4/3)
ZONE = (8, 248, 8, 248)          # (x1, x2, y1, y2)


def centre_vrai(n):
    return X0, Y0 - V_PX_IMAGE * (n - 1)


@pytest.fixture(scope="session")
def film_une_bulle(tmp_path_factory):
    """Film synthétique : une seule bulle elliptique qui monte à vitesse constante."""
    from outils_bulles import Film
    dossier = tmp_path_factory.mktemp("film_une_bulle")
    images = [image_bulles([(*centre_vrai(n), A, B)], graine=n) for n in range(1, N_IMAGES + 1)]
    return Film(ecrire_film(str(dossier), images, fps=FPS))


@pytest.fixture(scope="session")
def fond_une_bulle(film_une_bulle):
    from outils_bulles import calculer_fond
    return calculer_fond(film_une_bulle, ZONE)
