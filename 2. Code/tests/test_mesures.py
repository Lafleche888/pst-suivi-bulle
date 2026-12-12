# Tests des mesures géométriques (barycentre, axes, déformation) et des vitesses, sur données synthétiques.
import numpy as np
import pandas as pd
import pytest

from outils_bulles import deriver, mesurer, montee_libre, segments_continus, vitesses


def _ellipse(xc, yc, a, b, taille=200, angle_deg=0.0):
    yy, xx = np.mgrid[:taille, :taille].astype(float)
    c, s = np.cos(np.radians(angle_deg)), np.sin(np.radians(angle_deg))
    u = (xx - xc) * c - (yy - yc) * s          # angle compté vers le haut de l'image (y image vers le bas)
    v = (xx - xc) * s + (yy - yc) * c
    return (u / a) ** 2 + (v / b) ** 2 <= 1


def _table(masques, fps=1000):
    return mesurer({n: (M, {}) for n, M in masques.items()}, fps, image0=min(masques))


# ---------------- Barycentre, axes, déformation ----------------
def test_mesurer_disque():
    t = _table({1: _ellipse(80.3, 110.7, 25, 25)}).iloc[0]
    assert t.x_bary == pytest.approx(80.3, abs=0.05) and t.y_bary == pytest.approx(110.7, abs=0.05)
    assert t.grand_axe_px == pytest.approx(50, rel=0.02) and t.petit_axe_px == pytest.approx(50, rel=0.02)
    assert t.rapport_axes == pytest.approx(1, abs=0.02)
    assert t.d_eq_px == pytest.approx(50, rel=0.02)
    assert t.circularite == pytest.approx(1, abs=0.1)
    assert t.ecart_centre_bary_px < 0.6


@pytest.mark.parametrize("angle", [0, 30, -45])
def test_mesurer_ellipse_inclinee(angle):
    t = _table({1: _ellipse(100, 100, 30, 15, angle_deg=angle)}).iloc[0]
    assert t.grand_axe_px == pytest.approx(60, rel=0.02)
    assert t.petit_axe_px == pytest.approx(30, rel=0.03)
    assert t.rapport_axes == pytest.approx(2, rel=0.04)
    assert t.angle_deg == pytest.approx(angle, abs=1.0)
    assert t.circularite < 0.95                                     # une ellipse n'est pas un cercle


def test_mesurer_barycentre_different_du_centre():
    """Forme en « goutte » (disque + bosse en bas) : le barycentre est décalé par rapport au centre de la boîte."""
    M = _ellipse(100, 100, 20, 20) | _ellipse(100, 125, 8, 8)
    t = _table({1: M}).iloc[0]
    assert t.y_centre > t.y_bary                                    # boîte tirée vers le bas par la bosse
    assert t.ecart_centre_bary_px > 2


def test_mesurer_correction_loupe_gx():
    """gx = 1,25 : une ellipse large de 50 px à l'image correspond à 40 px réels -> disque de diamètre 40."""
    t = mesurer({1: (_ellipse(100, 100, 25, 20), {})}, 1000, 1, gx=1.25).iloc[0]
    assert t.largeur_px == pytest.approx(40, abs=1.5)
    assert t.rapport_axes == pytest.approx(1, abs=0.03)
    assert t.x_bary == pytest.approx(100, abs=0.05)                 # la position reste en pixels image
    assert t.x_reel == pytest.approx(80, abs=0.05)


# ---------------- Dérivées et vitesses ----------------
def _trajectoire(n=80, fps=2000, vy=1500.0, vx=200.0, bruit=0.0, graine=0):
    """Table de mesures d'une bulle qui monte à vitesse constante (vy > 0 = montée, y image vers le bas)."""
    rng = np.random.default_rng(graine)
    images = np.arange(1, n + 1)
    t_s = (images - 1) / fps
    return pd.DataFrame(dict(image=images, t_ms=t_s * 1000,
                             x_reel=300 + vx * t_s + rng.normal(0, bruit, n),
                             y_bary=800 - vy * t_s + rng.normal(0, bruit, n)))


def test_segments_continus():
    assert list(segments_continus(np.array([3, 4, 5, 9, 10, 11, 12]))) == [0, 0, 0, 1, 1, 1, 1]


def test_deriver_parabole():
    """y = y0 + v0 t + ½ a t² : Savitzky-Golay (degré 3) doit rendre v et a exactement."""
    fps, n = 1000, 60
    t = pd.DataFrame(dict(image=np.arange(n)))
    ts = t.image / fps
    t["y"] = 5 + 2.0 * ts + 0.5 * 300.0 * ts ** 2
    v = deriver(t, "y", fps, 1)
    a = deriver(t, "y", fps, 2, fenetre_ms=10)
    assert np.allclose(v, 2.0 + 300.0 * ts, atol=1e-6)
    assert np.allclose(a, 300.0, atol=1e-4)


def test_deriver_ne_enjambe_pas_un_trou():
    t = pd.DataFrame(dict(image=np.r_[1:31, 60:90]))
    t["y"] = np.where(t.image < 50, 0.0, 1000.0) + t.image * 1.0   # saut de 1000 px pendant le trou
    v = deriver(t, "y", 1000, 1)
    assert np.allclose(v, 1000.0, atol=1e-6)                      # pente 1 px/image, sans effet du saut


def test_vitesses_mouvement_uniforme():
    t = vitesses(_trajectoire(), 2000)
    assert np.nanmedian(t.vy_px_s) == pytest.approx(1500, rel=1e-6)
    assert np.nanmedian(t.vx_px_s) == pytest.approx(200, rel=1e-6)
    assert np.nanmax(np.abs(t.ay_px_s2)) < 1e-3


def test_fusion_correlation_reduit_le_bruit():
    """Barycentre bruité (±0,7 px) + déplacements par corrélation exacts : la fusion doit diviser
    le bruit de vitesse au moins par 3 par rapport au barycentre seul."""
    fps, vy, vx = 2000, 1500.0, 200.0
    t = _trajectoire(fps=fps, vy=vy, vx=vx, bruit=0.7, graine=1)
    corr = {int(n): (vx / fps, -vy / fps, 0.99) for n in t.image[1:]}
    t = vitesses(t, fps, corr=corr)
    bruit_seul = np.nanstd(t.vy_barycentre_seul_px_s - vy)
    bruit_fus = np.nanstd(t.vy_px_s - vy)
    assert bruit_fus < bruit_seul / 3
    assert np.nanmedian(t.vy_px_s) == pytest.approx(vy, rel=0.01)
    assert np.abs(t.y_fus - (800 - vy * t.t_ms / 1000)).max() < 1.0   # pas de dérive de la position


def test_montee_libre_apres_acceleration():
    """La bulle reste accrochée (vitesse nulle) puis monte à 1200 px/s : seule la montée est retenue."""
    fps, n0, n = 2000, 40, 160
    images = np.arange(1, n + 1)
    ts = (images - 1) / fps
    t0 = (n0 - 1) / fps
    y = 800 - 1200 * np.clip(ts - t0, 0, None)
    t = pd.DataFrame(dict(image=images, t_ms=ts * 1000, x_reel=300.0, y_bary=y))
    t = vitesses(t, fps)
    m, U, disp = montee_libre(t)
    assert not m[:n0 - 5].any() and m[-1]
    assert U == pytest.approx(1200, rel=0.01)
