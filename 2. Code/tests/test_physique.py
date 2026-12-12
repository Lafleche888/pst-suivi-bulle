# Tests de la partie physique : traînée de Tomiyama, vitesses terminales, échelle estimée, bilan des forces.
import numpy as np
import pandas as pd
import pytest

from outils_bulles import (G, LIQUIDES, RHO_AIR, cd_tomiyama, estimer_echelle, forces, regime_clift,
                           vitesse_terminale_modeles)

EAU = LIQUIDES["eau"]


def test_cd_tomiyama_limites():
    # très faible Reynolds, bulle contaminée : traînée de Stokes 24/Re
    assert cd_tomiyama(0.01, 0.01) == pytest.approx(24 / 0.01 * (1 + 0.15 * 0.01 ** 0.687))
    # liquide pur, faible Re : 16/Re (Hadamard-Rybczynski)
    assert cd_tomiyama(0.01, 0.01, "pur") == pytest.approx(16 / 0.01 * (1 + 0.15 * 0.01 ** 0.687))
    # grand Reynolds : la forme domine, C_D -> 8/3 · Eo/(Eo+4)
    assert cd_tomiyama(1e5, 40.0) == pytest.approx(8 / 3 * 40 / 44)
    # la bulle contaminée freine plus que la bulle propre
    assert cd_tomiyama(100, 1.0) >= cd_tomiyama(100, 1.0, "pur")


def test_vitesses_terminales_petite_bulle():
    """Bulle de 50 µm dans l'eau : Re ≈ 0,07, Stokes et Tomiyama contaminé doivent coïncider."""
    d = 5e-5
    u = vitesse_terminale_modeles(d, EAU)
    stokes = (EAU["rho"] - RHO_AIR) * G * d ** 2 / (18 * EAU["mu"])
    assert u["stokes"] == pytest.approx(stokes)
    assert u["hadamard"] == pytest.approx(1.5 * stokes)
    assert u["tomiyama_contamine"] == pytest.approx(stokes, rel=0.05)
    assert u["tomiyama_pur"] == pytest.approx(1.5 * stokes, rel=0.05)


def test_vitesse_terminale_bulle_millimetrique():
    """Bulle de 3 mm dans l'eau du robinet : environ 0,2 à 0,3 m/s (Clift, Grace & Weber)."""
    u = vitesse_terminale_modeles(3e-3, EAU)
    assert 0.15 < u["tomiyama_contamine"] < 0.30
    assert u["tomiyama_pur"] > u["tomiyama_contamine"]


def test_estimer_echelle_retrouve_l_echelle():
    """Aller-retour : on fabrique une mesure en px à partir d'une échelle connue, on doit la retrouver."""
    echelle_mm = 0.05
    d_px = 60.0                                        # 3 mm
    U = vitesse_terminale_modeles(d_px * echelle_mm * 1e-3, EAU)["tomiyama_contamine"]
    U_px_s = U / (echelle_mm * 1e-3)
    assert estimer_echelle(U_px_s, d_px, EAU) == pytest.approx(echelle_mm, rel=1e-3)


def test_regime_clift():
    assert regime_clift(0.5, 0.1) == "sphérique"
    assert regime_clift(2000, 2) == "ellipsoïdale (oscillante)"
    assert regime_clift(100, 2) == "ellipsoïdale"
    assert regime_clift(100, 60) == "calotte sphérique"


def test_forces_montee_uniforme():
    """Bulle sphérique de 3 mm qui monte à vitesse constante : inertie nulle,
    traînée mesurée = Archimède − poids, et Archimède = ρ V g."""
    s_mm = 0.05
    d_px = 60.0
    t = pd.DataFrame(dict(grand_axe_px=[d_px] * 3, petit_axe_px=[d_px] * 3,
                          v_px_s=[4000.0] * 3, vy_px_s=[4000.0] * 3, vx_px_s=[0.0] * 3,
                          ay_px_s2=[0.0] * 3, ax_px_s2=[0.0] * 3))
    t = forces(t, s_mm, EAU)
    d = d_px * s_mm * 1e-3
    V = np.pi / 6 * d ** 3
    assert t.d_eq_mm.iloc[0] == pytest.approx(3.0)
    assert t.V_mm3.iloc[0] == pytest.approx(V * 1e9)
    assert t.U_m_s.iloc[0] == pytest.approx(0.2)
    assert t.F_archimede_uN.iloc[0] == pytest.approx(EAU["rho"] * V * G * 1e6)
    assert np.allclose(t.F_inertie_uN, 0)
    assert np.allclose(t.F_trainee_mes_uN, t.F_archimede_uN - t.F_poids_uN)
    assert np.allclose(t.F_laterale_uN, 0)
    assert t.Re.iloc[0] == pytest.approx(EAU["rho"] * 0.2 * d / EAU["mu"])


def test_forces_inertie_masse_ajoutee():
    """Accélération de 1 m/s² vers le haut : inertie = (ρ_air + C_A ρ_L) V a."""
    s_mm, d_px = 0.05, 60.0
    t = pd.DataFrame(dict(grand_axe_px=[d_px], petit_axe_px=[d_px], v_px_s=[2000.0], vy_px_s=[2000.0],
                          vx_px_s=[0.0], ay_px_s2=[1.0 / (s_mm * 1e-3)], ax_px_s2=[0.0]))
    t = forces(t, s_mm, EAU, CA=0.5)
    V = np.pi / 6 * (d_px * s_mm * 1e-3) ** 3
    assert t.F_inertie_uN.iloc[0] == pytest.approx((RHO_AIR + 0.5 * EAU["rho"]) * V * 1.0 * 1e6)
