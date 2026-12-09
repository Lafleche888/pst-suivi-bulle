# ============================================================
# PST – DÉTACHEMENT ET REMONTÉE D'UNE BULLE  (version 2 : après les TP 2 et 3)
#
# À partir d'une banque d'images de caméra rapide, ce script :
#   ÉTAPE 1  lit le film choisi (cadence lue automatiquement dans le fichier .cihx)
#   ÉTAPE 2  calcule le fond et repère TOUTES les bulles distinctes du film -> CATALOGUE
#            (numéro, image de début x, image de fin y, trajectoire de chaque bulle)
#   ÉTAPE 3  choisit une bulle (automatiquement ou par son numéro) et sa séquence d'images x -> y
#   ÉTAPE 4  trace son contour précis sur chaque image (programmation dynamique, méthode du TP 2)
#   ÉTAPE 5  mesure barycentre, centre, taille, forme, VITESSE et accélération
#   ÉTAPE 6  calcule les FORCES (Archimède, traînée, inertie, force latérale) et les nombres sans dimension
#   ÉTAPE 7  produit les figures, le contrôle visuel (planche + vidéo) et la séquence d'images
#   ÉTAPE 8  statistiques sur toutes les bulles : détachement (fréquence, taille), vitesse de montée
#
# Installation (une fois) :  pip install numpy opencv-python scikit-image scipy matplotlib pandas
# Lancement :                python suivi_bulle.py          (≈ 1 à 3 minutes selon le film)
# Les fonctions sont dans outils_bulles.py (même dossier).
# ============================================================
import os, sys, json
import numpy as np, pandas as pd, cv2
import matplotlib
import matplotlib.pyplot as plt

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ICI)
from outils_bulles import *

# ------------------------------------------------------------
# PARAMÈTRES À MODIFIER
# ------------------------------------------------------------
PHOTOS = os.path.join(ICI, "..", "1. Photos")     # dossier contenant TP2/ et TP3/

EXPERIENCE = "TP3_huile"     # "TP3_huile", "TP2_3000" ou "TP2_2000" (voir le dictionnaire ci-dessous)
BULLE = "auto"               # "auto" = la bulle suivie sur la plus grande hauteur ;
                             # un numéro du catalogue (ex. 4) ; ou (image, x, y) pour désigner une bulle à la main
IMAGE_DEBUT = None           # pour restreindre la séquence (ex. 150) ; None = toute la vie de la bulle
IMAGE_FIN = None             # ex. 400 ; None = jusqu'à la perte de la bulle (interface, mousse, sortie)
ENREGISTRER_SEQUENCE = True  # une image PNG par photo (contour + barycentre) dans le dossier « sequence »
AFFICHER = False             # True pour ouvrir les figures à l'écran (Jupyter / Spyder)

# Description des films. Pour un nouveau film : copier une entrée et l'adapter.
#   zone        : (x1, x2, y1, y2) rectangle étudié, en pixels (exclut la mousse, le ciel, les bords de cuve)
#   liquide     : liquide où monte la bulle (clés de LIQUIDES dans outils_bulles.py)
#   liquide_haut, interface_y : 2e liquide au-dessus de l'interface (TP 3 : huile d'olive), position de l'interface
#   mm_par_px   : ÉCHELLE. None = inconnue -> estimation indicative à partir de la vitesse (voir README)
#   gx          : grandissement horizontal dû à la paroi courbe remplie de liquide (1 = aucun ; jusqu'à ≈ 1,33
#                 pour une bouteille cylindrique pleine d'eau vue de loin). À mesurer avec un objet connu.
#   y_buse      : ordonnée de la sortie d'air (pour repérer les bulles qui naissent à la buse)
EXPERIENCES = {
    "TP3_huile": dict(dossier="TP3/bulles 2000 avec huile pression 7 v2_C001H001S0001_S1",
                      zone=(520, 820, 420, 1000), liquide="eau", liquide_haut="huile_olive", interface_y=645,
                      nom_interface="interface eau / huile",
                      mm_par_px=None, gx=1.0, y_buse=945,
                      description="Bouteille eau + couche d'huile d'olive, air injecté par un tube recourbé, 2000 im/s"),
    "TP2_3000": dict(dossier="TP2/bulles 3000_C001H001S0001_S1",
                     zone=(0, 1024, 330, 1000), liquide="eau", liquide_haut=None, interface_y=395,
                     nom_interface="bas de la mousse", mm_par_px=None, gx=1.0, y_buse=None,
                     bulle_ref=(90, 673, 776),   # bulle étudiée au TP 2 (image, x, y)
                     description="Essaim de bulles (pierre poreuse) dans l'eau, mousse en surface, 3000 im/s"),
    "TP2_2000": dict(dossier="TP2/bulles 2000_C001H001S0001_S1",
                     zone=(0, 1024, 330, 1000), liquide="eau", liquide_haut=None, interface_y=395,
                     nom_interface="bas de la mousse", mm_par_px=None, gx=1.0, y_buse=None,
                     description="Essaim de bulles (pierre poreuse) dans l'eau, 2000 im/s"),
}
CA = 0.5                     # coefficient de masse ajoutée (0,5 = sphère ; davantage pour une bulle aplatie)
SYSTEME = "contamine"        # modèle de traînée de Tomiyama : "contamine" (eau du robinet) ou "pur"

# Raccourci en ligne de commande :  python suivi_bulle.py TP2_3000      ou   python suivi_bulle.py TP3_huile 4
#                                   python suivi_bulle.py TP2_3000 90,673,776   (bulle désignée par image,x,y)
if len(sys.argv) > 1:
    EXPERIENCE = sys.argv[1]
if len(sys.argv) > 2:
    BULLE = tuple(int(v) for v in sys.argv[2].split(",")) if "," in sys.argv[2] else \
        (sys.argv[2] if sys.argv[2] == "auto" else int(sys.argv[2]))

# ------------------------------------------------------------
# ÉTAPE 1 – LE FILM
# ------------------------------------------------------------
if not AFFICHER:
    matplotlib.use("Agg")
E = EXPERIENCES[EXPERIENCE]
film = Film(os.path.join(PHOTOS, E["dossier"]))
FPS = film.fps or 2000
zone = E["zone"]
liq = LIQUIDES[E["liquide"]]
SORTIE = os.path.join(ICI, "resultats", EXPERIENCE)
os.makedirs(SORTIE, exist_ok=True)
print(f"ÉTAPE 1 – {EXPERIENCE} : {film.n_images} images, {FPS} images/s "
      f"(Δt = {1000 / FPS:.2f} ms, exposition 1/{film.obturation} s)")


def montrer(fig, nom):
    fig.savefig(os.path.join(SORTIE, nom), dpi=150, bbox_inches="tight")
    plt.show() if AFFICHER else plt.close(fig)


# ------------------------------------------------------------
# ÉTAPE 2 – FOND + CATALOGUE DE TOUTES LES BULLES DISTINCTES
# ------------------------------------------------------------
print("ÉTAPE 2 – Fond et catalogue des bulles (≈ 20-40 s)…")
fond = calculer_fond(film, zone)
points, catalogue = construire_catalogue(film, fond, zone)
if len(catalogue) == 0:
    sys.exit("Aucune bulle distincte trouvée : vérifier la zone d'étude.")
points.to_csv(os.path.join(SORTIE, "catalogue_points.csv"), index=False)
catalogue.round(2).to_csv(os.path.join(SORTIE, "catalogue_bulles.csv"), index=False)
print(f"   {len(catalogue)} bulles distinctes suivies sur au moins 15 images :")
print(catalogue[["bulle", "image_debut", "image_fin", "n_images", "montee_px", "vitesse_moy_px_s", "d_eq_px"]]
      .round(1).to_string(index=False))

# Figure du catalogue : trajectoires sur une image du film + hauteur en fonction du temps
fig, ax = plt.subplots(1, 2, figsize=(15, 7), gridspec_kw=dict(width_ratios=[1, 1.4]))
x1, x2, y1, y2 = zone
ax[0].imshow(film.brute(1), cmap="gray", vmin=0, vmax=np.percentile(film.brute(1), 99.5))
couleurs = plt.cm.tab20(np.linspace(0, 1, max(len(catalogue), 2)))
for (b, g), c in zip(points.groupby("bulle"), couleurs):
    ax[0].plot(g.x, g.y, ".", ms=1.5, color=c)
    ax[0].text(g.x.iloc[-1], g.y.iloc[-1] - 8, str(b), color=c, fontsize=9, weight="bold")
    ax[1].plot(g.image / FPS * 1000, g.y, ".", ms=2, color=c)
    ax[1].text(g.image.iloc[0] / FPS * 1000, g.y.iloc[0] + 12, str(b), color=c, fontsize=9, weight="bold")
ax[0].add_patch(plt.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="yellow", ls="--"))
ax[0].set(title="Catalogue : trajectoires des bulles distinctes (numéros)", xlim=(max(x1 - 60, 0), min(x2 + 60, 1024)),
          ylim=(min(y2 + 20, 1024), max(y1 - 60, 0)))
if E["interface_y"]:
    ax[1].axhline(E["interface_y"], color="k", lw=1)
    ax[1].text(0, E["interface_y"] - 5, E.get("nom_interface", "interface"), fontsize=9)
ax[1].invert_yaxis()
ax[1].set(title="Hauteur de chaque bulle au cours du temps", xlabel="temps [ms]", ylabel="y [px] (haut de l'image en haut)")
ax[1].grid(alpha=.3)
montrer(fig, "catalogue_bulles.png")

# ------------------------------------------------------------
# ÉTAPE 3 – CHOIX DE LA BULLE ET DE SA SÉQUENCE D'IMAGES
# ------------------------------------------------------------
if isinstance(BULLE, tuple):             # bulle désignée à la main (image, x, y) : départ par la méthode du TP 2
    n0, x0, y0 = BULLE
    M0 = masque_depuis_point(film, fond, zone, n0, x0, y0)
    num, n_min, n_max = 0, 1, film.n_images
else:
    num = choisir_bulle(catalogue, points, BULLE)
    n0, M0 = masque_depuis_catalogue(film, fond, zone, points, num)
if num:
    ligne_cat = catalogue[catalogue.bulle == num].iloc[0]
    # on autorise un peu de marge avant / après ce que le catalogue a vu (le suivi précis va plus loin)
    n_min, n_max = max(1, ligne_cat.image_debut - 40), min(film.n_images, ligne_cat.image_fin + 40)
n_min = max(n_min, IMAGE_DEBUT or 1)
n_max = min(n_max, IMAGE_FIN or film.n_images)
nom_bulle = f"bulle_{num:02d}" if num else f"bulle_image{n0}"
DOSSIER = os.path.join(SORTIE, nom_bulle)
os.makedirs(DOSSIER, exist_ok=True)
print(f"ÉTAPE 3 – Bulle choisie : n° {num} (départ image {n0}), séquence autorisée images {n_min} -> {n_max}")

# ------------------------------------------------------------
# ÉTAPE 4 – CONTOUR PRÉCIS SUR CHAQUE IMAGE
# ------------------------------------------------------------
print("ÉTAPE 4 – Contour précis image par image…")
masques = suivre_bulle_precis(film, fond, zone, n0, M0, n_min, n_max, interface_y=E["interface_y"],
                              log=print)
IMAGE0 = min(masques)
print(f"   suivie de l'image {IMAGE0} à l'image {max(masques)} ({len(masques)} images, "
      f"{(max(masques) - IMAGE0) / FPS * 1000:.1f} ms)")

# ------------------------------------------------------------
# ÉTAPE 5 – MESURES ET VITESSES
# ------------------------------------------------------------
t = mesurer(masques, FPS, IMAGE0, gx=E["gx"])
corr = deplacements_correlation(film, fond, zone, masques)          # vitesse fine par corrélation d'image
t = vitesses(t, FPS, corr=corr, gx=E["gx"])
libre, U_px, dU_px = montee_libre(t)
t["montee_libre"] = libre
d_px = t.loc[libre, "d_eq_px"].median() if libre.any() else t.d_eq_px.median()
bruit_avant = np.nanstd(np.diff(t.vy_barycentre_seul_px_s[libre])) if libre.any() else np.nan
bruit_apres = np.nanstd(np.diff(t.vy_px_s[libre])) if libre.any() else np.nan
print(f"ÉTAPE 5 – Montée {t.y_bary.iloc[0] - t.y_bary.iloc[-1]:.0f} px, dérive {t.x_reel.iloc[-1] - t.x_reel.iloc[0]:+.0f} px ; "
      f"montée libre à partir de {t.t_ms[libre].min():.1f} ms : vitesse moyenne {U_px:.0f} px/s "
      f"(oscillations ± {dU_px:.0f} px/s) ; diamètre équivalent ≈ {d_px:.1f} px")
print(f"   bruit image à image de la vitesse : {bruit_avant:.0f} px/s (barycentre seul) -> {bruit_apres:.0f} px/s (fusion)")

# ------------------------------------------------------------
# ÉTAPE 6 – ÉCHELLE, FORCES, NOMBRES SANS DIMENSION
# ------------------------------------------------------------
echelle = E["mm_par_px"]
echelle_estimee = echelle is None
if echelle_estimee:
    e_cont = estimer_echelle(U_px, d_px, liq, "tomiyama_contamine")
    e_pur = estimer_echelle(U_px, d_px, liq, "mendelson")
    echelle = e_cont
    print(f"ÉTAPE 6 – ⚠ Échelle inconnue. ESTIMATION à partir de la vitesse : {e_cont:.4f} mm/px (Tomiyama) / "
          f"{e_pur:.4f} mm/px (Mendelson), incertitude ≥ ±20 %. À remplacer par une mesure !")
else:
    e_cont = e_pur = echelle
    print(f"ÉTAPE 6 – Échelle mesurée : {echelle} mm/px")
if echelle is None or not np.isfinite(echelle):
    echelle = next((e for e in (e_cont, e_pur) if np.isfinite(e)), None)
    if echelle is None:
        sys.exit("Échelle impossible à estimer (vitesse hors des modèles) : renseigner mm_par_px pour ce film.")
t = forces(t, echelle, liq, CA=CA, systeme=SYSTEME)
t.round(5).to_csv(os.path.join(DOSSIER, "suivi_bulle.csv"), index=False)

R = t[t.montee_libre] if t.montee_libre.any() else t
d_m = R.d_eq_mm.mean() * 1e-3
U_ms = U_px * echelle * 1e-3
modeles = vitesse_terminale_modeles(d_m, liq)
bilan = dict(
    experience=EXPERIENCE, bulle=num, image_debut=int(IMAGE0), image_fin=int(max(masques)), n_images=len(masques),
    duree_ms=(max(masques) - IMAGE0) / FPS * 1000, fps=FPS,
    echelle_mm_par_px=echelle, echelle_estimee=echelle_estimee, echelle_min_max=[e_cont, e_pur],
    liquide=liq["nom"], vitesse_montee_libre_px_s=U_px, oscillation_px_s=dU_px, vitesse_montee_libre_m_s=U_ms,
    debut_montee_libre_ms=float(t.t_ms[libre].min()) if libre.any() else None,
    bruit_vitesse_barycentre_seul_px_s=bruit_avant, bruit_vitesse_fusion_px_s=bruit_apres,
    d_eq_px=d_px, d_eq_mm=d_m * 1e3, rapport_axes_moyen=R.rapport_axes.mean(),
    ecart_centre_bary_moy_px=t.ecart_centre_bary_px.mean(),
    ecart_centre_bary_pct=100 * t.ecart_centre_bary_px.mean() / t.grand_axe_px.mean(),
    Re=R.Re.mean(), Eo=R.Eo.mean(), We=R.We.mean(), Mo=t.Mo.iloc[0], regime=regime_clift(R.Re.mean(), R.Eo.mean()),
    F_archimede_uN=R.F_archimede_uN.mean(), F_trainee_mesuree_uN=R.F_trainee_mes_uN.mean(),
    F_trainee_modele_uN=R.F_trainee_modele_uN.mean(), F_laterale_uN=R.F_laterale_uN.mean(),
    Cd_mesure=R.Cd_mes.median(), Cd_tomiyama=R.Cd_tomiyama.mean(),
    modeles_vitesse_m_s=modeles, part_images_detection=float((t.source == "détection").mean()),
)
json.dump(bilan, open(os.path.join(DOSSIER, "bilan.json"), "w"), indent=2, ensure_ascii=False, default=float)
print(f"   Re ≈ {bilan['Re']:.0f}, Eo ≈ {bilan['Eo']:.2f}, We ≈ {bilan['We']:.1f}  -> régime {bilan['regime']}")
print(f"   Archimède ≈ {bilan['F_archimede_uN']:.0f} µN ; traînée mesurée ≈ {bilan['F_trainee_mesuree_uN']:.0f} µN ; "
      f"C_D mesuré ≈ {bilan['Cd_mesure']:.2f} (Tomiyama : {bilan['Cd_tomiyama']:.2f})")
valides = {k: v for k, v in modeles.items() if not (k in ("stokes", "hadamard") and bilan["Re"] > 2)}
print(f"   Vitesse mesurée {U_ms:.3f} m/s ; modèles [m/s] : " + ", ".join(f"{k} {v:.3f}" for k, v in valides.items()))

# ------------------------------------------------------------
# ÉTAPE 7 – FIGURES, CONTRÔLE VISUEL, SÉQUENCE D'IMAGES
# ------------------------------------------------------------
print("ÉTAPE 7 – Figures et contrôle visuel…")
u = "échelle mesurée" if not echelle_estimee else "échelle ESTIMÉE"
tm = t.t_ms
fig, ax = plt.subplots(2, 3, figsize=(17, 9))
ax[0, 0].plot(t.x_bary, t.y_bary, "o-", ms=2, label="barycentre")
ax[0, 0].plot(t.x_centre, t.y_centre, "s--", ms=2, alpha=.6, label="centre (boîte)")
ax[0, 0].invert_yaxis(); ax[0, 0].axis("equal")
ax[0, 0].set(title="Trajectoire (pixels image)", xlabel="x [px]", ylabel="y [px]"); ax[0, 0].legend()
ax[0, 1].plot(tm, t.vy_barycentre_seul_px_s, color="lightgray", lw=.8, label="verticale, barycentre seul")
ax[0, 1].plot(tm, t.vy_px_s, label="verticale (montée)")
ax[0, 1].plot(tm, t.vx_px_s, label="horizontale")
ax[0, 1].axhline(U_px, color="k", ls="--", lw=1, label=f"montée libre : {U_px:.0f} px/s")
ax[0, 1].fill_between(tm, 0, U_px * 1.3, where=t.montee_libre, color="green", alpha=.08)
ax[0, 1].set(title="Vitesse du barycentre", xlabel="temps [ms]", ylabel="[px/s]"); ax[0, 1].legend(fontsize=8)
ax2 = ax[0, 1].twinx(); ax2.set_ylim(np.array(ax[0, 1].get_ylim()) * echelle * 1e-3); ax2.set_ylabel(f"[m/s] ({u})")
ax[0, 2].plot(tm, t.ay_px_s2 * echelle * 1e-3 / G)
ax[0, 2].set(title="Accélération verticale / g", xlabel="temps [ms]", ylabel="a / g")
ax[1, 0].plot(tm, t.rapport_axes, label="grand axe / petit axe")
ax[1, 0].plot(tm, t.d_eq_px / t.d_eq_px.median(), label="diamètre équivalent (relatif)")
ax[1, 0].set(title="Forme", xlabel="temps [ms]"); ax[1, 0].legend(fontsize=8)
ax[1, 1].plot(tm, t.ecart_centre_bary_px)
ax[1, 1].set(title="Écart centre ↔ barycentre", xlabel="temps [ms]", ylabel="[px]")
for col, lab in (("F_archimede_uN", "Archimède"), ("F_trainee_mes_uN", "Traînée mesurée (bilan)"),
                 ("F_trainee_modele_uN", "Traînée modèle (Tomiyama)"), ("F_inertie_uN", "Inertie (masse + masse ajoutée)"),
                 ("F_laterale_uN", "Force latérale")):
    ax[1, 2].plot(tm, t[col], label=lab)
ax[1, 2].fill_between(tm, *ax[1, 2].get_ylim(), where=~t.montee_libre, color="gray", alpha=.12, lw=0)
ax[1, 2].set(title=f"Forces [µN] – {u} (zone grise : bulle encore accrochée)", xlabel="temps [ms]")
ax[1, 2].legend(fontsize=7)
for a in ax.flat:
    a.grid(alpha=.3)
fig.suptitle(f"{EXPERIENCE} – bulle {num} – images {IMAGE0} à {max(masques)} – liquide : {liq['nom']}", fontsize=13)
fig.tight_layout()
montrer(fig, os.path.join(nom_bulle, "analyse_bulle.png"))

# Planche de contrôle (12 images réparties) + vidéo + séquence complète
lignes = t.set_index("image")
ids = np.unique(np.linspace(IMAGE0, max(masques), 12).astype(int))
ids = [min(masques, key=lambda k: abs(k - i)) for i in ids]
vig = [vignette(film, n, masques[n][0], lignes.loc[n], titre=f"image {n}  t={lignes.loc[n].t_ms:.1f} ms") for n in ids]
cv2.imwrite(os.path.join(DOSSIER, "controle_contours.png"), planche(vig))
taille = 480
video = cv2.VideoWriter(os.path.join(DOSSIER, "controle_contours.mp4"), cv2.VideoWriter_fourcc(*"mp4v"), 20, (taille, taille))
if ENREGISTRER_SEQUENCE:
    os.makedirs(os.path.join(DOSSIER, "sequence"), exist_ok=True)
for n, (M, info) in masques.items():
    v = vignette(film, n, M, lignes.loc[n], titre=f"image {n}  t={lignes.loc[n].t_ms:.1f} ms")
    v = cv2.resize(v, (taille, taille))
    video.write(v)
    if ENREGISTRER_SEQUENCE:
        cv2.imwrite(os.path.join(DOSSIER, "sequence", f"image_{n:04d}.png"), v)
video.release()

# ------------------------------------------------------------
# ÉTAPE 8 – STATISTIQUES SUR TOUTES LES BULLES (détachement + montée)
# ------------------------------------------------------------
print("ÉTAPE 8 – Statistiques sur toutes les bulles du catalogue…")
stats = []
for b, g in points.groupby("bulle"):
    g = g.reset_index(drop=True)
    tt = g.image.values / FPS
    dans_huile = E["liquide_haut"] is not None and g.y.max() < E["interface_y"]
    nee_buse = E["y_buse"] is not None and g.y.iloc[0] > E["y_buse"] - 20
    lq = LIQUIDES[E["liquide_haut"]] if dans_huile else liq
    # détachement : première image où la bulle a quitté la buse (barycentre monté de plus d'un demi-diamètre)
    i_det = None
    if nee_buse:
        dmoy = 2 * np.sqrt(g.aire_px2.median() / np.pi)
        haut = np.nonzero(g.y.values < g.y.iloc[0] - 0.5 * dmoy)[0]
        i_det = int(haut[0]) if len(haut) else None
    # vitesse de montée : régression linéaire sur la partie après le détachement (et loin de l'interface)
    sel = np.ones(len(g), bool)
    if i_det is not None:
        sel[:i_det + int(0.01 * FPS)] = False
    if E["liquide_haut"] is not None and not dans_huile:
        sel &= g.y.values > E["interface_y"] + 30
    U, r2 = np.nan, np.nan
    if sel.sum() > 10:
        pf = np.polyfit(tt[sel], g.y.values[sel], 1)
        U = -pf[0]
        res = g.y.values[sel] - np.polyval(pf, tt[sel])
        r2 = 1 - res.var() / max(g.y.values[sel].var(), 1e-9)       # 1 = montée parfaitement régulière
    stats.append(dict(bulle=b, milieu="huile" if dans_huile else "eau", nee_a_la_buse=nee_buse,
                      image_detachement=int(g.image[i_det]) if i_det is not None else None,
                      duree_croissance_ms=(g.image[i_det] - g.image[0]) / FPS * 1000 if i_det is not None else np.nan,
                      d_eq_px=2 * np.sqrt(g.aire_px2[sel].median() / np.pi) if sel.any() else np.nan,
                      vitesse_px_s=U, n_points=int(sel.sum()), r2=r2,
                      fiable=bool(sel.sum() >= 30 and r2 >= 0.97 and U > 0)))
stats = pd.DataFrame(stats)
det = stats.dropna(subset=["image_detachement"]).sort_values("image_detachement")
periode_ms = np.diff(det.image_detachement.values) / FPS * 1000
eau = stats[(stats.milieu == "eau") & stats.fiable]
if len(periode_ms):
    print(f"   Détachement : une bulle toutes les {periode_ms.mean():.0f} ± {periode_ms.std():.0f} ms "
          f"(fréquence ≈ {1000 / periode_ms.mean():.1f} Hz, sur {len(periode_ms)} intervalles)")
print(f"   Vitesse de montée dans l'eau (toutes bulles) : {eau.vitesse_px_s.mean():.0f} ± {eau.vitesse_px_s.std():.0f} px/s "
      f"sur {len(eau)} bulles ; diamètre équivalent {eau.d_eq_px.mean():.1f} ± {eau.d_eq_px.std():.1f} px")
stats.round(3).to_csv(os.path.join(SORTIE, "statistiques_bulles.csv"), index=False)
bilan_global = dict(n_bulles=len(stats), periode_detachement_ms=periode_ms.tolist(),
                    vitesse_eau_moy_px_s=eau.vitesse_px_s.mean(), vitesse_eau_ecart_px_s=eau.vitesse_px_s.std(),
                    d_eq_eau_moy_px=eau.d_eq_px.mean(), echelle_utilisee_mm_par_px=echelle)
if len(periode_ms):
    V_m3 = np.pi / 6 * (eau.d_eq_px.mean() * echelle * 1e-3) ** 3
    bilan_global["debit_air_mL_min"] = V_m3 / (periode_ms.mean() * 1e-3) * 1e6 * 60     # Q = V × f
json.dump(bilan_global, open(os.path.join(SORTIE, "statistiques_bilan.json"), "w"), indent=2, default=float)

huile = stats[(stats.milieu == "huile") & (stats.n_points >= 15) & (stats.vitesse_px_s > 0) & (stats.r2 >= 0.8)]
if E["liquide_haut"] and len(huile) and len(eau):
    # Même bulle de part et d'autre de l'interface : on garde le diamètre mesuré dans l'eau (bulle entière visible)
    lh = LIQUIDES[E["liquide_haut"]]
    d_m = eau.d_eq_px.mean() * echelle * 1e-3
    U_h = huile.vitesse_px_s.median() * echelle * 1e-3
    mod_h = vitesse_terminale_modeles(d_m, lh)
    Re_h = lh["rho"] * U_h * d_m / lh["mu"]
    bilan_global.update(vitesse_huile_mediane_px_s=huile.vitesse_px_s.median(), vitesse_huile_m_s=U_h,
                        Re_huile=Re_h, Eo_huile=(lh["rho"] - RHO_AIR) * G * d_m ** 2 / lh["sigma"],
                        modeles_huile_m_s=mod_h, rapport_vitesse_eau_sur_huile=eau.vitesse_px_s.mean() / huile.vitesse_px_s.median())
    print(f"   Dans l'huile ({len(huile)} morceaux de trajectoire, détection partielle) : {huile.vitesse_px_s.median():.0f} px/s "
          f"≈ {U_h:.3f} m/s, Re ≈ {Re_h:.0f} ; modèles : Hadamard {mod_h['hadamard']:.2f} m/s (hors domaine si Re > 1), "
          f"Tomiyama {mod_h['tomiyama_contamine']:.3f} m/s")
    json.dump(bilan_global, open(os.path.join(SORTIE, "statistiques_bilan.json"), "w"), indent=2, default=float)

# Planche « traversée de l'interface » : ce qui se passe après le contact de la bulle suivie
if E["liquide_haut"] is not None and any(info.get("interface") for _, info in masques.values()):
    n_c = max(masques)
    xc = int(t.x_bary.iloc[-1])
    yi = E["interface_y"]
    vv = []
    for n in range(n_c - 10, min(n_c + 150, film.n_images) + 1, 10):
        im = film.brute(n)[max(yi - 230, 0):yi + 80, max(xc - 120, 0):xc + 120]
        g = (255 * (im / np.percentile(im, 99.5)).clip(0, 1)).astype(np.uint8)
        g = cv2.cvtColor(cv2.resize(g, None, fx=1.5, fy=1.5), cv2.COLOR_GRAY2BGR)
        cv2.putText(g, f"{(n - n_c) / FPS * 1000:+.0f} ms", (8, 40), 0, 1.3, (0, 255, 255), 3)
        vv.append(g)
    cv2.imwrite(os.path.join(DOSSIER, "traversee_interface.png"), planche(vv, ncol=8))

fig, ax = plt.subplots(1, 3, figsize=(16, 4.5))
ax[0].bar(eau.bulle.astype(str), eau.vitesse_px_s, color="tab:blue")
ax[0].axhline(eau.vitesse_px_s.mean(), color="k", ls="--")
ax[0].set(title="Vitesse de montée de chaque bulle (eau)", xlabel="bulle n°", ylabel="[px/s]")
ax[1].bar(eau.bulle.astype(str), eau.d_eq_px, color="tab:orange")
ax[1].set(title="Diamètre équivalent", xlabel="bulle n°", ylabel="[px]")
if len(periode_ms):
    ax[2].plot(range(1, len(periode_ms) + 1), periode_ms, "o-")
    ax[2].set(title=f"Temps entre deux détachements (moy. {periode_ms.mean():.0f} ms)", xlabel="intervalle n°", ylabel="[ms]")
else:
    ax[2].axis("off")
for a in ax:
    a.grid(alpha=.3)
fig.tight_layout()
montrer(fig, "statistiques_bulles.png")
print("Résultats enregistrés dans :", os.path.abspath(SORTIE))
