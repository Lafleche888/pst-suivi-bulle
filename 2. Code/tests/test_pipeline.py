# Test de bout en bout : la chaîne de suivi_bulle.py (étapes 2 à 5) sur un film synthétique dont on connaît
# la vérité. Si ce test passe, le suivi, le contour, le barycentre et la vitesse sont corrects en pixels.
import numpy as np
import pytest

from conftest import A, B, FPS, N_IMAGES, V_PX_IMAGE, ZONE, centre_vrai
from outils_bulles import (construire_catalogue, deplacements_correlation, masque_depuis_catalogue, mesurer,
                           suivre_bulle_precis, vitesses)


@pytest.fixture(scope="module")
def suivi(film_une_bulle, fond_une_bulle):
    points, resume = construire_catalogue(film_une_bulle, fond_une_bulle, ZONE)
    n0, mk0 = masque_depuis_catalogue(film_une_bulle, fond_une_bulle, ZONE, points, 1)
    masques = suivre_bulle_precis(film_une_bulle, fond_une_bulle, ZONE, n0, mk0, 1, N_IMAGES, log=lambda *a: None)
    corr = deplacements_correlation(film_une_bulle, fond_une_bulle, ZONE, masques)
    t = vitesses(mesurer(masques, FPS, min(masques)), FPS, corr=corr)
    return t, corr


def test_suivi_couvre_tout_le_film(suivi):
    t, _ = suivi
    assert t.image.min() <= 3 and t.image.max() >= N_IMAGES - 3
    assert (np.diff(t.image) == 1).all()                            # aucune image sautée


def test_suivi_barycentre(suivi):
    t, _ = suivi
    vrai = np.array([centre_vrai(n) for n in t.image])
    assert np.abs(t.x_bary - vrai[:, 0]).max() < 0.5
    assert np.abs(t.y_bary - vrai[:, 1]).max() < 0.5


def test_suivi_forme(suivi):
    t, _ = suivi
    assert np.median(t.rapport_axes) == pytest.approx(A / B, rel=0.06)
    assert 0 < np.median(t.d_eq_px) - 2 * np.sqrt(A * B) < 2.0      # biais connu du contour : ≈ +1,2 px
    assert np.median(np.abs(t.angle_deg)) < 3                       # grand axe horizontal


def test_correlation_sous_pixel(suivi):
    _, corr = suivi
    dx = np.array([v[0] for v in corr.values()])
    dy = np.array([v[1] for v in corr.values()])
    assert np.abs(dx).max() < 0.2
    assert np.abs(dy + V_PX_IMAGE).max() < 0.2                      # la bulle monte de 3 px par image


def test_suivi_vitesse(suivi):
    t, _ = suivi
    v_vraie = V_PX_IMAGE * FPS                                      # 3000 px/s
    vy = t.vy_px_s.dropna()
    assert len(vy) > 0.8 * len(t)
    assert np.median(vy) == pytest.approx(v_vraie, rel=0.01)
    assert np.abs(vy - v_vraie).max() < 0.05 * v_vraie
    assert np.abs(t.vx_px_s.dropna()).max() < 0.05 * v_vraie
