# ============================================================
# outils_bulles.py – Boîte à outils du PST « détachement et remontée d'une bulle »
#
# Ce fichier ne se lance pas seul : il contient les fonctions utilisées par suivi_bulle.py.
# Organisation (dans l'ordre du traitement) :
#   A. Lecture du film (images + cadence lue dans le fichier .cihx de la caméra)
#   B. Fond (image sans bulle) et détection de TOUTES les bulles d'une image
#   C. Catalogue : on relie les détections d'une image à l'autre -> une trajectoire par bulle
#   D. Contour précis d'UNE bulle (programmation dynamique, méthode du TP 2 conservée)
#   E. Mesures (barycentre, centre, axes, volume) et vitesses
#   F. Physique : propriétés des liquides, forces, nombres sans dimension, modèles de vitesse
#   G. Figures et contrôle visuel
# Dépendances : pip install numpy opencv-python scikit-image scipy matplotlib pandas
# ============================================================
import os, re, glob
import numpy as np, cv2, pandas as pd
from scipy import ndimage as ndi
from scipy.ndimage import map_coordinates, median_filter, gaussian_filter1d
from scipy.signal import savgol_filter
from scipy.optimize import linear_sum_assignment, brentq
from skimage import measure

G = 9.81  # gravité [m/s²]

# ------------------------------------------------------------
# F0. PROPRIÉTÉS DES FLUIDES (20 °C). Valeurs de littérature, À VÉRIFIER pour vos produits.
#   rho = masse volumique [kg/m³] ; mu = viscosité dynamique [Pa·s] ; sigma = tension de surface avec l'air [N/m]
#   Attention huile d'olive : viscosité ≈ 80 × celle de l'eau, et très sensible à la température
#   (≈ 0,084 Pa·s à 20 °C, ≈ 0,065 à 25 °C, ≈ 0,040 à 40 °C).
# ------------------------------------------------------------
LIQUIDES = {
    "eau":              dict(nom="eau",                rho=998.0,  mu=1.0e-3,  sigma=0.072),
    "eau_glycerine_50": dict(nom="eau/glycérine 50 %v", rho=1130.0, mu=6.0e-3,  sigma=0.068),
    "huile_olive":      dict(nom="huile d'olive",      rho=912.0,  mu=0.080,   sigma=0.032),
}
RHO_AIR = 1.2
SIGMA_EAU_HUILE = 0.018   # tension interfaciale eau / huile d'olive [N/m] (ordre de grandeur 0,015-0,02)


# ============================================================
# A. LECTURE DU FILM
# ============================================================
class Film:
    """Un film de caméra rapide = un dossier de TIF numérotés + un fichier .cihx (réglages caméra)."""

    def __init__(self, dossier):
        self.dossier = dossier
        self.fichiers = sorted(glob.glob(os.path.join(dossier, "*.tif")))
        if not self.fichiers:
            raise FileNotFoundError(f"Aucune image .tif dans {dossier}")
        self.n_images = len(self.fichiers)
        self.fps, self.obturation = self._lire_cihx()

    def _lire_cihx(self):
        """Lit la cadence (images/s) et le temps d'exposition dans le fichier .cihx de la caméra Photron."""
        f = glob.glob(os.path.join(self.dossier, "*.cihx"))
        if not f:
            return None, None
        txt = open(f[0], "rb").read().decode("utf-8", "ignore")
        fps = re.search(r"<recordRate>(\d+)</recordRate>", txt)
        sh = re.search(r"<shutterSpeed>(\d+)</shutterSpeed>", txt)
        return (int(fps.group(1)) if fps else None), (int(sh.group(1)) if sh else None)

    def brute(self, n):
        """Image n (numérotée à partir de 1), valeurs entre 0 et 1 (caméra 12 bits stockée sur 16 bits)."""
        return cv2.imread(self.fichiers[n - 1], cv2.IMREAD_UNCHANGED).astype(np.float32) / 65520

    def lire(self, n, zone):
        """Image n NORMALISÉE : divisée par son niveau médian dans la zone d'étude
        (corrige le scintillement de l'éclairage d'une image à l'autre)."""
        im = self.brute(n)
        x1, x2, y1, y2 = zone
        return im / max(np.median(im[y1:y2, x1:x2]), 1e-6)


# ============================================================
# B. FOND ET DÉTECTION
# ============================================================
def calculer_fond(film, zone, n_echantillons=100, percentile=50):
    """Image du FOND (ce qui ne bouge pas : cuve, tube, interface au repos...).
    Pour chaque pixel on prend la médiane sur ~100 images réparties dans le film :
    une bulle ne reste jamais longtemps au même endroit, elle disparaît donc de la médiane.
    Limite : dans un essaim très dense (TP 2), la zone est presque toujours occupée et le fond est flou."""
    ids = np.unique(np.linspace(1, film.n_images, min(n_echantillons, film.n_images)).astype(int))
    pile = np.stack([film.lire(n, zone) for n in ids])
    return np.percentile(pile, percentile, axis=0).astype(np.float32)


def passe_bande(im, s1=0.8, s2=3.0):
    """Ne garde que les détails fins (bords nets) : différence de deux flous gaussiens."""
    return cv2.GaussianBlur(im, (0, 0), s1) - cv2.GaussianBlur(im, (0, 0), s2)


def norme_gradient(im):
    return np.hypot(cv2.Sobel(im, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(im, cv2.CV_32F, 0, 1, ksize=3))


def gradient_bulle(imn, fond):
    """Carte de « netteté de bord » utilisée pour le contour précis.
    On travaille sur (image - fond) : les bords FIXES (tube, paroi, interface au repos) disparaissent ;
    puis gradient « passe-bande » (méthode du TP 2) : les halos flous des bulles voisines disparaissent aussi."""
    return norme_gradient(passe_bande(imn - fond))


def masque_mouvement(imn, fond, zone, k=6.0, seuil_min=0.05):
    """Pixels qui diffèrent du fond (=> objets mobiles). Seuil automatique : k × bruit de l'image
    (bruit estimé de façon robuste par la médiane des écarts, « MAD »)."""
    x1, x2, y1, y2 = zone
    d = np.abs(cv2.GaussianBlur(imn, (0, 0), 1.2) - cv2.GaussianBlur(fond, (0, 0), 1.2))[y1:y2, x1:x2]
    bruit = 1.4826 * np.median(d)
    m = d > max(k * bruit, seuil_min)
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)))
    m = ndi.binary_fill_holes(m)                                   # l'intérieur de la bulle (reflets) est rempli
    m = cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    plein = np.zeros(imn.shape, bool)
    plein[y1:y2, x1:x2] = m > 0
    return plein


def detecter_bulles(imn, fond, zone, aire_min=300, aire_max=40000, solidite_min=0.80, k=6.0):
    """Toutes les bulles d'une image : liste de dictionnaires (x, y = barycentre ; aire ; solidité...).
    Une « bonne » bulle est compacte (solidité = aire / aire de l'enveloppe convexe ≥ 0,80),
    de taille plausible, et ne touche pas le bord de la zone (sinon elle est coupée).
    Deux bulles collées forment une tache peu compacte : elle est rejetée (on ne veut que des bulles DISTINCTES)."""
    x1, x2, y1, y2 = zone
    lab = measure.label(masque_mouvement(imn, fond, zone, k=k))
    sortie = []
    for r in measure.regionprops(lab):
        if not (aire_min <= r.area <= aire_max):
            continue
        b0, a0, b1, a1 = r.bbox
        bord = b0 <= y1 + 1 or a0 <= x1 + 1 or b1 >= y2 - 1 or a1 >= x2 - 1
        sortie.append(dict(x=r.centroid[1], y=r.centroid[0], aire=r.area, solidite=r.solidity,
                           bbox=r.bbox, touche_bord=bord, ok=(r.solidity >= solidite_min and not bord),
                           label=r.label))
    return sortie, lab


# ============================================================
# C. CATALOGUE : suivre toutes les bulles distinctes du film
# ============================================================
def construire_catalogue(film, fond, zone, debut=1, fin=None, pas=1, saut_max=3, dist_max=40,
                         long_min=15, montee_min=30, **kw_detect):
    """Parcourt le film, détecte les bulles de chaque image et les relie d'une image à l'autre.
    Liaison : on prédit la position (position + vitesse) et on associe chaque bulle prédite
    à la détection la plus proche (algorithme « hongrois », optimal au sens de la distance totale),
    si elle est à moins de dist_max px et de taille comparable (rapport d'aires entre 0,6 et 1,7).
    Une trajectoire peut sauter jusqu'à saut_max images (bulle masquée un instant).
    Retour : tableau 'points' (une ligne par bulle et par image) et 'resume' (une ligne par bulle)."""
    fin = fin or film.n_images
    actives, finies, prochain_id = [], [], 1
    for n in range(debut, fin + 1, pas):
        dets = [d for d in detecter_bulles(film.lire(n, zone), fond, zone, **kw_detect)[0] if d["ok"]]
        # prédiction de la position de chaque trajectoire active
        pred = []
        for tr in actives:
            p = tr["pts"][-1]
            v = (np.array(tr["pts"][-1][1:3]) - np.array(tr["pts"][-2][1:3])) / max(tr["pts"][-1][0] - tr["pts"][-2][0], 1) \
                if len(tr["pts"]) > 1 else np.zeros(2)
            pred.append(np.array(p[1:3]) + v * (n - p[0]))
        lies = set()
        if actives and dets:
            C = np.full((len(actives), len(dets)), 1e6)
            for i, tr in enumerate(actives):
                a_ref = tr["pts"][-1][3]
                for j, d in enumerate(dets):
                    dist = np.hypot(d["x"] - pred[i][0], d["y"] - pred[i][1])
                    if dist < dist_max and 0.6 < d["aire"] / a_ref < 1.7:
                        C[i, j] = dist
            for i, j in zip(*linear_sum_assignment(C)):
                if C[i, j] < 1e6:
                    d = dets[j]
                    actives[i]["pts"].append((n, d["x"], d["y"], d["aire"], d["solidite"]))
                    lies.add(j)
        # trajectoires qui n'ont plus été vues depuis trop longtemps -> terminées
        encore = []
        for tr in actives:
            (finies if n - tr["pts"][-1][0] > saut_max * pas else encore).append(tr)
        actives = encore
        # détections non reliées -> nouvelles bulles
        for j, d in enumerate(dets):
            if j not in lies:
                actives.append(dict(id=prochain_id, pts=[(n, d["x"], d["y"], d["aire"], d["solidite"])]))
                prochain_id += 1
    finies += actives
    finies = recoller(finies, trou_max=int(0.015 * film.fps), dist_max=dist_max)
    lignes, resume = [], []
    for tr in finies:
        P = np.array(tr["pts"])
        if len(P) < long_min:
            continue
        montee = P[0, 2] - P[-1, 2]                     # en px (l'axe y de l'image pointe vers le bas)
        if montee < montee_min:
            continue
        for p in P:
            lignes.append(dict(bulle=tr["id"], image=int(p[0]), x=p[1], y=p[2], aire_px2=p[3], solidite=p[4]))
        duree = (P[-1, 0] - P[0, 0]) / film.fps
        resume.append(dict(bulle=tr["id"], image_debut=int(P[0, 0]), image_fin=int(P[-1, 0]), n_images=len(P),
                           x_debut=P[0, 1], y_debut=P[0, 2], x_fin=P[-1, 1], y_fin=P[-1, 2],
                           montee_px=montee, derive_px=P[-1, 1] - P[0, 1],
                           vitesse_moy_px_s=montee / duree if duree > 0 else np.nan,
                           aire_moy_px2=P[:, 3].mean(), d_eq_px=2 * np.sqrt(P[:, 3].mean() / np.pi),
                           solidite_moy=P[:, 4].mean()))
    resume = pd.DataFrame(resume)
    if len(resume):
        resume = resume.sort_values("image_debut").reset_index(drop=True)
        # renumérotation 1, 2, 3... dans l'ordre d'apparition (plus lisible)
        corr = {old: i + 1 for i, old in enumerate(resume.bulle)}
        resume["bulle"] = resume.bulle.map(corr)
        points = pd.DataFrame(lignes)
        points["bulle"] = points.bulle.map(corr)
        return points.sort_values(["bulle", "image"]).reset_index(drop=True), resume
    return pd.DataFrame(lignes), resume


def recoller(trajs, trou_max=30, dist_max=40):
    """Recolle deux morceaux de trajectoire d'une même bulle, coupée quelques images
    (bulle qui touche le tube ou une voisine : elle n'est plus « distincte » un instant).
    Condition : le morceau B commence peu après la fin de A (≤ trou_max images),
    là où A aurait dû arriver en continuant à sa vitesse, et avec une aire comparable."""
    trajs = sorted(trajs, key=lambda tr: tr["pts"][0][0])
    change = True
    while change:
        change = False
        for A in trajs:
            PA = np.array(A["pts"])
            if len(PA) < 3:
                continue
            k = min(len(PA), 8)
            vA = (PA[-1, 1:3] - PA[-k, 1:3]) / max(PA[-1, 0] - PA[-k, 0], 1)
            meilleur, cible = None, None
            for B in trajs:
                if B is A:
                    continue
                PB = np.array(B["pts"])
                dn = PB[0, 0] - PA[-1, 0]
                if not (0 < dn <= trou_max):
                    continue
                attendu = PA[-1, 1:3] + vA * dn
                dist = np.hypot(*(PB[0, 1:3] - attendu))
                if dist < dist_max + 1.0 * dn and 0.6 < PB[:3, 3].mean() / PA[-3:, 3].mean() < 1.7:
                    if meilleur is None or dist < meilleur:
                        meilleur, cible = dist, B
            if cible is not None:
                A["pts"] = A["pts"] + cible["pts"]
                trajs.remove(cible)
                change = True
                break
    return trajs


def choisir_bulle(resume, points, choix):
    """choix = "auto" (la bulle suivie le plus longtemps), un numéro du catalogue,
    ou (image, x, y) : la bulle du catalogue la plus proche de ce point sur cette image."""
    if isinstance(choix, str) and choix == "auto":
        return int(resume.sort_values(["montee_px", "n_images"], ascending=False).iloc[0].bulle)
    if isinstance(choix, (int, np.integer)):
        return int(choix)
    n, x, y = choix
    p = points[points.image == n]
    if len(p) == 0:
        return None
    k = np.hypot(p.x - x, p.y - y).idxmin()
    return int(p.loc[k, "bulle"]) if np.hypot(p.loc[k, "x"] - x, p.loc[k, "y"] - y) < 40 else None


# ============================================================
# D. CONTOUR PRÉCIS D'UNE BULLE (méthode du TP 2, rendue automatique)
# ============================================================
def _polaire(mk, nth, rmax):
    cy, cx = ndi.center_of_mass(mk)
    th = np.linspace(0, 2 * np.pi, nth, endpoint=False)
    rr = np.arange(0, rmax, 0.5)
    X = cx + np.outer(np.cos(th), rr)
    Y = cy + np.outer(np.sin(th), rr)
    dedans = map_coordinates(mk.astype(float), [Y, X], order=1) > 0.5
    R = np.array([rr[d].max() if d.any() else 0 for d in dedans])
    return cx, cy, th, rr, R


def contour_optimal(mk, g, W=12, Win=None, Wout=None, nth=360, mu=0.35, out_bias=0.35, seuil_bord=0.45, run=15):
    """FINITION PRÉCISE du contour par PROGRAMMATION DYNAMIQUE (cœur de la méthode, inchangé depuis le TP 2).
    1) Pour chacun des 360 angles autour de la bulle, on choisit le rayon (à ±W px du contour approché)
       qui maximise la netteté du bord, sous contrainte de continuité (le rayon varie d'au plus 1 px par degré)
       et avec une légère préférence pour le bord extérieur. Un halo voisin ne peut pas créer de « bosse ».
    2) On ne garde que les points réellement appuyés sur un bord net (sur ≥ run degrés consécutifs)
       et on referme le contour à partir de ces seuls points.
    Renvoie (masque, part du contour appuyée sur un vrai bord)."""
    Win = W if Win is None else Win
    Wout = W if Wout is None else Wout
    rmax = 0.75 * max(np.ptp(np.nonzero(mk)[0]), np.ptp(np.nonzero(mk)[1])) + Wout + 10
    cx, cy, th, rr, R = _polaire(mk, nth, rmax)
    R = median_filter(R, size=9, mode="wrap").astype(float)
    d = np.arange(-Win, Wout + 0.01, 0.5)
    K = len(d)
    Rd = np.maximum(R[:, None] + d[None, :], 0.5)
    Xs = cx + np.cos(th)[:, None] * Rd
    Ys = cy + np.sin(th)[:, None] * Rd
    Gs = map_coordinates(g, [Ys, Xs], order=1)
    z = int(round(Win / 0.5))
    Gs = Gs / max(np.median(Gs[:, max(z - 4, 0):z + 5]), 1e-9)
    cout = -Gs - out_bias * (d[None, :] / W)
    C = np.tile(cout, (3, 1))                                    # 3 tours pour que le contour se referme
    N = len(C)
    acc = np.zeros_like(C)
    retour = np.zeros(C.shape, np.int16)
    acc[0] = C[0]
    for i in range(1, N):
        meilleur = np.full(K, 1e9)
        arg = np.zeros(K, np.int16)
        for dk in range(-2, 3):
            sh = np.full(K, 1e9)
            if dk < 0:
                sh[:dk] = acc[i - 1][-dk:]
            elif dk > 0:
                sh[dk:] = acc[i - 1][:-dk]
            else:
                sh = acc[i - 1].copy()
            sh = sh + mu * abs(dk)
            m = sh < meilleur
            meilleur[m] = sh[m]
            arg[m] = dk
        acc[i] = meilleur + C[i]
        retour[i] = arg
    k = int(np.argmin(acc[-1]))
    chemin = np.zeros(N, int)
    chemin[-1] = k
    for i in range(N - 1, 0, -1):
        chemin[i - 1] = k - retour[i][k]
        k = chemin[i - 1]
    chemin = chemin[nth:2 * nth]
    Rn = gaussian_filter1d(R + d[chemin], 1.0, mode="wrap")
    force = Gs[np.arange(nth), chemin]
    ok = (force > seuil_bord) | (ndi.uniform_filter1d(force, 11, mode="wrap") > 1.2 * seuil_bord)
    ok = ndi.binary_opening(np.tile(ok, 3), structure=np.ones(run))[nth:2 * nth]
    part_bord = ok.mean()
    if ok.sum() < 60:
        ok[:] = True
    pts = np.stack([cx + Rn[ok] * np.cos(th[ok]), cy + Rn[ok] * np.sin(th[ok])], 1)
    out = np.zeros(mk.shape, np.uint8)
    cv2.fillPoly(out, [cv2.convexHull(np.round(pts).astype(np.int32))], 1)
    out = cv2.morphologyEx(out, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))) > 0
    return out, part_bord


def recaler_prudent(mk, g, bas=5, haut=5, nth=240):
    """Recalage PRUDENT du contour de suivi (méthode « phase 1 » du TP 2) : chaque point cherche le bord net
    le plus proche à ±5 px ; s'il n'y a pas de bord net (bulle sombre sur fond sombre), il NE BOUGE PAS.
    Ce contour sert seulement à suivre la bulle : il ne dérive pas vers les objets voisins."""
    rmax = 0.75 * max(np.ptp(np.nonzero(mk)[0]), np.ptp(np.nonzero(mk)[1])) + 20
    cx, cy, th, rr, R = _polaire(mk, nth, rmax)
    X = cx + np.outer(np.cos(th), rr)
    Y = cy + np.outer(np.sin(th), rr)
    Gr = map_coordinates(g, [Y, X], order=1)
    seuil = 0.35 * np.median(Gr[np.arange(nth), np.clip((R / 0.5).astype(int), 0, len(rr) - 1)])
    Rn = R.copy()
    for i in range(nth):
        sel = (rr >= R[i] - bas) & (rr <= R[i] + haut)
        j = np.argmax(Gr[i, sel] * np.exp(-0.5 * ((rr[sel] - R[i]) / 3.0) ** 2))
        if Gr[i, sel][j] > seuil:
            Rn[i] = rr[sel][j]
    Rn = gaussian_filter1d(median_filter(Rn, size=11, mode="wrap"), 3, mode="wrap")
    poly = np.stack([cx + Rn * np.cos(th), cy + Rn * np.sin(th)], 1)
    out = np.zeros(mk.shape, np.uint8)
    cv2.fillPoly(out, [np.round(poly).astype(np.int32)], 1)
    return out > 0


def _decalage(prec, cour, mk, s):
    """Décalage (dx, dy) de la bulle entre deux images, par corrélation d'image autour du masque mk."""
    ys, xs = np.nonzero(mk)
    a, b, c, d = xs.min() - 10, xs.max() + 10, ys.min() - 10, ys.max() + 10
    Hh, Ww = cour.shape
    if a - s < 0 or c - s < 0 or b + s >= Ww or d + s >= Hh:
        return 0, 0, 0.0
    res = cv2.matchTemplate(cour[c - s:d + s, a - s:b + s], prec[c:d, a:b], cv2.TM_CCOEFF_NORMED)
    _, score, _, loc = cv2.minMaxLoc(res)
    return loc[0] - s, loc[1] - s, score


def _iou(a, b):
    u = (a | b).sum()
    return (a & b).sum() / u if u else 0.0


def suivre_bulle_precis(film, fond, zone, image_depart, masque_depart, image_min, image_max,
                        interface_y=None, recherche=14, log=print):
    """Suivi PRÉCIS d'une bulle, image par image, dans les deux sens à partir de image_depart
    (vers l'avant : remontée ; vers l'arrière : retour vers le détachement).
    À chaque image :
      1. on prédit le contour en décalant le précédent (corrélation d'image, recherche ±'recherche' px) ;
      2. si une détection « propre » (bulle isolée) recouvre bien la prédiction, on repart d'elle
         (=> pas d'accumulation d'erreur d'une image à l'autre) ; sinon on garde la prédiction
         (=> la bulle est suivie même quand elle touche une voisine) ;
      3. le contour est affiné par programmation dynamique (contour_optimal) sur gradient_bulle.
    Arrêt : sortie de la zone, changement d'aire brutal (fusion, perte), ou contact avec l'interface.
    Retour : dict image -> (masque, info)."""
    x1, x2, y1, y2 = zone
    resultat = {}
    for sens in (+1, -1):
        mk = masque_depart.copy()
        n = image_depart
        imn = film.lire(n, zone)
        prec = cv2.GaussianBlur(passe_bande(imn - fond, 1.0, 6.0), (0, 0), 1.0)
        F, pb = contour_optimal(mk, gradient_bulle(imn, fond))
        if sens == +1:
            resultat[n] = (F, dict(part_bord=pb, source="départ", score=1.0))
        aires = [F.sum()]
        douteuses = 0
        while True:
            n += sens
            if n < image_min or n > image_max:
                break
            imn = film.lire(n, zone)
            cour = cv2.GaussianBlur(passe_bande(imn - fond, 1.0, 6.0), (0, 0), 1.0)
            dx, dy, score = _decalage(prec, cour, mk, recherche)
            pred = np.roll(np.roll(mk, dy, 0), dx, 1)
            # détection locale : une bulle isolée qui recouvre bien la prédiction ?
            dets, lab = detecter_bulles(imn, fond, zone, aire_min=0.4 * pred.sum(), aire_max=2.5 * pred.sum())
            source, init = "prédiction", pred
            meilleure = 0
            for d in dets:
                if not d["ok"]:
                    continue
                m = lab == d["label"]
                j = _iou(m, pred)
                if j > max(meilleure, 0.5) and 0.7 < m.sum() / pred.sum() < 1.4:
                    meilleure, init, source = j, m, "détection"
            g = gradient_bulle(imn, fond)
            if source == "prédiction":
                init = recaler_prudent(pred, g)        # contour de SUIVI prudent (ne dérive pas)
            F, pb = contour_optimal(init, g)           # contour FINAL précis (pour les mesures)
            med = np.median(aires[-7:])
            if not (0.7 < F.sum() / med < 1.45):      # contour douteux : on garde le contour de suivi
                douteuses += 1
                F, pb, source = init, np.nan, "estimé"
            else:
                douteuses = 0
            ys, xs = np.nonzero(F)
            raison = None
            if xs.min() <= x1 + 2 or xs.max() >= x2 - 2 or ys.min() <= y1 + 2 or ys.max() >= y2 - 2:
                raison = "sortie de la zone"
            elif douteuses >= 3:
                raison = "contour douteux sur 3 images de suite (fusion, bulle masquée ?)"
            elif score < 0.3:
                raison = f"corrélation faible ({score:.2f})"
            elif interface_y is not None and sens == +1 and ys.min() <= interface_y:
                raison = "contact avec l'interface"
            if raison:
                log(f"   arrêt {'avant' if sens > 0 else 'arrière'} à l'image {n} : {raison}")
                if raison == "contact avec l'interface":
                    resultat[n] = (F, dict(part_bord=pb, source=source, score=score, interface=True))
                break
            resultat[n] = (F, dict(part_bord=pb, source=source, score=score))
            if source != "estimé":
                aires.append(F.sum())
            # Point de départ de l'image suivante (remplace le choix manuel des « phases » du TP 2) :
            #  - contour final, s'il s'appuie sur un vrai bord sur ≥ 95 % du tour (aucun risque de dérive) ;
            #  - sinon contour de suivi prudent (bord en partie invisible : bulle sombre sur fond sombre).
            mk = F if (source != "estimé" and pb >= 0.95) else init
            prec = cour
    return dict(sorted(resultat.items()))


def _sous_pixel(res, loc):
    """Affine la position du maximum de corrélation au 1/10 de pixel (ajustement d'une parabole)."""
    x, y = loc
    dx = dy = 0.0
    if 0 < x < res.shape[1] - 1:
        a, b, c = res[y, x - 1], res[y, x], res[y, x + 1]
        dx = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    if 0 < y < res.shape[0] - 1:
        a, b, c = res[y - 1, x], res[y, x], res[y + 1, x]
        dy = 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) != 0 else 0.0
    return x + float(np.clip(dx, -1, 1)), y + float(np.clip(dy, -1, 1))


def deplacements_correlation(film, fond, zone, masques, s=14):
    """Déplacement (dx, dy) de la bulle entre deux images CONSÉCUTIVES, mesuré par corrélation d'image
    (comme une mini-PIV sur la bulle entière), au dixième de pixel.
    Indépendant du contour : sert à mesurer la vitesse bien plus finement que la dérivée du barycentre,
    qui tremble dès que le contour bouge d'un pixel. Retour : dict image n -> (dx, dy, score) depuis n-1."""
    out, prec = {}, None
    imgs = sorted(masques)
    for k, n in enumerate(imgs):
        cour = passe_bande(film.lire(n, zone) - fond, 1.0, 6.0)
        if prec is not None and imgs[k - 1] == n - 1:
            ys, xs = np.nonzero(masques[n - 1][0])
            a, b, c, d = xs.min() - 6, xs.max() + 6, ys.min() - 6, ys.max() + 6
            Hh, Ww = cour.shape
            if a - s >= 0 and c - s >= 0 and b + s < Ww and d + s < Hh:
                res = cv2.matchTemplate(cour[c - s:d + s, a - s:b + s], prec[c:d, a:b], cv2.TM_CCOEFF_NORMED)
                _, score, _, loc = cv2.minMaxLoc(res)
                x, y = _sous_pixel(res, loc)
                out[n] = (x - s, y - s, score)
        prec = cour
    return out


def masque_depuis_catalogue(film, fond, zone, points, bulle, image=None):
    """Masque de départ : la détection du catalogue (bulle 'bulle') sur l'image choisie (par défaut :
    l'image où elle est la plus compacte, donc la mieux isolée)."""
    p = points[points.bulle == bulle]
    if image is None:                                  # on cherche dans le milieu de la trajectoire (60 % central)
        q = p.iloc[int(0.2 * len(p)):max(int(0.8 * len(p)), int(0.2 * len(p)) + 1)]
        ligne = q.loc[q.solidite.idxmax()]
    else:
        ligne = p.loc[(p.image - image).abs().idxmin()]
    n = int(ligne.image)
    dets, lab = detecter_bulles(film.lire(n, zone), fond, zone)
    k = int(np.argmin([np.hypot(d["x"] - ligne.x, d["y"] - ligne.y) for d in dets]))
    return n, lab == dets[k]["label"]


def masque_depuis_point(film, fond, zone, n, x, y, H=70):
    """Masque de départ autour d'un point désigné (x, y) sur l'image n, pour une bulle absente du catalogue
    (bulle collée à une voisine, essaim dense). Méthode du TP 2 : anneau de bords nets (gradient) autour du point,
    fermé, rempli, puis enveloppe convexe. Si rien n'est trouvé : tache de mouvement compacte la plus proche."""
    from skimage.morphology import convex_hull_image
    imn = film.lire(n, zone)
    x1, y1 = int(x) - H, int(y) - H
    roi = imn[y1:y1 + 2 * H, x1:x1 + 2 * H]
    roi = roi / np.percentile(roi, 92)
    g = cv2.GaussianBlur(norme_gradient(cv2.GaussianBlur(roi, (0, 0), 1.0)), (0, 0), 1.5)
    yy, xx = np.mgrid[:2 * H, :2 * H]
    g99 = np.percentile(g[np.hypot(xx - H, yy - H) < 40], 99)
    for TH in (0.35, 0.42, 0.28, 0.5, 0.2):
        ed = cv2.morphologyEx((g > TH * g99).astype(np.uint8), cv2.MORPH_CLOSE,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        lab2 = measure.label(ndi.binary_fill_holes(ed > 0))
        cand = [r for r in measure.regionprops(lab2) if r.area > 300]
        if not cand:
            continue
        r = min(cand, key=lambda r: np.hypot(r.centroid[1] - H, r.centroid[0] - H))
        mk = cv2.morphologyEx((lab2 == r.label).astype(np.uint8), cv2.MORPH_OPEN,
                              cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
        if mk.sum() == 0:
            continue
        out = np.zeros(imn.shape, bool)
        out[y1:y1 + 2 * H, x1:x1 + 2 * H] = convex_hull_image(mk)
        return out
    dets, lab = detecter_bulles(imn, fond, zone, aire_min=300)
    proches = [d for d in dets if d["ok"] and np.hypot(d["x"] - x, d["y"] - y) < 40]
    if proches:
        return lab == min(proches, key=lambda d: np.hypot(d["x"] - x, d["y"] - y))["label"]
    raise RuntimeError("Bulle introuvable à ce point : vérifier (image, x, y)")


# ============================================================
# E. MESURES ET VITESSES
# ============================================================
def mesurer(masques, fps, image0, gx=1.0):
    """Mesures géométriques image par image.
    gx = grandissement horizontal dû à la cuve cylindrique (effet loupe, voir README) : les x sont divisés par gx.
    BARYCENTRE = centre de masse de la surface ; CENTRE = milieu de la boîte englobante.
    Axes : ellipse de même moment d'inertie que la tache (grand axe a, petit axe b)."""
    lignes = []
    for n, (M, info) in masques.items():
        ys, xi = np.nonzero(M)
        xs = xi / gx                                                   # x corrigé de l'effet loupe (tailles)
        xb, yb = xs.mean(), ys.mean()
        cov = np.cov(np.vstack([xs - xb, ys - yb]))
        lam, vec = np.linalg.eigh(cov)
        a, b = 4 * np.sqrt(lam[1]), 4 * np.sqrt(max(lam[0], 1e-9))
        angle = np.degrees(np.arctan2(-vec[1, 1], vec[0, 1]))          # angle du grand axe / horizontale
        angle = (angle + 90) % 180 - 90
        cont = measure.find_contours(np.pad(M, 1).astype(float), 0.5)
        perim = max((np.sum(np.hypot(np.diff(c[:, 1] / gx), np.diff(c[:, 0]))) for c in cont), default=np.nan)
        aire = len(xs) / gx
        lignes.append(dict(image=n, t_ms=(n - image0) / fps * 1000, source=info.get("source", ""),
                           part_bord=info.get("part_bord", np.nan), interface=info.get("interface", False),
                           x_bary=xi.mean(), y_bary=yb,                      # positions en pixels IMAGE
                           x_centre=(xi.min() + xi.max()) / 2, y_centre=(ys.min() + ys.max()) / 2,
                           largeur_px=xs.max() - xs.min() + 1, hauteur_px=ys.max() - ys.min() + 1,
                           aire_px2=aire, perimetre_px=perim, grand_axe_px=a, petit_axe_px=b, angle_deg=angle,
                           circularite=4 * np.pi * aire / perim ** 2 if perim > 0 else np.nan))
    t = pd.DataFrame(lignes)
    t["x_reel"] = t.x_bary / gx                                        # x corrigé (pour les vitesses)
    t["ecart_centre_bary_px"] = np.hypot((t.x_bary - t.x_centre) / gx, t.y_bary - t.y_centre)
    t["rapport_axes"] = t.grand_axe_px / t.petit_axe_px
    t["d_eq_px"] = 2 * np.sqrt(t.aire_px2 / np.pi)                      # diamètre du disque de même aire
    return t


def segments_continus(images):
    """Découpe une liste d'images en morceaux sans trou (la dérivée ne doit pas enjamber un trou)."""
    seg = np.cumsum(np.r_[0, np.diff(images) != 1])
    return seg


def deriver(t, col, fps, ordre, fenetre_ms=7.0):
    """Dérivée lissée (filtre de Savitzky-Golay : on ajuste localement un polynôme de degré 3 sur ~7 ms)."""
    out = np.full(len(t), np.nan)
    seg = segments_continus(t.image.values)
    for s in np.unique(seg):
        i = seg == s
        n = i.sum()
        fen = int(round(fenetre_ms * 1e-3 * fps)) | 1
        fen = min(fen, n if n % 2 else n - 1)
        if fen < 5:
            continue
        out[i] = savgol_filter(t.loc[i, col].values, fen, 3, deriv=ordre, delta=1 / fps)
    return out


def vitesses(t, fps, corr=None, gx=1.0, tau_ms=5.0):
    """Vitesses (px/s) et accélérations (px/s²) du barycentre. vy > 0 = montée.
    Si corr (déplacements par corrélation) est fourni, on FUSIONNE deux mesures (« filtre complémentaire ») :
      - le barycentre du contour donne la bonne position moyenne, mais tremble d'environ 1 px d'une image à l'autre ;
      - la corrélation donne un déplacement très régulier d'une image à l'autre, mais peut dériver lentement
        (la bulle se déforme).
    Position fusionnée = position par corrélation + (écart barycentre − corrélation) lissé sur ~tau_ms.
    On garde ainsi le meilleur des deux : la position exacte du barycentre, sans son tremblement."""
    t["x_fus"], t["y_fus"] = t.x_reel.astype(float), t.y_bary.astype(float)
    if corr:
        sig = max(tau_ms * 1e-3 * fps, 1)
        seg = segments_continus(t.image.values)
        for s in np.unique(seg):
            i = np.nonzero(seg == s)[0]
            dx = np.array([corr[n][0] / gx if n in corr else np.nan for n in t.image.values[i]])
            dy = np.array([corr[n][1] if n in corr else np.nan for n in t.image.values[i]])
            # image sans corrélation (première image, score faible) : on prend le déplacement du barycentre
            dx = np.where(np.isnan(dx), np.r_[0, np.diff(t.x_reel.values[i])], dx)
            dy = np.where(np.isnan(dy), np.r_[0, np.diff(t.y_bary.values[i])], dy)
            dx[0] = dy[0] = 0
            xc, yc = np.cumsum(dx), np.cumsum(dy)
            ex = gaussian_filter1d(t.x_reel.values[i] - xc, sig, mode="nearest")
            ey = gaussian_filter1d(t.y_bary.values[i] - yc, sig, mode="nearest")
            t.loc[t.index[i], "x_fus"] = xc + ex
            t.loc[t.index[i], "y_fus"] = yc + ey
    t["vx_px_s"] = deriver(t, "x_fus", fps, 1)
    t["vy_px_s"] = -deriver(t, "y_fus", fps, 1)
    t["v_px_s"] = np.hypot(t.vx_px_s, t.vy_px_s)
    t["ax_px_s2"] = deriver(t, "x_fus", fps, 2, fenetre_ms=10.0)
    t["ay_px_s2"] = -deriver(t, "y_fus", fps, 2, fenetre_ms=10.0)
    t["vy_barycentre_seul_px_s"] = -deriver(t, "y_bary", fps, 1)       # pour comparaison (ancienne méthode)
    return t


def montee_libre(t, frac=0.7):
    """Portion de « MONTÉE LIBRE » : à partir du moment où la vitesse verticale dépasse durablement
    frac × sa valeur haute (la bulle a quitté la buse / le tube), jusqu'à la fin du suivi.
    Renvoie : masque, vitesse moyenne (pente de la droite y(t), régression linéaire) et sa dispersion
    (écart-type de la vitesse instantanée sur la portion : elle traduit les vraies oscillations de la bulle)."""
    vy = t.vy_px_s.values
    haut = np.nanpercentile(vy, 90)
    au_dessus = ndi.binary_opening(np.nan_to_num(vy) >= frac * haut, structure=np.ones(9))
    if not au_dessus.any():
        return np.zeros(len(t), bool), np.nan, np.nan
    m = np.zeros(len(t), bool)
    m[np.argmax(au_dessus):] = True
    if m.sum() < 5:
        return m, np.nan, np.nan
    p = np.polyfit(t.t_ms.values[m] / 1000, -t.y_fus.values[m], 1)
    return m, p[0], np.nanstd(vy[m])


# ============================================================
# F. PHYSIQUE : forces, nombres sans dimension, modèles
# ============================================================
def cd_tomiyama(Re, Eo, systeme="contamine"):
    """Coefficient de traînée d'une bulle isolée (Tomiyama et al., 1998, JSME Int. J. B 41:472).
    'pur' : liquide très propre ; 'contamine' : eau du robinet, présence d'impuretés (cas le plus réaliste ici)."""
    Re = np.maximum(Re, 1e-6)
    forme = 8 / 3 * Eo / (Eo + 4)
    if systeme == "pur":
        return np.maximum(np.minimum(16 / Re * (1 + 0.15 * Re ** 0.687), 48 / Re), forme)
    if systeme == "peu_contamine":
        return np.maximum(np.minimum(24 / Re * (1 + 0.15 * Re ** 0.687), 72 / Re), forme)
    return np.maximum(24 / Re * (1 + 0.15 * Re ** 0.687), forme)


def vitesse_terminale_modeles(d, liq):
    """Vitesse terminale [m/s] d'une bulle de diamètre équivalent d [m] dans le liquide liq, selon plusieurs modèles.
    - Stokes (bulle « rigide », très faible Reynolds)  U = Δρ g d² / (18 μ)
    - Hadamard-Rybczynski (bulle à interface libre)   U = Δρ g d² / (12 μ)
    - Mendelson (1967, analogie des ondes)            U = sqrt(2σ/(ρ d) + g d / 2)
    - Tomiyama « pur » et « contaminé » : on résout Archimède = Traînée."""
    rho, mu, sig = liq["rho"], liq["mu"], liq["sigma"]
    dr = rho - RHO_AIR
    out = dict(stokes=dr * G * d ** 2 / (18 * mu), hadamard=dr * G * d ** 2 / (12 * mu),
               mendelson=np.sqrt(2 * sig / (rho * d) + G * d / 2))
    Eo = dr * G * d ** 2 / sig
    for sysm in ("pur", "contamine"):
        f = lambda U: 4 / 3 * dr * G * d - cd_tomiyama(rho * U * d / mu, Eo, sysm) * rho * U ** 2
        try:
            out["tomiyama_" + sysm] = brentq(f, 1e-6, 5.0)
        except ValueError:
            out["tomiyama_" + sysm] = np.nan
    return out


def regime_clift(Re, Eo):
    """Forme attendue d'après le diagramme de Clift, Grace & Weber (1978), simplifié."""
    if Eo < 0.25 or Re < 1:
        return "sphérique"
    if Eo > 40 and Re > 1.2:
        return "calotte sphérique"
    return "ellipsoïdale (oscillante)" if Re > 500 else "ellipsoïdale"


def estimer_echelle(U_px_s, d_px, liq, modele="tomiyama_contamine"):
    """Échelle (mm/px) qui rend la vitesse mesurée compatible avec un modèle de vitesse terminale
    ("tomiyama_contamine", "tomiyama_pur" ou "mendelson").
    Principe : vitesse (px/s) × échelle = U_modèle(diamètre (px) × échelle) ; une seule inconnue, l'échelle.
    ⚠ ESTIMATION SEULEMENT (±20 % au moins : la vitesse réelle dépend de la propreté de l'eau, du tube voisin,
    du sillage de la bulle précédente). À remplacer par une MESURE (règle ou objet de taille connue dans l'image)."""
    def f(s_mm):
        s = s_mm * 1e-3
        return U_px_s * s - vitesse_terminale_modeles(d_px * s, liq)[modele]
    try:
        return brentq(f, 0.005, 1.0)
    except ValueError:
        return np.nan


def forces(t, mm_par_px, liq, CA=0.5, systeme="contamine"):
    """Bilan des forces sur la bulle (axe vertical vers le haut), en micro-newtons (µN).
    - Archimède  F_A = ρ_L V g                     (pousse vers le haut)
    - Poids      F_P = ρ_air V g                   (vers le bas, ~1000 fois plus petit)
    - Inertie    (ρ_air + C_A ρ_L) V a             (masse de la bulle + « masse ajoutée » de liquide entraîné)
    - Traînée MESURÉE = F_A − F_P − inertie        (ce qui reste quand on connaît tout le reste)
    - Traînée MODÈLE  = ½ ρ_L C_D S U²             (C_D de Tomiyama), pour comparaison
    - Force latérale  = inertie horizontale + traînée horizontale (portance, effet du tube/paroi)
    Volume : sphéroïde aplati V = π/6 · a² · b (a = grand axe, b = petit axe).
    Nombres sans dimension : Re (inertie/viscosité), Eo (gravité/tension de surface),
    We (inertie/tension de surface), Mo (propriétés du liquide seul)."""
    s = mm_par_px * 1e-3
    rho, mu, sig = liq["rho"], liq["mu"], liq["sigma"]
    a, b = t.grand_axe_px * s, t.petit_axe_px * s
    V = np.pi / 6 * a ** 2 * b
    d = (6 * V / np.pi) ** (1 / 3)
    S = np.pi * d ** 2 / 4
    U = t.v_px_s * s
    vy, vx = t.vy_px_s * s, t.vx_px_s * s
    ay, ax = t.ay_px_s2 * s, t.ax_px_s2 * s
    m_eff = (RHO_AIR + CA * rho) * V
    t["V_mm3"] = V * 1e9
    t["d_eq_mm"] = d * 1e3
    t["U_m_s"] = U
    t["vy_m_s"] = vy
    t["F_archimede_uN"] = rho * V * G * 1e6
    t["F_poids_uN"] = RHO_AIR * V * G * 1e6
    t["F_inertie_uN"] = m_eff * ay * 1e6
    t["F_trainee_mes_uN"] = t.F_archimede_uN - t.F_poids_uN - t.F_inertie_uN
    t["Re"] = rho * U * d / mu
    t["Eo"] = (rho - RHO_AIR) * G * d ** 2 / sig
    t["We"] = rho * U ** 2 * d / sig
    t["Mo"] = G * mu ** 4 * (rho - RHO_AIR) / (rho ** 2 * sig ** 3)
    t["Cd_mes"] = 2 * t.F_trainee_mes_uN * 1e-6 / (rho * S * np.maximum(vy, 1e-4) ** 2)
    t["Cd_tomiyama"] = cd_tomiyama(t.Re.values, t.Eo.values, systeme)
    t["F_trainee_modele_uN"] = 0.5 * rho * t.Cd_tomiyama * S * U * vy * 1e6
    t["F_laterale_uN"] = (m_eff * ax + 0.5 * rho * t.Cd_tomiyama * S * U * vx) * 1e6
    return t


# ============================================================
# G. FIGURES ET CONTRÔLE VISUEL
# ============================================================
def vignette(film, n, M, ligne, z=3, h=None, titre=""):
    """Image zoomée autour de la bulle avec : contour (rouge), barycentre (croix verte), centre (losange bleu)."""
    cy, cx = ndi.center_of_mass(M)
    ys, xs = np.nonzero(M)
    h = h or int(max(np.ptp(xs), np.ptp(ys)) * 0.85 + 20)
    im = film.brute(n)
    Hh, Ww = im.shape
    x1, y1 = int(np.clip(cx - h, 0, Ww - 2 * h)), int(np.clip(cy - h, 0, Hh - 2 * h))
    roi = im[y1:y1 + 2 * h, x1:x1 + 2 * h]
    g = (255 * (roi / max(np.percentile(roi, 99.5), 1e-6)).clip(0, 1)).astype(np.uint8)
    c = cv2.cvtColor(cv2.resize(g, None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC), cv2.COLOR_GRAY2BGR)
    for cc in measure.find_contours(np.pad(M[y1:y1 + 2 * h, x1:x1 + 2 * h], 1).astype(float), .5):
        cv2.polylines(c, [((cc[:, ::-1] - .5) * z).astype(np.int32)], True, (0, 0, 255), 2)
    if ligne is not None:
        cv2.drawMarker(c, (int((ligne.x_bary - x1) * z), int((ligne.y_bary - y1) * z)), (0, 255, 0), cv2.MARKER_CROSS, 16, 2)
        cv2.drawMarker(c, (int((ligne.x_centre - x1) * z), int((ligne.y_centre - y1) * z)), (255, 160, 0), cv2.MARKER_DIAMOND, 12, 2)
    cv2.putText(c, titre or f"image {n}", (8, 26), 0, .7, (0, 255, 255), 2)
    return c


def planche(vignettes, ncol=4):
    taille = max(v.shape[0] for v in vignettes)
    v = [cv2.resize(x, (taille, taille)) for x in vignettes]
    while len(v) % ncol:
        v.append(np.zeros_like(v[0]))
    return np.vstack([np.hstack(v[i:i + ncol]) for i in range(0, len(v), ncol)])
