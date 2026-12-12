# Tests de lecture du film, de détection, de catalogue et de contour, sur images synthétiques.
import numpy as np
import pytest

from conftest import A, B, FPS, N_IMAGES, V_PX_IMAGE, ZONE, centre_vrai, ecrire_film, image_bulles
from outils_bulles import (Film, choisir_bulle, construire_catalogue, contour_optimal,
                           detecter_bulles, gradient_bulle)


def _iou(a, b):
    return (a & b).sum() / (a | b).sum()


def _ellipse(xc, yc, a, b, taille=256):
    yy, xx = np.mgrid[:taille, :taille]
    return ((xx - xc) / a) ** 2 + ((yy - yc) / b) ** 2 <= 1


def _fond_vide():
    """Fond normalisé comme dans Film.lire, pour tester la détection sur une seule image."""
    x1, x2, y1, y2 = ZONE
    f = image_bulles([])
    return (f / np.median(f[y1:y2, x1:x2])).astype(np.float32)


# ---------------- A. Lecture du film ----------------
def test_film_lit_cadence_et_images(film_une_bulle):
    assert film_une_bulle.n_images == N_IMAGES
    assert film_une_bulle.fps == FPS
    assert film_une_bulle.obturation == 20000
    im = film_une_bulle.brute(1)
    assert im.shape == (256, 256) and im.dtype == np.float32
    assert 0.5 < np.median(im) < 0.7                     # le fond synthétique est à 0,6


def test_film_sans_cihx(tmp_path):
    ecrire_film(str(tmp_path), [image_bulles([])])
    (tmp_path / "synthese.cihx").unlink()
    f = Film(str(tmp_path))
    assert f.fps is None and f.obturation is None


def test_film_dossier_vide(tmp_path):
    with pytest.raises(FileNotFoundError):
        Film(str(tmp_path))


# ---------------- B. Fond et détection ----------------
def test_fond_sans_bulle(film_une_bulle, fond_une_bulle):
    """La bulle bouge : elle disparaît de la médiane, le fond doit être uniforme (≈ 1 après normalisation)."""
    x1, x2, y1, y2 = ZONE
    f = fond_une_bulle[y1:y2, x1:x2]
    assert np.abs(f - np.median(f)).max() < 0.06


@pytest.mark.parametrize("n", [1, 20, 40])
def test_detection_barycentre_et_aire(film_une_bulle, fond_une_bulle, n):
    dets, _ = detecter_bulles(film_une_bulle.lire(n, ZONE), fond_une_bulle, ZONE)
    bonnes = [d for d in dets if d["ok"]]
    assert len(bonnes) == 1
    d = bonnes[0]
    xc, yc = centre_vrai(n)
    assert abs(d["x"] - xc) < 0.5 and abs(d["y"] - yc) < 0.5         # barycentre au demi-pixel
    # BIAIS CONNU : le masque de détection (flou + fermeture morphologique) déborde d'environ 1,8 px
    # tout autour de la bulle. Il ne sert qu'au catalogue ; le contour précis (section D) est bien meilleur.
    assert 0 < np.sqrt(d["aire"] / np.pi) - np.sqrt(A * B) < 2.5
    assert d["solidite"] > 0.95


def test_detection_deux_bulles_distinctes(tmp_path):
    im = image_bulles([(70, 120, 14, 14), (180, 140, 18, 12)])
    film = Film(ecrire_film(str(tmp_path / "f"), [im]))
    dets, _ = detecter_bulles(film.lire(1, ZONE), _fond_vide(), ZONE)
    xs = sorted(round(d["x"]) for d in dets if d["ok"])
    assert xs == [70, 180]


def test_bulle_coupee_par_le_bord_rejetee(tmp_path):
    im = image_bulles([(12, 120, 15, 15)])                           # à cheval sur le bord gauche de la zone
    film = Film(ecrire_film(str(tmp_path / "f"), [im]))
    dets, _ = detecter_bulles(film.lire(1, ZONE), _fond_vide(), ZONE)
    assert dets and all(d["touche_bord"] and not d["ok"] for d in dets)


# ---------------- C. Catalogue ----------------
def test_catalogue_une_trajectoire(film_une_bulle, fond_une_bulle):
    points, resume = construire_catalogue(film_une_bulle, fond_une_bulle, ZONE)
    assert len(resume) == 1
    r = resume.iloc[0]
    assert r.image_debut == 1 and r.n_images >= N_IMAGES - 3
    assert r.vitesse_moy_px_s == pytest.approx(V_PX_IMAGE * FPS, rel=0.02)
    assert 0 < r.d_eq_px - 2 * np.sqrt(A * B) < 5                    # même biais que la détection (≈ +3,6 px)
    vrai_y = np.array([centre_vrai(n)[1] for n in points.image])
    assert np.abs(points.y.values - vrai_y).max() < 0.5
    # choix de la bulle : automatique, par numéro, par point désigné
    assert choisir_bulle(resume, points, "auto") == 1
    assert choisir_bulle(resume, points, 1) == 1
    assert choisir_bulle(resume, points, (10, *centre_vrai(10))) == 1
    assert choisir_bulle(resume, points, (10, 20, 20)) is None       # trop loin de toute bulle


# ---------------- D. Contour précis ----------------
@pytest.mark.parametrize("marge", [-4, 4])
def test_contour_optimal_retrouve_le_bord(film_une_bulle, fond_une_bulle, marge):
    """On part d'un contour approché trop petit (ou trop grand) de 4 px : la programmation dynamique
    doit revenir sur le vrai bord de la bulle."""
    n = 20
    xc, yc = centre_vrai(n)
    vrai = _ellipse(xc, yc, A, B)
    depart = _ellipse(xc, yc, A + marge, B + marge)
    g = gradient_bulle(film_une_bulle.lire(n, ZONE), fond_une_bulle)
    F, part_bord = contour_optimal(depart, g)
    assert _iou(depart, vrai) < 0.8                                  # le départ est vraiment faux
    assert _iou(F, vrai) > 0.85
    assert part_bord > 0.95
    # BIAIS CONNU : le contour final inclut les pixels traversés par le bord (cv2.fillPoly + enveloppe convexe),
    # soit environ +0,6 px sur le rayon équivalent, quelle que soit la taille de la bulle.
    biais_rayon = np.sqrt(F.sum() / np.pi) - np.sqrt(A * B)
    assert 0 < biais_rayon < 1.0
