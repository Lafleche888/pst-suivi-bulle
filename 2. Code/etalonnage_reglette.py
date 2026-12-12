# ============================================================
# PST – ÉTALONNAGE : ÉCHELLE (mm par pixel) ET EFFET LOUPE gx À PARTIR D'UNE RÉGLETTE FILMÉE
#
# Principe : on filme une réglette graduée au millimètre, placée DANS LE PLAN DE LA BULLE (au droit de la buse),
# avec EXACTEMENT les mêmes réglages caméra que le film (même position, zoom, mise au point, résolution).
# On clique deux points sur la réglette ; le script lit le profil d'intensité le long du segment,
# trouve la période des graduations par transformée de Fourier (précision sub-pixel) et en déduit l'échelle.
#
# Prises de vue conseillées (voir « Protocole » dans le README) :
#   eau_verticale    réglette verticale dans la bouteille pleine d'eau     -> mm_par_px  (échelle verticale)
#   eau_horizontale  réglette horizontale dans la bouteille pleine d'eau   -> gx = (px/mm horizontal) / (px/mm vertical)
#   air_verticale / air_horizontale : même chose bouteille vide (contrôle : sans liquide, gx ≈ 1)
#
# Lancement :
#   python etalonnage_reglette.py IMAGE.tif eau_verticale            (fenêtre : cliquer 2 points sur la réglette)
#   python etalonnage_reglette.py IMAGE.tif eau_verticale --points 512,200,512,900   (sans clic, reproductible)
#   python etalonnage_reglette.py IMAGE.tif eau_verticale --mm 50    (les 2 points cliqués sont deux graduations
#                                                                     distantes de 50 mm : contrôle indépendant)
#   python etalonnage_reglette.py --bilan                            (combine les mesures -> mm_par_px et gx)
# Option --pas 0.5 si la plus petite graduation n'est pas le millimètre.
# Résultats : resultats/etalonnage/<nom>.json et <nom>.png (figure de contrôle), bilan.json.
#
# Sans réglette (montage démonté) : même script avec --mm et deux points sur un objet de taille connue
# mesurée au pied à coulisse (diamètre extérieur du tube d'injection, par exemple), sur une image du film.
# ============================================================
import os, sys, json, argparse
import numpy as np, cv2
import matplotlib
import matplotlib.pyplot as plt
from scipy.ndimage import map_coordinates

ICI = os.path.dirname(os.path.abspath(__file__))
SORTIE = os.path.join(ICI, "resultats", "etalonnage")


def lire_image(chemin):
    """Image en niveaux de gris entre 0 et 1 (TIF 12/16 bits de la Photron, PNG, JPG…)."""
    im = cv2.imread(chemin, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(chemin)
    if im.ndim == 3:
        im = cv2.cvtColor(im[..., :3], cv2.COLOR_BGR2GRAY)
    im = im.astype(np.float64)
    return (im - im.min()) / max(im.max() - im.min(), 1e-12)


def profil(im, p1, p2, demi_largeur=3):
    """Intensité le long du segment p1 -> p2 (1 échantillon par pixel), moyennée sur ± demi_largeur px
    perpendiculairement pour réduire le bruit."""
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    L = np.hypot(*(p2 - p1))
    n = int(np.floor(L)) + 1
    u = (p2 - p1) / L                       # direction (x, y)
    v = np.array([-u[1], u[0]])             # perpendiculaire
    s = np.linspace(0, L, n)
    lignes = []
    for d in np.arange(-demi_largeur, demi_largeur + 1):
        x = p1[0] + s * u[0] + d * v[0]
        y = p1[1] + s * u[1] + d * v[1]
        lignes.append(map_coordinates(im, [y, x], order=1, mode="nearest"))
    return s, np.mean(lignes, axis=0), L


def periode_graduations(I, periode_min=2.5, periode_max=None):
    """Période (px) du motif périodique de I, par FFT avec zéro-padding + interpolation parabolique.
    Renvoie aussi le spectre pour la figure de contrôle."""
    I = I - np.polyval(np.polyfit(np.arange(len(I)), I, 2), np.arange(len(I)))   # retire l'éclairage lent
    I = I * np.hanning(len(I))
    N = 1 << int(np.ceil(np.log2(len(I) * 64)))                                 # zéro-padding x64
    A = np.abs(np.fft.rfft(I, N))
    f = np.fft.rfftfreq(N)                                                      # cycles / px
    periode_max = periode_max or len(I) / 4                                     # au moins 4 graduations
    ok = (f > 1 / periode_max) & (f < 1 / periode_min)
    k = np.flatnonzero(ok)[np.argmax(A[ok])]
    a, b, c = np.log(A[k - 1: k + 2] + 1e-30)                                   # parabole sur le log
    dk = 0.5 * (a - c) / (a - 2 * b + c)
    f0 = f[k] + dk * (f[1] - f[0])
    return 1 / f0, f, A, ok


def cliquer(im, nom):
    fig, ax = plt.subplots(figsize=(9, 9))
    ax.imshow(im, cmap="gray", vmin=np.percentile(im, 0.5), vmax=np.percentile(im, 99.5))
    ax.set_title(f"{nom} : cliquer 2 points LE LONG de la réglette (sur les graduations), puis fermer.\n"
                 "Zoom possible avec la loupe avant de cliquer ; clic droit = annuler le dernier point.")
    pts = plt.ginput(2, timeout=0)
    plt.close(fig)
    if len(pts) != 2:
        sys.exit("Il faut exactement 2 points.")
    return pts


def mesurer(args):
    im = lire_image(args.image)
    if args.points:
        v = [float(a) for a in args.points.split(",")]
        p1, p2 = (v[0], v[1]), (v[2], v[3])
    else:
        p1, p2 = cliquer(im, args.nom)
    s, I, L = profil(im, p1, p2, args.demi_largeur)
    periode_px, f, A, ok = periode_graduations(I)
    px_par_mm_fft = periode_px / args.pas
    angle = np.degrees(np.arctan2(abs(p2[1] - p1[1]), abs(p2[0] - p1[0])))      # 90° = vertical
    res = dict(nom=args.nom, image=os.path.abspath(args.image), points=[list(map(float, p1)), list(map(float, p2))],
               longueur_segment_px=L, angle_deg=angle, orientation="verticale" if angle > 45 else "horizontale",
               pas_graduation_mm=args.pas, periode_px=periode_px, px_par_mm_fft=px_par_mm_fft,
               mm_par_px_fft=1 / px_par_mm_fft, n_graduations_vues=L / periode_px)
    if args.mm:
        res.update(distance_cliquee_mm=args.mm, px_par_mm_clic=L / args.mm, mm_par_px_clic=args.mm / L,
                   incertitude_clic_pct=100 * 2 / L,          # ± 1 px sur chaque clic
                   ecart_fft_clic_pct=100 * (px_par_mm_fft - L / args.mm) / (L / args.mm))
    res["px_par_mm"] = res["px_par_mm_clic"] if args.mm and args.clic_seul else px_par_mm_fft
    res["mm_par_px"] = 1 / res["px_par_mm"]

    # Figure de contrôle : image + segment, profil avec graduations retrouvées, spectre
    fig, ax = plt.subplots(1, 3, figsize=(17, 5.5), gridspec_kw=dict(width_ratios=[1, 1.5, 1]))
    ax[0].imshow(im, cmap="gray", vmin=np.percentile(im, 0.5), vmax=np.percentile(im, 99.5))
    ax[0].plot([p1[0], p2[0]], [p1[1], p2[1]], "r-", lw=1.5)
    ax[0].set_title(f"{args.nom} ({res['orientation']})")
    ax[1].plot(s, I, "k-", lw=0.8)
    phase0 = s[np.argmin(I[: max(int(periode_px), 2)])]
    for g in np.arange(phase0, s[-1], periode_px):
        ax[1].axvline(g, color="r", lw=0.4, alpha=0.6)
    ax[1].set(xlabel="position le long du segment (px)", ylabel="intensité",
              title=f"période {periode_px:.3f} px  ->  {px_par_mm_fft:.3f} px/mm  =  {1 / px_par_mm_fft:.5f} mm/px")
    ax[1].set_xlim(0, min(s[-1], 40 * periode_px))
    ax[2].plot(1 / f[ok], A[ok], "b-", lw=0.8)
    ax[2].axvline(periode_px, color="r", ls="--")
    ax[2].set(xscale="log", xlabel="période (px)", ylabel="amplitude", title="spectre (pic = graduation)")
    fig.tight_layout()
    os.makedirs(SORTIE, exist_ok=True)
    fig.savefig(os.path.join(SORTIE, f"{args.nom}.png"), dpi=130)
    plt.close(fig)
    with open(os.path.join(SORTIE, f"{args.nom}.json"), "w", encoding="utf-8") as fh:
        json.dump(res, fh, indent=2, ensure_ascii=False)

    print(f"{args.nom} : réglette {res['orientation']} ({angle:.1f}°), {res['n_graduations_vues']:.0f} graduations "
          f"sur {L:.0f} px")
    print(f"   FFT : {px_par_mm_fft:.3f} px/mm  ->  {1 / px_par_mm_fft:.5f} mm/px")
    if args.mm:
        print(f"   clic : {L / args.mm:.3f} px/mm (± {res['incertitude_clic_pct']:.2f} %) ; "
              f"écart FFT / clic : {res['ecart_fft_clic_pct']:+.2f} %")
        if abs(res["ecart_fft_clic_pct"]) > 3 * res["incertitude_clic_pct"] + 0.5:
            print("   ⚠ Écart important : la FFT a peut-être pris une graduation de 5 ou 10 mm, ou --pas est faux. "
                  "Vérifier la figure de contrôle.")
    print(f"   figure de contrôle : {os.path.join(SORTIE, args.nom + '.png')}")


def bilan():
    m = {}
    for nom in ("eau_verticale", "eau_horizontale", "air_verticale", "air_horizontale"):
        p = os.path.join(SORTIE, f"{nom}.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as fh:
                m[nom] = json.load(fh)["px_par_mm"]
    if "eau_verticale" not in m:
        sys.exit("Mesure « eau_verticale » manquante (réglette verticale dans l'eau).")
    b = dict(mm_par_px=1 / m["eau_verticale"], px_par_mm=m)
    if "eau_horizontale" in m:
        b["gx"] = m["eau_horizontale"] / m["eau_verticale"]
    if "air_verticale" in m and "air_horizontale" in m:
        b["gx_air_controle"] = m["air_horizontale"] / m["air_verticale"]   # doit valoir ≈ 1
    if "air_verticale" in m:
        b["rapport_vertical_eau_air"] = m["eau_verticale"] / m["air_verticale"]
    with open(os.path.join(SORTIE, "bilan.json"), "w", encoding="utf-8") as fh:
        json.dump(b, fh, indent=2, ensure_ascii=False)
    print(json.dumps(b, indent=2, ensure_ascii=False))
    print(f"\nÀ recopier dans EXPERIENCES (suivi_bulle.py) :  mm_par_px={b['mm_par_px']:.5f}, "
          f"gx={b.get('gx', 1.0):.3f}")
    if "gx_air_controle" in b and abs(b["gx_air_controle"] - 1) > 0.02:
        print("⚠ Sans liquide, gx devrait valoir 1 : pixels non carrés ou réglette inclinée par rapport à la caméra ?")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Échelle mm/px et effet loupe gx à partir d'une réglette filmée.")
    ap.add_argument("image", nargs="?")
    ap.add_argument("nom", nargs="?", help="eau_verticale, eau_horizontale, air_verticale, air_horizontale…")
    ap.add_argument("--points", help="x1,y1,x2,y2 au lieu de cliquer")
    ap.add_argument("--mm", type=float, help="distance réelle (mm) entre les 2 points cliqués")
    ap.add_argument("--clic-seul", action="store_true", help="utiliser la distance cliquée (objet non gradué)")
    ap.add_argument("--pas", type=float, default=1.0, help="plus petite graduation, en mm (défaut 1)")
    ap.add_argument("--demi-largeur", type=int, default=3, help="moyenne perpendiculaire du profil (px)")
    ap.add_argument("--bilan", action="store_true", help="combiner les mesures en mm_par_px et gx")
    a = ap.parse_args()
    if a.bilan:
        bilan()
    elif a.image and a.nom:
        if a.points:
            matplotlib.use("Agg")
        mesurer(a)
    else:
        ap.print_help()
