// Diaporama Jalon 1 – PST « Détachement et remontée d'une bulle »
const pptxgen = require("pptxgenjs");
const path = require("path");
const fs = require("fs");
const React = require("react");
const ReactDOMServer = require("react-dom/server");
const sharp = require("sharp");
const fa = require("react-icons/fa");
const { applyTheme } = require(process.env.SKILL + "/scripts/apply_theme.js");

const A = (f) => path.join(__dirname, "assets", f);
const OUT = process.argv[2] || "deck.pptx";

const THEME = {
  name: "PST Bulle",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1A2433", lt1: "FFFFFF", dk2: "0E3B5C", lt2: "EAF2F8",
    accent1: "1B7A9C", accent2: "E4572E", accent3: "F2A541", accent4: "4E8F5A",
    accent5: "7A8B99", accent6: "2BB3C0", hlink: "1B7A9C", folHlink: "0E3B5C",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9"; // 10 x 5.625
pres.title = "Détachement et remontée d'une bulle – Jalon 1";
pres.author = "PST CentraleSupélec";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

const PIED = "PST CentraleSupélec · Détachement et remontée d'une bulle · Jalon 1";
pres.defineSlideMaster({
  title: "TITRE",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 1.35, w: 5.3, h: 1.6, fontSize: 32, bold: true, color: C.background1, valign: "bottom", align: "left", margin: 0 }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.5, y: 3.05, w: 5.3, h: 1.3, fontSize: 14, color: C.background2, valign: "top", align: "left", margin: 0 }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: HEX.lt1 },
  margin: [0.5, 0.45, 0.45, 0.45],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.45, y: 0.22, w: 9.1, h: 0.78, fontSize: 21, bold: true, color: C.text2, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: PIED, options: { x: 0.45, y: 5.3, w: 6, h: 0.22, fontSize: 8, color: C.accent5, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.3, w: 0.45, h: 0.22, fontSize: 8, color: C.accent5, align: "right" },
});
pres.defineSlideMaster({
  title: "SOMBRE",
  background: { color: HEX.dk2 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.45, y: 0.22, w: 9.1, h: 0.78, fontSize: 21, bold: true, color: C.background1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: PIED, options: { x: 0.45, y: 5.3, w: 6, h: 0.22, fontSize: 8, color: C.background2, margin: 0 } } },
  ],
  slideNumber: { x: 9.1, y: 5.3, w: 0.45, h: 0.22, fontSize: 8, color: C.background2, align: "right" },
});

async function icone(Ic, couleur = "#FFFFFF") {
  const svg = ReactDOMServer.renderToStaticMarkup(React.createElement(Ic, { color: couleur, size: 256 }));
  const buf = await sharp(Buffer.from(svg)).png().toBuffer();
  return "image/png;base64," + buf.toString("base64");
}
function carte(s, x, y, w, h, nom, fill = C.background2) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, fill: { color: fill }, line: { color: fill }, rectRadius: 0.06, objectName: nom });
}
function pastille(s, x, y, n, couleur = C.accent1, d = 0.34) {
  s.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: couleur }, line: { color: couleur }, objectName: "pastille " + n });
  s.addText(String(n), { x, y, w: d, h: d, fontSize: 12, bold: true, color: C.background1, align: "center", valign: "middle", margin: 0, isTextBox: true });
}
function chiffre(s, x, y, w, h, gros, petit, couleur = C.accent1, nom = "chiffre") {
  carte(s, x, y, w, h, nom);
  const compact = h < 1.15;
  const hg = compact ? 0.4 : 0.55;
  s.addText(gros, { x: x + 0.15, y: y + 0.07, w: w - 0.3, h: hg, fontSize: compact ? 19 : 24, bold: true, color: couleur, fontFace: THEME.headFontFace, margin: 0, valign: "middle", isTextBox: true });
  s.addText(petit, { x: x + 0.15, y: y + hg + 0.1, w: w - 0.3, h: h - hg - 0.15, fontSize: compact ? 10 : 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
}
const legende = (s, txt, x, y, w, h = 0.3, opts = {}) =>
  s.addText(txt, Object.assign({ x, y, w, h, fontSize: 10, color: C.accent5, margin: 0, valign: "top", isTextBox: true }, opts));

(async () => {
  const ICO = {
    huile: await icone(fa.FaOilCan), engrenage: await icone(fa.FaCogs), batterie: await icone(fa.FaCarBattery),
    camera: await icone(fa.FaCamera), flacon: await icone(fa.FaFlask), goutte: await icone(fa.FaTint),
    palette: await icone(fa.FaPalette), regle: await icone(fa.FaRulerHorizontal), cible: await icone(fa.FaBullseye),
    calque: await icone(fa.FaLayerGroup),
  };
  const v7 = JSON.parse(fs.readFileSync(A("v7.json")));
  const cmp = JSON.parse(fs.readFileSync(A("cmp2.json")));

  // ---------------------------------------------------------------- 1. TITRE
  pres.addSection({ title: "Ouverture" });
  let s = pres.addSlide({ masterName: "TITRE", sectionTitle: "Ouverture" });
  s.addText("Détachement et remontée d'une bulle", { placeholder: "title" });
  s.addText([
    { text: "De l'imagerie rapide aux forces sur la bulle, vers le refroidissement des moteurs électriques", options: { breakLine: true } },
    { text: " ", options: { breakLine: true, fontSize: 8 } },
    { text: "Jalon n° 1 · Projet Scientifique Transversal · CentraleSupélec · 15 décembre 2026", options: { fontSize: 11 } },
  ], { placeholder: "body" });
  s.addImage({ path: A("tp3_traversee.png"), x: 6.2, y: 0.9, w: 3.3, h: 3.3, objectName: "photo traversée", altText: "Bulle traversant l'interface eau / huile d'olive (TP 3)" });
  s.addText("Bulle traversant l'interface eau / huile d'olive (TP 3, 2 000 images/s)", { x: 6.2, y: 4.28, w: 3.3, h: 0.4, fontSize: 10, color: C.background2, margin: 0, isTextBox: true });
  s.addNotes("Bonjour. Notre groupe étudie deux phases de la vie d'une bulle : son détachement et sa remontée. En 15 minutes : les enjeux, nos quatre séances expérimentales et ce qu'elles nous ont appris, le programme d'analyse d'images que nous avons développé, et enfin nos prochaines étapes avec un objectif chiffré pour le jalon de février. L'image montre une bulle qui traverse la couche d'huile d'olive lors du TP 3.");

  // ---------------------------------------------------------------- 2. EN BREF
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Ouverture" });
  s.addText("En bref : un programme qui trouve, suit et mesure seul les bulles d'une banque d'images", { placeholder: "title" });
  const kpi = [
    ["11 bulles", "repérées automatiquement dans les 801 images du TP 3 ; 6 suivies de la buse jusqu'à l'interface", C.accent1],
    ["13,1 Hz", "fréquence de détachement : une bulle toutes les 76 ± 2 ms, de taille identique à ±2 %", C.accent1],
    ["÷ 5", "bruit sur la vitesse, en combinant le contour et la corrélation d'image (252 → 46 px/s)", C.accent1],
    ["1,4 ×", "plus lente dans l'huile d'olive que dans l'eau : résultat indépendant de l'échelle", C.accent2],
  ];
  kpi.forEach(([g, p, c], i) => chiffre(s, 0.45 + i * 2.32, 1.2, 2.15, 2.2, g, p, c, "kpi " + (i + 1)));
  carte(s, 0.45, 3.65, 9.1, 1.35, "bandeau objectif", C.accent1);
  s.addImage({ data: ICO.cible, x: 0.7, y: 3.98, w: 0.6, h: 0.6, objectName: "icône objectif" });
  s.addText([
    { text: "Objectif pour le jalon du 2 février : ", options: { bold: true } },
    { text: "passer d'une bulle à une statistique (≥ 20 bulles, 3 débits d'air), en unités physiques, dans l'eau et dans l'huile, et confronter nos mesures aux lois de détachement et de montée." },
  ], { x: 1.55, y: 3.75, w: 7.8, h: 1.15, fontSize: 14, color: C.background1, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("Les quatre messages à retenir. Un : notre programme repère seul toutes les bulles distinctes d'un film et reconstitue leurs trajectoires. Deux : le détachement au bout du tube est très régulier, 13 bulles par seconde, toutes de la même taille. Trois : nous avons divisé par cinq le bruit sur la vitesse. Quatre : la bulle est environ 1,4 fois plus lente dans l'huile que dans l'eau, un rapport qui ne dépend pas de l'échelle, encore estimée. Notre objectif pour février est de passer à une vraie statistique en unités physiques.");

  // ---------------------------------------------------------------- 3. PÉRIMÈTRE
  pres.addSection({ title: "1. Enjeux" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "1. Enjeux" });
  s.addText("Nous étudions les phases 3 et 4 de la vie d'une bulle : détachement et remontée", { placeholder: "title" });
  s.addImage({ path: A("cycle.png"), x: 0.45, y: 1.15, w: 5.6, h: 3.01, objectName: "schéma cycle", altText: "Cycle de vie d'une bulle : nucléation, croissance, détachement, remontée, arrivée à l'interface, éclatement" });
  legende(s, "Cycle de vie d'une bulle (support de cours PST). Phase aqueuse en bas, phase organique (huile) au-dessus.", 0.45, 4.22, 5.6, 0.4);
  carte(s, 6.3, 1.15, 3.25, 1.55, "carte périmètre");
  s.addText([
    { text: "Notre périmètre", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "3. Détachement : taille et fréquence", options: { breakLine: true } },
    { text: "4. Remontée : vitesse, forme, forces", options: { breakLine: true } },
    { text: "L'autre groupe étudie l'arrivée à l'interface et l'éclatement (5-6).", options: { fontSize: 11, color: C.accent5 } },
  ], { x: 6.45, y: 1.22, w: 2.95, h: 1.42, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  carte(s, 6.3, 2.85, 3.25, 1.77, "carte questions");
  s.addText([
    { text: "Nos questions", options: { bold: true, color: C.accent2, breakLine: true } },
    { text: "Quelle taille au détachement, à quelle fréquence ?", options: { bullet: { indent: 12 }, breakLine: true } },
    { text: "À quelle vitesse la bulle monte-t-elle ?", options: { bullet: { indent: 12 }, breakLine: true } },
    { text: "Quelles forces, et que change un liquide visqueux ?", options: { bullet: { indent: 12 } } },
  ], { x: 6.45, y: 2.92, w: 2.95, h: 1.64, fontSize: 13, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 3, isTextBox: true });
  s.addNotes("Le schéma du cours décrit la vie d'une bulle : elle naît, grossit, se détache, remonte, arrive à l'interface puis éclate. Notre groupe traite le détachement et la remontée ; l'autre groupe traite l'arrivée et l'éclatement. Nos trois questions : quelle est la taille et la fréquence de détachement, à quelle vitesse la bulle monte, et quelles forces agissent sur elle, en particulier dans un liquide visqueux comme l'huile.");

  // ---------------------------------------------------------------- 4. APPLICATION
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "1. Enjeux" });
  s.addText("Application : dans un moteur électrique refroidi par huile, les bulles freinent l'évacuation de la chaleur", { placeholder: "title" });
  const app = [
    [ICO.engrenage, "De l'air entre dans l'huile", "Engrenages qui barbotent, jets d'huile projetés sur les bobinages : au-delà de 20 000 tr/min, l'huile se charge d'air et de mousse."],
    [ICO.huile, "L'air dégrade le refroidissement", "Avec ~20 % d'air, l'huile évacue la chaleur à peu près comme une huile deux fois plus visqueuse sans air (Lubricants, 2025)."],
    [ICO.batterie, "Même physique en refroidissement diphasique", "Batteries et électronique plongées dans un fluide qui bout : la chaleur part avec les bulles qui se détachent et remontent."],
  ];
  app.forEach(([ic, t, d], i) => {
    const y = 1.2 + i * 1.2;
    s.addShape(pres.shapes.OVAL, { x: 0.45, y, w: 0.62, h: 0.62, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "rond icône " + i });
    s.addImage({ data: ic, x: 0.58, y: y + 0.13, w: 0.36, h: 0.36, objectName: "icône " + i });
    s.addText(t, { x: 1.25, y: y - 0.02, w: 4.6, h: 0.32, fontSize: 14, bold: true, color: C.text2, margin: 0, isTextBox: true });
    s.addText(d, { x: 1.25, y: y + 0.3, w: 4.6, h: 0.75, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  carte(s, 6.15, 1.2, 3.4, 3.45, "carte enjeu", C.text2);
  s.addText([
    { text: "Désaérer l'huile, c'est attendre que les bulles remontent", options: { bold: true, fontSize: 15, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Le temps de séjour d'une bulle dépend de sa taille au détachement et de sa vitesse de remontée : exactement nos phases 3 et 4.", options: { fontSize: 12, breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "L'huile d'olive (≈ 80 mPa·s, 80 × l'eau) a une viscosité du même ordre qu'une huile de transmission froide : un analogue simple et sans danger.", options: { fontSize: 12 } },
  ], { x: 6.35, y: 1.35, w: 3.0, h: 3.2, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Pourquoi c'est utile. Dans un moteur de voiture électrique refroidi par huile, les engrenages et les jets d'huile mélangent de l'air au fluide. À haut régime, l'huile peut contenir environ 20 % d'air, ce qui la rend aussi peu efficace pour évacuer la chaleur qu'une huile deux fois plus visqueuse sans air (article de la revue Lubricants, 2025 ; voir aussi le dossier de la STLE, 2024). Dans le refroidissement diphasique des batteries, la chaleur part justement avec des bulles de vapeur qui se détachent et remontent. Dans les deux cas, la question est la même : combien de temps une bulle met-elle à quitter le liquide ? C'est pourquoi nous mesurons la taille au détachement et la vitesse de remontée, y compris dans l'huile d'olive, qui sert d'analogue visqueux.");

  // ---------------------------------------------------------------- 5. LES TP
  pres.addSection({ title: "2. Expériences" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "2. Expériences" });
  s.addText("Quatre séances de TP : chacune a corrigé notre protocole", { placeholder: "title" });
  const tps = [
    [ICO.calque, "TP 1", "Film liquide figé", "Bloc de résine contenant des particules immobiles : leur flou (défocalisation) donne l'épaisseur du film.", "Méthode de mesure d'épaisseur, réutilisable pour le film qui draine sous la bulle."],
    [ICO.camera, "TP 2", "Essaim de bulles dans l'eau", "Caméra rapide à 2 000 et 3 000 images/s, pierre poreuse, mousse en surface.", "3 000 images/s suffisent ; l'essaim est trop dense : bulles collées entre elles."],
    [ICO.flacon, "TP 3", "Eau + couche d'huile d'olive", "Air injecté par un tube recourbé, 801 images à 2 000 images/s, deux liquides.", "Chaîne régulière idéale pour la statistique ; paroi courbe = effet loupe ; huile peu éclairée."],
    [ICO.palette, "TP 4 · à venir", "Colorant autour de la bulle", "Visualiser le mouvement du liquide autour et derrière la bulle (sillage).", "Outil de flot optique déjà prêt ; prévoir un éclairage arrière puissant."],
  ];
  tps.forEach(([ic, n, t, f, e], i) => {
    const x = 0.45 + i * 2.32, w = 2.15;
    carte(s, x, 1.15, w, 3.95, "carte " + n, i === 3 ? "FFF4E8" : C.background2);
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: 1.3, w: 0.5, h: 0.5, fill: { color: i === 3 ? C.accent2 : C.accent1 }, line: { color: i === 3 ? C.accent2 : C.accent1 }, objectName: "rond " + n });
    s.addImage({ data: ic, x: x + 0.27, y: 1.42, w: 0.26, h: 0.26, objectName: "icône " + n });
    s.addText(n, { x: x + 0.75, y: 1.3, w: w - 0.85, h: 0.5, fontSize: 15, bold: true, color: i === 3 ? C.accent2 : C.text2, margin: 0, valign: "middle", isTextBox: true });
    s.addText([
      { text: t, options: { bold: true, breakLine: true } },
      { text: f },
    ], { x: x + 0.15, y: 1.95, w: w - 0.3, h: 1.55, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
    s.addText([
      { text: "Enseignement", options: { bold: true, color: C.accent1, breakLine: true } },
      { text: e },
    ], { x: x + 0.15, y: 3.55, w: w - 0.3, h: 1.45, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addNotes("Nos quatre séances. Au TP 1, nous ne regardions pas encore de bulles : un bloc de résine contenait des particules immobiles, et leur flou permettait d'estimer l'épaisseur d'un film liquide. Au TP 2, nous avons filmé un essaim de bulles à 3 000 images par seconde : c'est assez rapide, mais l'essaim est si dense que les bulles se touchent. Au TP 3, nous avons ajouté une couche d'huile d'olive au-dessus de l'eau et injecté l'air par un tube : on obtient une chaîne de bulles très régulière, idéale pour faire des statistiques, mais la bouteille ronde déforme l'image horizontalement et l'huile est peu éclairée. Le TP 4, à venir, utilisera un colorant pour voir le mouvement du liquide ; notre outil de mesure est déjà prêt.");

  // ---------------------------------------------------------------- 6. LIEN TP1
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "2. Expériences" });
  s.addText("Lien avec le TP 1 : arrêtée par l'interface, la bulle attend qu'un film liquide s'amincisse", { placeholder: "title" });
  // schéma
  carte(s, 0.45, 1.15, 4.6, 3.55, "cadre schéma", "F4F8FB");
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 1.3, w: 4.3, h: 1.05, fill: { color: "F2D98C" }, line: { color: "F2D98C" }, objectName: "huile" });
  s.addText("Huile (phase organique)", { x: 0.7, y: 1.36, w: 3, h: 0.3, fontSize: 11, color: C.text1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.RECTANGLE, { x: 0.6, y: 2.35, w: 4.3, h: 2.2, fill: { color: "CFE6F3" }, line: { color: "CFE6F3" }, objectName: "eau" });
  s.addText("Eau", { x: 0.7, y: 4.2, w: 1, h: 0.3, fontSize: 11, color: C.text1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.OVAL, { x: 1.75, y: 2.5, w: 2.0, h: 1.0, fill: { color: C.background1 }, line: { color: C.text2, width: 1.5 }, objectName: "bulle" });
  s.addText("bulle", { x: 1.75, y: 2.75, w: 2.0, h: 0.5, fontSize: 12, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: 2.75, y: 2.35, w: 0, h: 0.15, line: { color: C.accent2, width: 1.5, beginArrowType: "triangle", endArrowType: "triangle" }, objectName: "cote h" });
  s.addText("h : film d'eau", { x: 2.85, y: 2.0, w: 1.2, h: 0.3, fontSize: 11, bold: true, color: C.accent2, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: 1.2, y: 2.45, w: 0.9, h: 0.0, line: { color: C.accent1, width: 1.5, beginArrowType: "triangle" }, objectName: "drainage gauche" });
  s.addShape(pres.shapes.LINE, { x: 3.4, y: 2.45, w: 0.9, h: 0.0, line: { color: C.accent1, width: 1.5, endArrowType: "triangle" }, objectName: "drainage droite" });
  s.addText("le film d'eau s'écoule sur les côtés et s'amincit", { x: 0.7, y: 3.6, w: 4.1, h: 0.3, fontSize: 10, color: C.accent1, align: "center", margin: 0, isTextBox: true });
  // texte
  s.addText([
    { text: "Au TP 1", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "On mesurait l'épaisseur d'un film figé grâce au flou de particules immobiles.", options: { breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Au TP 3", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "La bulle s'écrase ≈ 15 ms contre l'interface avant de passer : le film d'eau qui la sépare de l'huile doit d'abord s'amincir.", options: { breakLine: true } },
    { text: " ", options: { fontSize: 6, breakLine: true } },
    { text: "Ce que cela apporte", options: { bold: true, color: C.accent2, breakLine: true } },
    { text: "L'épaisseur h(t) de ce film décide du temps d'arrêt, de la traversée et de l'éclatement. Les méthodes du TP 1 (particules défocalisées) ou du LGPM (imagerie confocale) permettraient de la mesurer." },
  ], { x: 5.3, y: 1.15, w: 4.25, h: 3.55, fontSize: 13, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Pourquoi le TP 1 reste utile. Au TP 1, nous mesurions l'épaisseur d'un film liquide figé grâce au flou de particules immobiles dans une résine. Or, sur nos films du TP 3, chaque bulle reste environ 15 millisecondes écrasée contre l'interface eau-huile avant de la traverser : un film d'eau la sépare de l'huile et il doit s'amincir, en s'écoulant sur les côtés, avant que la bulle ne passe. C'est le même mécanisme qui gouverne l'éclatement à la surface. Mesurer l'épaisseur de ce film, avec la technique du TP 1 ou l'imagerie confocale du laboratoire LGPM, relierait directement nos deux sujets.");

  // ---------------------------------------------------------------- 7. TP3 PHÉNOMÈNES
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "2. Expériences" });
  s.addText("Le TP 3 montre toute la vie de la bulle, de la buse jusqu'à la surface de l'huile", { placeholder: "title" });
  const ph = [
    ["tp3_croissance.png", "A · Croissance", "La bulle gonfle au bout du tube (≈ 35 ms)"],
    ["tp3_decollement.png", "B · Détachement", "Elle glisse le long du tube puis s'en décolle (≈ 65 ms)"],
    ["tp3_montee.png", "C · Montée libre", "Forme aplatie et oscillante, rapport d'axes ≈ 1,9"],
    ["tp3_interface.png", "D · Arrivée", "Elle s'écrase contre l'interface eau / huile"],
    ["tp3_traversee.png", "E · Traversée", "Elle entraîne une gaine et une colonne d'eau dans l'huile"],
    ["tp3_huile.png", "F · Dans l'huile", "Montée plus lente, puis arrêt sous la surface libre"],
  ];
  ph.forEach(([img, t, d], i) => {
    const x = 0.45 + i * 1.54, w = 1.44;
    s.addImage({ path: A(img), x, y: 1.2, w, h: w, objectName: "phase " + (i + 1), altText: t + " : " + d });
    s.addText(t, { x, y: 2.75, w, h: 0.3, fontSize: 12, bold: true, color: i < 3 ? C.accent1 : C.accent2, margin: 0, isTextBox: true });
    s.addText(d, { x, y: 3.05, w, h: 0.85, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  carte(s, 0.45, 4.05, 9.1, 0.95, "bandeau TP3");
  s.addText([
    { text: "Notre périmètre (phases 3 et 4 du cours) : A à C, en bleu. ", options: { bold: true, color: C.accent1 } },
    { text: "D à F (orange) concernent l'interface : la traversée avec entraînement d'eau est décrite dans la littérature (Kemiha et al., 2007 ; Dietrich et al., 2008)." },
  ], { x: 0.6, y: 4.1, w: 8.8, h: 0.85, fontSize: 12, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("Voici, image par image, ce que montre le film du TP 3 pour une même bulle. Un : elle grossit au bout du tube. Deux : elle glisse le long du tube puis s'en décolle, après environ 65 millisecondes. Trois : elle monte librement, aplatie, en oscillant. Quatre : elle s'écrase contre l'interface entre l'eau et l'huile. Cinq : elle traverse en emportant de l'eau avec elle, une sorte de gaine et de colonne d'eau dans l'huile, phénomène connu dans la littérature. Six : elle monte plus lentement dans l'huile et s'arrête sous la surface avant d'éclater. Les trois premières phases sont notre sujet ; les suivantes font le lien avec l'autre groupe.");

  // ---------------------------------------------------------------- 8. PIPELINE
  pres.addSection({ title: "3. Traitement des données" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "3. Traitement des données" });
  s.addText("Le nouveau programme analyse un film entier sans réglage manuel, image par image", { placeholder: "title" });
  const et = [
    ["Fond", "Médiane de 100 images : la cuve et le tube sans les bulles"],
    ["Détection", "Image − fond : toutes les bulles distinctes de chaque image"],
    ["Catalogue", "Les bulles sont reliées d'une image à l'autre : n°, image de début, de fin"],
    ["Séquence", "Choix d'une bulle et de ses images x → y"],
    ["Contour", "Programmation dynamique (méthode du TP 2), image par image"],
    ["Mesures", "Barycentre, vitesse, forme, forces, statistiques"],
  ];
  et.forEach(([t, d], i) => {
    const x = 0.45 + i * 1.54, w = 1.38;
    carte(s, x, 1.2, w, 2.2, "étape " + (i + 1));
    pastille(s, x + 0.12, 1.32, i + 1, i === 2 || i === 4 ? C.accent2 : C.accent1);
    s.addText(t, { x: x + 0.12, y: 1.75, w: w - 0.2, h: 0.32, fontSize: 13, bold: true, color: C.text2, margin: 0, isTextBox: true });
    s.addText(d, { x: x + 0.12, y: 2.08, w: w - 0.2, h: 1.25, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
    if (i < 5) s.addShape(pres.shapes.RIGHT_ARROW, { x: x + w + 0.02, y: 2.18, w: 0.13, h: 0.2, fill: { color: C.accent5 }, line: { color: C.accent5 }, objectName: "flèche " + i });
  });
  carte(s, 0.45, 3.6, 4.45, 1.4, "carte nouveau", C.text2);
  s.addText([
    { text: "Ce qui est nouveau", options: { bold: true, breakLine: true } },
    { text: "Plus de numéros d'images à régler à la main : à chaque image, le programme vérifie s'il peut se fier au bord de la bulle (≥ 95 % du contour sur un bord net)." },
  ], { x: 0.6, y: 3.68, w: 4.15, h: 1.25, fontSize: 12, color: C.background1, margin: 0, valign: "top", isTextBox: true });
  carte(s, 5.1, 3.6, 4.45, 1.4, "carte sorties");
  s.addText([
    { text: "Ce que produit une exécution (≈ 2 min)", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "Catalogue des bulles, tableau image par image, courbes, vidéo de contrôle du contour, séquence d'images annotées, statistiques de détachement." },
  ], { x: 5.25, y: 3.68, w: 4.15, h: 1.25, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Le programme a été réécrit pour fonctionner sur n'importe quel film. Étape 1 : il calcule le fond, c'est-à-dire l'image de la cuve sans bulle, en prenant la médiane de cent images. Étape 2 : en soustrayant ce fond, il repère toutes les bulles de chaque image. Étape 3 : il relie les bulles d'une image à l'autre et construit un catalogue : chaque bulle reçoit un numéro, une image de début et une image de fin. Étape 4 : on choisit une bulle et la séquence d'images à analyser. Étape 5 : son contour est tracé précisément, avec la méthode mise au point au TP 2. Étape 6 : on en déduit la position, la vitesse, la forme et les forces. La grande nouveauté : plus besoin de régler à la main les numéros d'images où la méthode change ; le programme décide seul.");

  // ---------------------------------------------------------------- 9. CATALOGUE
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "3. Traitement des données" });
  s.addText("Le catalogue repère 11 bulles et révèle un détachement remarquablement régulier", { placeholder: "title" });
  s.addImage({ path: A("catalogue_tp3.png"), x: 0.45, y: 1.12, w: 2.73, h: 3.9, objectName: "catalogue", altText: "Trajectoires des 11 bulles du catalogue sur une image du film TP 3" });
    chiffre(s, 3.35, 1.12, 2.95, 1.12, "13,1 Hz", "une bulle toutes les 76 ± 2 ms (4 intervalles)", C.accent1, "stat fréquence");
  chiffre(s, 6.55, 1.12, 3.0, 1.12, "± 2 %", "dispersion du diamètre des bulles (69,6 ± 1,4 px)", C.accent1, "stat taille");
  chiffre(s, 3.35, 2.4, 2.95, 1.12, "39 – 70 ms", "durée de croissance au bout du tube avant détachement", C.accent1, "stat croissance");
  chiffre(s, 6.55, 2.4, 3.0, 1.12, "± 13 %", "dispersion de la vitesse de montée (6 bulles, 2 048 ± 259 px/s)", C.accent2, "stat vitesse");
  s.addChart(pres.charts.BAR, [{ name: "Vitesse de montée", labels: ["1", "2", "4", "7", "8", "11"], values: [1937, 2232, 2166, 2047, 2311, 1595] }], {
    x: 5.0, y: 3.62, w: 4.55, h: 1.5, barDir: "col", chartColors: [HEX.accent1],
    showTitle: true, title: "Vitesse de montée par bulle (px/s)", titleFontSize: 10, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 8, dataLabelColor: HEX.dk1, dataLabelFontFace: "+mn-lt",
    catAxisLabelFontSize: 9, catAxisLabelColor: HEX.accent5, catAxisLabelFontFace: "+mn-lt", valAxisHidden: true,
    valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 2800,
    objectName: "graphique vitesses",
  });
  s.addText("À gauche : trajectoires des bulles du catalogue (numéros) sur une image du film. La n° 11 est coupée par la fin du film.", { x: 3.35, y: 3.72, w: 1.55, h: 1.3, fontSize: 10, color: C.accent5, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Voici le catalogue construit automatiquement sur le film du TP 3 : chaque couleur est une bulle. Le programme en trouve onze ; six sont suivies de la buse jusqu'à l'interface, les autres sont des morceaux de trajectoire dans l'huile, où la bulle est mal éclairée. Premier résultat physique : le détachement est remarquablement régulier, une bulle toutes les 76 millisecondes, soit 13 par seconde, et toutes ont le même diamètre à 2 % près. La croissance au bout du tube dure de 40 à 70 millisecondes. La vitesse de montée varie davantage, de 13 % d'une bulle à l'autre, probablement à cause du contact avec le tube et du sillage de la bulle précédente.");

  // ---------------------------------------------------------------- 10. PRÉCISION
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "3. Traitement des données" });
  s.addText("Précision : deux mesures combinées divisent par cinq le bruit sur la vitesse", { placeholder: "title" });
  s.addChart(pres.charts.LINE, [
    { name: "Barycentre du contour seul", labels: v7.t.map((x) => x.toFixed(0)), values: v7.vb },
    { name: "Fusion contour + corrélation", labels: v7.t.map((x) => x.toFixed(0)), values: v7.vy },
  ], {
    x: 0.45, y: 1.1, w: 5.6, h: 3.95, chartColors: [HEX.accent5, HEX.accent2], lineSize: 1.5, lineDataSymbol: "none",
    showTitle: true, title: "Vitesse verticale de la bulle n° 7 (px/s) en fonction du temps (ms)", titleFontSize: 10, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showLegend: true, legendPos: "b", legendFontSize: 9, legendFontFace: "+mn-lt", legendColor: HEX.dk1,
    catAxisLabelFontSize: 8, catAxisLabelColor: HEX.accent5, catAxisLabelFontFace: "+mn-lt", catAxisLabelFrequency: 10,
    valAxisLabelFontSize: 8, valAxisLabelColor: HEX.accent5, valAxisLabelFontFace: "+mn-lt", valAxisMinVal: -1000, valAxisMaxVal: 6000,
    valGridLine: { color: "E3E8EC", size: 0.5 }, catGridLine: { style: "none" }, objectName: "graphique fusion",
  });
  const pr = [
    ["Contour seul", "La position est juste, mais le contour tremble d'environ 1 px : à 2 000 images/s, cela fait ±500 px/s de vitesse parasite."],
    ["Corrélation d'image", "On mesure le déplacement de toute la bulle entre deux images, au dixième de pixel (comme une mini-PIV)."],
    ["Fusion", "Tendance lente du contour + variations rapides de la corrélation : bruit 252 → 46 px/s."],
  ];
  pr.forEach(([t, d], i) => {
    pastille(s, 6.3, 1.15 + i * 1.02, i + 1, i === 2 ? C.accent2 : C.accent1, 0.3);
    s.addText([{ text: t, options: { bold: true, breakLine: true } }, { text: d }], { x: 6.72, y: 1.1 + i * 1.02, w: 2.85, h: 0.98, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  carte(s, 6.3, 4.2, 3.25, 0.85, "carte validation", C.background2);
  s.addText([{ text: "Validation : ", options: { bold: true, color: C.accent1 } }, { text: "sur le film du TP 2, le suivi automatique retrouve l'ancien suivi manuel à 1,5 px près (bulle de 90 px)." }],
    { x: 6.42, y: 4.25, w: 3.05, h: 0.75, fontSize: 11, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  s.addNotes("Un point de méthode important pour la précision. Si l'on dérive simplement la position du contour, un tremblement d'un seul pixel devient, à 2 000 images par seconde, une vitesse parasite de plusieurs centaines de pixels par seconde : c'est la courbe grise. Nous mesurons donc aussi le déplacement de la bulle entière entre deux images par corrélation d'image, au dixième de pixel près. En combinant les deux, la tendance lente du contour et les variations rapides de la corrélation, le bruit passe de 252 à 46 pixels par seconde : c'est la courbe orange. Sur le film du TP 2, le nouveau suivi automatique retrouve l'ancien suivi, réglé à la main, à 1,5 pixel près.");

  // ---------------------------------------------------------------- 11. MONTÉE
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "3. Traitement des données" });
  s.addText("La bulle reste 65 ms collée au tube, puis monte à vitesse presque constante en oscillant", { placeholder: "title" });
  const ctl = [["ctl3_300.png", "20 ms · croissance"], ["ctl3_390.png", "65 ms · décollement"], ["ctl3_480.png", "110 ms · montée libre"], ["ctl3_560.png", "150 ms · montée libre"]];
  ctl.forEach(([img, t], i) => {
    s.addImage({ path: A(img), x: 0.45 + i * 1.42, y: 1.12, w: 1.32, h: 1.32, objectName: "contrôle " + i, altText: "Contour (rouge) et barycentre (vert) à " + t });
    s.addText(t, { x: 0.45 + i * 1.42, y: 2.47, w: 1.32, h: 0.25, fontSize: 10, color: C.accent5, margin: 0, isTextBox: true });
  });
  s.addChart(pres.charts.LINE, [{ name: "Grand axe / petit axe", labels: v7.t.map((x) => x.toFixed(0)), values: v7.ra }], {
    x: 0.45, y: 2.8, w: 5.55, h: 2.25, chartColors: [HEX.accent1], lineSize: 1.5, lineDataSymbol: "none",
    showTitle: true, title: "Déformation : grand axe / petit axe (1 = ronde) en fonction du temps (ms)", titleFontSize: 10, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showLegend: false, catAxisLabelFontSize: 8, catAxisLabelColor: HEX.accent5, catAxisLabelFontFace: "+mn-lt", catAxisLabelFrequency: 10,
    valAxisLabelFontSize: 8, valAxisLabelColor: HEX.accent5, valAxisLabelFontFace: "+mn-lt", valAxisMinVal: 1, valAxisMaxVal: 3.2,
    valGridLine: { color: "E3E8EC", size: 0.5 }, catGridLine: { style: "none" }, objectName: "graphique forme",
  });
  chiffre(s, 6.25, 1.12, 3.3, 0.95, "1 953 px/s", "vitesse moyenne de montée libre (oscillations ± 23 %)", C.accent1, "stat montée");
  chiffre(s, 6.25, 2.17, 3.3, 0.95, "≈ 1,9", "rapport d'axes moyen : ellipsoïde aplati qui oscille", C.accent1, "stat forme");
  chiffre(s, 6.25, 3.22, 3.3, 0.95, "2,8 %", "écart centre / barycentre (de la longueur de la bulle)", C.accent1, "stat centre");
  chiffre(s, 6.25, 4.27, 3.3, 0.85, "364 images", "suivies sans réglage (182 ms), de la buse à l'interface", C.accent2, "stat suivi");
  s.addNotes("Résultats pour une bulle suivie en détail, la numéro 7. Les vignettes montrent le contour en rouge et le barycentre en vert. La bulle grossit au bout du tube, puis reste collée au tube pendant environ 65 millisecondes en glissant le long de lui ; ce contact la ralentit. Une fois décollée, elle monte à environ 1 950 pixels par seconde, avec des oscillations de 23 %. Sa forme oscille aussi : elle est en moyenne deux fois plus large que haute. Le centre et le barycentre restent très proches, 3 % de la taille de la bulle. Tout cela est obtenu sur 364 images sans aucun réglage manuel.");

  // ---------------------------------------------------------------- 12. FORCES
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "3. Traitement des données" });
  s.addText("Forces : la traînée compense la poussée, et la viscosité de l'huile change de régime", { placeholder: "title" });
  // schéma forces
  carte(s, 0.45, 1.12, 2.7, 3.76, "cadre forces", "F4F8FB");
  s.addShape(pres.shapes.OVAL, { x: 1.15, y: 2.6, w: 1.3, h: 0.7, fill: { color: C.background1 }, line: { color: C.text2, width: 1.5 }, objectName: "bulle forces" });
  s.addShape(pres.shapes.LINE, { x: 1.8, y: 1.45, w: 0, h: 1.1, line: { color: C.accent1, width: 3, beginArrowType: "triangle" }, objectName: "flèche archimède" });
  s.addText("Archimède ρ_L V g", { x: 1.9, y: 1.4, w: 1.2, h: 0.5, fontSize: 10, bold: true, color: C.accent1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: 1.6, y: 3.35, w: 0, h: 1.0, line: { color: C.accent2, width: 3, endArrowType: "triangle" }, objectName: "flèche traînée" });
  s.addText("Traînée ½ ρ_L C_D S U²", { x: 0.55, y: 4.35, w: 1.6, h: 0.5, fontSize: 10, bold: true, color: C.accent2, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: 2.0, y: 3.35, w: 0, h: 0.35, line: { color: C.accent5, width: 2, endArrowType: "triangle" }, objectName: "flèche poids" });
  s.addText("Poids (≈ 0)", { x: 2.1, y: 3.5, w: 1.0, h: 0.3, fontSize: 9, color: C.accent5, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: 2.5, y: 2.95, w: 0.5, h: 0, line: { color: C.accent4, width: 2, endArrowType: "triangle" }, objectName: "flèche latérale" });
  s.addText("Latérale", { x: 2.35, y: 2.6, w: 0.75, h: 0.3, fontSize: 9, color: C.accent4, margin: 0, isTextBox: true });
  // tableau eau / huile
  const H = (t) => ({ text: t, options: { bold: true, color: HEX.lt1, fill: { color: HEX.dk2 } } });
  const rows = [
    [H(""), H("Eau"), H("Huile d'olive")],
    ["Vitesse mesurée*", "0,24 m/s", "0,19 m/s"],
    ["Reynolds (inertie / viscosité)", "≈ 2 300", "≈ 18"],
    ["Eötvös (gravité / tension de surface)", "≈ 12", "≈ 21"],
    ["Modèle de Tomiyama", "0,25 m/s", "0,21 m/s"],
    ["Loi de Stokes (Re ≪ 1)", "hors domaine", { text: "0,69 m/s : faux", options: { color: HEX.accent2, bold: true } }],
  ];
  s.addTable(rows, { x: 3.35, y: 1.12, w: 6.2, colW: [2.9, 1.5, 1.8], fontSize: 11, color: HEX.dk1, fontFace: "Calibri", border: { type: "solid", color: "D5DEE6", pt: 0.5 }, rowH: 0.34, fill: { color: HEX.lt1 }, objectName: "tableau eau huile" });
  carte(s, 3.35, 3.33, 3.0, 1.55, "carte bilan");
  s.addText([
    { text: "Bilan dans l'eau (bulle n° 7)", options: { bold: true, color: C.accent1, breakLine: true } },
    { text: "Archimède ≈ 4,2 mN, traînée déduite ≈ 4,1 mN : à vitesse constante, les forces s'équilibrent (écart 3 %)." },
  ], { x: 3.47, y: 3.4, w: 2.78, h: 1.55, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  carte(s, 6.55, 3.33, 3.0, 1.55, "carte viscosité", "FFF4E8");
  s.addText([
    { text: "Attention à la viscosité", options: { bold: true, color: C.accent2, breakLine: true } },
    { text: "L'huile est 80 × plus visqueuse, mais Re ≈ 18 ≫ 1 : la loi de Stokes surestime la vitesse d'un facteur 3,7. Il faut une loi valable aux Reynolds intermédiaires." },
  ], { x: 6.67, y: 3.4, w: 2.78, h: 1.55, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  legende(s, "* Échelle estimée (0,124 mm/px ± 20 %) en calant la vitesse dans l'eau sur le modèle : l'accord dans l'eau n'est donc pas encore une validation. Le rapport eau / huile (1,37 mesuré, 1,18 prédit) ne dépend pas de l'échelle.", 0.45, 4.93, 9.1, 0.34, { fontSize: 9 });
  s.addNotes("Les forces. Sur la bulle s'exercent la poussée d'Archimède vers le haut, la traînée du liquide vers le bas, un poids négligeable, et une petite force latérale liée au tube. Quand la vitesse est constante, la traînée compense la poussée : c'est ce que nous retrouvons, à 3 % près. Le tableau compare l'eau et l'huile. Attention à la viscosité, comme nous l'avait signalé l'encadrant : l'huile d'olive est 80 fois plus visqueuse que l'eau, mais le nombre de Reynolds reste d'environ 18, bien plus grand que 1. La loi de Stokes, valable seulement pour Reynolds très petit, prédirait 0,69 mètre par seconde, près de quatre fois trop. Le modèle de Tomiyama, lui, donne le bon ordre de grandeur. Une précaution d'honnêteté : l'échelle en millimètres par pixel n'est pas encore mesurée ; nous l'avons estimée à partir de la vitesse dans l'eau. Le seul résultat totalement indépendant de l'échelle est le rapport des vitesses eau / huile : 1,37 mesuré contre 1,18 prédit.");

  // ---------------------------------------------------------------- 13. LIMITES
  pres.addSection({ title: "4. Étapes suivantes" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "4. Étapes suivantes" });
  s.addText("Ce qui nous empêche encore de conclure, et comment le corriger", { placeholder: "title" });
  const lim = [
    [ICO.regle, "Échelle inconnue (mm par pixel)", "Photographier une règle dans le liquide ; à défaut : bouteille ≈ 625 px, tube ≈ 30 px à mesurer."],
    [ICO.goutte, "Paroi ronde : image étirée horizontalement", "Cuve à faces planes (cube en plexiglas) ou facteur de correction mesuré."],
    [ICO.flacon, "Bulle collée au tube pendant 65 ms", "Buse verticale, loin des parois, pour une montée vraiment libre."],
    [ICO.camera, "Huile sombre : bulle mal détectée", "Éclairage arrière puissant (ombroscopie) pour des contours nets."],
    [ICO.calque, "Un seul débit, un seul film", "Filmer 3 pressions d'air pour tester les lois de détachement."],
    [ICO.engrenage, "Essaim du TP 2 trop dense", "Débit plus faible : des bulles distinctes, donc une statistique."],
  ];
  lim.forEach(([ic, p, r], i) => {
    const col = i % 2, row = Math.floor(i / 2);
    const x = 0.45 + col * 4.6, y = 1.15 + row * 1.32, w = 4.45;
    carte(s, x, y, w, 1.2, "limite " + (i + 1));
    s.addShape(pres.shapes.OVAL, { x: x + 0.15, y: y + 0.3, w: 0.55, h: 0.55, fill: { color: C.accent2 }, line: { color: C.accent2 }, objectName: "rond limite " + i });
    s.addImage({ data: ic, x: x + 0.29, y: y + 0.44, w: 0.27, h: 0.27, objectName: "icône limite " + i });
    s.addText([{ text: p, options: { bold: true, color: C.text2, breakLine: true } }, { text: "→ " + r }], { x: x + 0.85, y: y + 0.08, w: w - 0.95, h: 1.05, fontSize: 11, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  });
  s.addNotes("Soyons clairs sur nos limites. La plus importante : l'échelle. Tant qu'on ne sait pas combien de millimètres vaut un pixel, les vitesses et les forces en unités physiques restent des estimations ; il suffit de photographier une règle dans le liquide. Deuxième limite : la bouteille ronde agit comme une loupe et étire l'image horizontalement ; une cuve à faces planes règle le problème. Troisième : la bulle reste collée au tube, ce qui fausse le début de la montée. Quatrième : dans l'huile, la bulle est mal éclairée. Enfin, nous n'avons qu'un seul débit d'air et l'essaim du TP 2 est trop dense pour des statistiques. Chacune de ces limites a une solution simple pour les prochaines séances.");

  // ---------------------------------------------------------------- 14. FEUILLE DE ROUTE
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "4. Étapes suivantes" });
  s.addText("Étapes suivantes : un objectif chiffré pour le comité du 2 février", { placeholder: "title" });
  carte(s, 0.45, 1.12, 9.1, 1.05, "objectif", C.accent1);
  s.addImage({ data: ICO.cible, x: 0.65, y: 1.35, w: 0.6, h: 0.6, objectName: "icône cible" });
  s.addText([
    { text: "Objectif : ", options: { bold: true } },
    { text: "sur au moins 20 bulles, 3 débits d'air, dans l'eau et dans l'huile, mesurer taille au détachement, fréquence, vitesse et coefficient de traînée à ± 10 %, et les comparer aux lois de Tate (détachement) et de Tomiyama (montée)." },
  ], { x: 1.45, y: 1.17, w: 7.95, h: 0.95, fontSize: 13, color: C.background1, margin: 0, valign: "middle", isTextBox: true });
  const jal = [
    ["15 déc.", "Jalon 1", "Programme automatique, premiers résultats TP 2 et TP 3"],
    ["Janv.", "Étalonner, filmer", "Règle dans la cuve, cuve plane, 3 pressions d'air, éclairage arrière"],
    ["TP 4", "Colorant", "Vitesse du liquide autour et derrière la bulle (flot optique, outil prêt)"],
    ["2 févr.", "Jalon 2", "Statistiques en m/s et en newtons ; objectif revu à la hausse ou à la baisse"],
    ["Févr. – mars", "Approfondir", "Forces latérales, traversée de l'interface, lien avec le film du TP 1"],
    ["18 / 25 mars", "Rapport, soutenance", "Rapport final (18 mars 23h59), soutenance (25 mars)"],
  ];
  s.addShape(pres.shapes.LINE, { x: 0.75, y: 2.78, w: 8.6, h: 0, line: { color: C.accent5, width: 1.5 }, objectName: "frise" });
  jal.forEach(([d, t, x_], i) => {
    const x = 0.45 + i * 1.53;
    s.addShape(pres.shapes.OVAL, { x: x + 0.18, y: 2.63, w: 0.3, h: 0.3, fill: { color: i === 0 ? C.accent4 : i === 3 ? C.accent2 : C.accent1 }, line: { color: C.background1, width: 2 }, objectName: "jalon " + i });
    s.addText(d, { x, y: 2.3, w: 1.45, h: 0.3, fontSize: 11, bold: true, color: C.accent5, margin: 0, isTextBox: true });
    s.addText([{ text: t, options: { bold: true, color: i === 3 ? C.accent2 : C.text2, breakLine: true } }, { text: x_ }], { x, y: 3.08, w: 1.43, h: 1.95, fontSize: 11, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  });
  s.addNotes("Nos prochaines étapes, avec un objectif clair pour le comité du 2 février : sur au moins 20 bulles, pour trois débits d'air, dans l'eau et dans l'huile, mesurer la taille au détachement, la fréquence, la vitesse et le coefficient de traînée à 10 % près, puis les comparer aux lois classiques : la loi de Tate pour le détachement, celle de Tomiyama pour la montée. En janvier, nous étalonnerons l'image et referons des films dans de meilleures conditions. Le TP 4, avec un colorant, nous donnera la vitesse du liquide autour de la bulle ; l'outil d'analyse est déjà écrit. Cet objectif pourra être revu au comité de février. Ensuite viendront les forces latérales, la traversée de l'interface et le lien avec le film liquide du TP 1, jusqu'au rapport du 18 mars.");

  // ---------------------------------------------------------------- 15. CONCLUSION
  s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: "4. Étapes suivantes" });
  s.addText("À retenir", { placeholder: "title" });
  const cc = [
    ["Les TP ont fixé le protocole", "3 000 images/s, bulles distinctes, éclairage, deux liquides : chaque séance a corrigé la précédente."],
    ["Un programme automatique et validé", "Catalogue de toutes les bulles, contour précis sans réglage, vitesse 5 × moins bruitée."],
    ["Des premiers résultats physiques", "Détachement régulier à 13 Hz ; montée à vitesse presque constante ; 1,4 × plus lente dans l'huile."],
    ["Une priorité : l'échelle", "Une règle dans la cuve transformera nos pixels en m/s et en newtons, sur 20 bulles et plus."],
  ];
  cc.forEach(([t, d], i) => {
    const y = 1.15 + i * 1.0;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.45, y, w: 9.1, h: 0.86, fill: { color: C.accent1 }, line: { color: C.accent1 }, rectRadius: 0.06, objectName: "conclusion " + (i + 1) });
    s.addShape(pres.shapes.OVAL, { x: 0.65, y: y + 0.21, w: 0.44, h: 0.44, fill: { color: C.background1 }, line: { color: C.background1 }, objectName: "num conclusion " + i });
    s.addText(String(i + 1), { x: 0.65, y: y + 0.21, w: 0.44, h: 0.44, fontSize: 14, bold: true, color: C.text2, align: "center", valign: "middle", margin: 0, isTextBox: true });
    s.addText([{ text: t, options: { bold: true, fontSize: 14, breakLine: true } }, { text: d, options: { fontSize: 12 } }], { x: 1.3, y: y + 0.05, w: 8.1, h: 0.76, color: C.background1, margin: 0, valign: "middle", isTextBox: true });
  });
  s.addNotes("Pour conclure, quatre points. Un : nos quatre séances de TP nous ont permis de fixer un protocole fiable. Deux : nous disposons d'un programme automatique et validé, qui trouve et suit toutes les bulles d'un film avec une bonne précision. Trois : nous avons déjà des résultats physiques sur le détachement et la montée, dans l'eau et dans l'huile. Quatre : notre priorité immédiate est l'étalonnage, qui permettra de passer aux unités physiques et à une vraie statistique. Merci, nous sommes prêts pour vos questions.");

  // ---------------------------------------------------------------- ANNEXES
  pres.addSection({ title: "Annexes" });
  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  s.addText("Annexe A · Validation sur le film du TP 2 : le suivi automatique retrouve le suivi manuel", { placeholder: "title" });
  [["ctl2_40.png", "image 40 · sur la pierre"], ["ctl2_200.png", "image 200 · sombre sur clair"], ["ctl2_350.png", "image 350 · sous la mousse"]].forEach(([img, t], i) => {
    s.addImage({ path: A(img), x: 0.45 + i * 1.62, y: 1.12, w: 1.52, h: 1.52, objectName: "tp2 " + i, altText: "Contour automatique TP 2, " + t });
    s.addText(t, { x: 0.45 + i * 1.62, y: 2.67, w: 1.52, h: 0.25, fontSize: 10, color: C.accent5, margin: 0, isTextBox: true });
  });
  s.addChart(pres.charts.LINE, [{ name: "Écart entre suivi automatique et suivi manuel (px)", labels: cmp.img.map(String), values: cmp.ecart }], {
    x: 0.45, y: 3.0, w: 4.8, h: 2.05, chartColors: [HEX.accent1], lineSize: 1.5, lineDataSymbol: "none",
    showTitle: true, title: "Écart entre barycentres automatique et manuel (px) selon l'image", titleFontSize: 10, titleColor: HEX.dk1, titleFontFace: "+mn-lt",
    showLegend: false, catAxisLabelFontSize: 8, catAxisLabelColor: HEX.accent5, catAxisLabelFontFace: "+mn-lt", catAxisLabelFrequency: 10,
    valAxisLabelFontSize: 8, valAxisLabelColor: HEX.accent5, valAxisLabelFontFace: "+mn-lt", valAxisMinVal: 0,
    valGridLine: { color: "E3E8EC", size: 0.5 }, catGridLine: { style: "none" }, objectName: "graphique écart",
  });
  chiffre(s, 5.5, 1.12, 4.05, 0.95, "1,3 – 1,5 px", "écart moyen des barycentres, images 90 à 240 (bulle de ≈ 90 px)", C.accent1, "A écart");
  chiffre(s, 5.5, 2.17, 4.05, 0.95, "1 → 376", "images suivies (contre 90 → 392 à la main) : la naissance sur la pierre est incluse", C.accent1, "A images");
  chiffre(s, 5.5, 3.22, 4.05, 0.95, "0 réglage", "les anciens paramètres manuels REINIT et PHASE3 sont remplacés par un critère automatique", C.accent1, "A réglage");
  chiffre(s, 5.5, 4.27, 4.05, 0.8, "≈ 3 px", "écart au-delà de l'image 240 ; décrochage sous la mousse (arrêt à 376)", C.accent2, "A limite");
  s.addNotes("Annexe pour les questions. Sur le film du TP 2, nous avons comparé le nouveau suivi automatique à l'ancien suivi, réglé à la main en novembre. L'écart entre les barycentres est de 1,3 à 1,5 pixel en moyenne jusqu'à l'image 240, pour une bulle d'environ 90 pixels, puis d'environ 3 pixels. Le nouveau suivi remonte même jusqu'à la naissance de la bulle sur la pierre poreuse, et il s'arrête proprement en arrivant sous la mousse.");

  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  s.addText("Annexe B · Les équations utilisées par le programme", { placeholder: "title" });
  const eq = [
    ["Bilan vertical", "(ρ_air + C_A ρ_L) V a = ρ_L V g − ρ_air V g − F_traînée    (C_A = 0,5 : masse ajoutée)"],
    ["Volume", "V = π/6 · a² · b (ellipsoïde aplati, a = grand axe, b = petit axe) ; d_eq = (6V/π)^(1/3)"],
    ["Nombres sans dimension", "Re = ρ_L U d / μ    Eo = Δρ g d² / σ    We = ρ_L U² d / σ    Mo = g μ⁴ Δρ / (ρ_L² σ³)"],
    ["Traînée (Tomiyama, 1998)", "C_D = max( 24/Re · (1 + 0,15 Re^0,687) ; 8/3 · Eo / (Eo + 4) )   (liquide contaminé)"],
    ["Vitesse terminale", "Stokes U = Δρ g d² / (18 μ) si Re ≪ 1 ; Mendelson U = √(2σ / (ρ d) + g d / 2)"],
    ["Détachement (Tate)", "Volume au détachement V ≈ π D σ / (Δρ g) (D : diamètre de la buse) ; débit Q = V × f"],
  ];
  eq.forEach(([t, e], i) => {
    const y = 1.12 + i * 0.66;
    carte(s, 0.45, y, 9.1, 0.56, "équation " + i, i % 2 ? C.background1 : C.background2);
    s.addText(t, { x: 0.6, y, w: 2.3, h: 0.56, fontSize: 12, bold: true, color: C.text2, margin: 0, valign: "middle", isTextBox: true });
    s.addText(e, { x: 2.95, y, w: 6.5, h: 0.56, fontSize: 12, color: C.text1, margin: 0, valign: "middle", isTextBox: true });
  });
  s.addNotes("Annexe pour les questions : les équations utilisées. Le bilan des forces vertical, avec la masse ajoutée de liquide entraîné ; le volume estimé par un ellipsoïde aplati ; les nombres sans dimension ; la loi de traînée de Tomiyama ; les vitesses terminales de Stokes et de Mendelson ; et la loi de Tate pour le volume au détachement.");

  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  s.addText("Annexe C · Propriétés des fluides à 20 °C (valeurs de littérature, à vérifier)", { placeholder: "title" });
  s.addTable([
    [H("Fluide"), H("Masse volumique (kg/m³)"), H("Viscosité (mPa·s)"), H("Tension de surface (mN/m)")],
    ["Eau", "998", "1,0", "72"],
    ["Huile d'olive", "≈ 912", "≈ 80 (65 à 25 °C, 40 à 40 °C)", "≈ 32 (≈ 18 avec l'eau)"],
    ["Eau / glycérine 50 %", "≈ 1 130", "≈ 6", "≈ 68"],
    ["Air", "1,2", "0,018", "–"],
  ], { x: 0.45, y: 1.15, w: 9.1, colW: [2.3, 2.1, 2.6, 2.1], fontSize: 12, color: HEX.dk1, fontFace: "Calibri", border: { type: "solid", color: "D5DEE6", pt: 0.5 }, rowH: 0.42, objectName: "tableau fluides" });
  carte(s, 0.45, 3.45, 9.1, 1.55, "carte viscosité annexe", "FFF4E8");
  s.addText([
    { text: "Pourquoi la viscosité de l'huile demande de l'attention", options: { bold: true, color: C.accent2, breakLine: true } },
    { text: "Elle varie fortement avec la température (≈ −2 à −3 % par degré) et selon l'huile (jusqu'à 50 % selon les impuretés, Vallesquino-Laguna et al., 2023). Il faut noter la température pendant le TP et, idéalement, mesurer la viscosité de notre huile (chute d'une bille)." },
  ], { x: 0.6, y: 3.52, w: 8.8, h: 1.42, fontSize: 12, color: C.text1, margin: 0, valign: "top", isTextBox: true });
  s.addNotes("Annexe : les propriétés des fluides utilisées. La viscosité de l'huile d'olive est environ 80 fois celle de l'eau à 20 degrés, mais elle baisse vite quand la température monte et varie d'une huile à l'autre. Nous proposons de relever la température pendant les TP et de mesurer la viscosité de notre huile, par exemple par chute d'une bille.");

  s = pres.addSlide({ masterName: "CONTENU", sectionTitle: "Annexes" });
  s.addText("Annexe D · Sources", { placeholder: "title" });
  const src = [
    "Clift R., Grace J. R., Weber M. E. (1978). Bubbles, Drops and Particles. Academic Press.",
    "Tomiyama A. et al. (1998). Drag coefficients of single bubbles under normal and micro gravity conditions. JSME Int. J. B 41(2), 472-479.",
    "Mendelson H. D. (1967). The prediction of bubble terminal velocities from wave theory. AIChE J. 13, 250-253.",
    "Kemiha M. et al. (2007). Passage of a gas bubble through a liquid-liquid interface. Ind. Eng. Chem. Res. 46, 6099-6104.",
    "Dietrich N. et al. (2008). Passage of a bubble through a liquid-liquid interface. AIChE Journal 54.",
    "Iyer M. et al. (2021, 2022, 2023). Films liquides sur plaques perforées, flot optique. AIChE J. ; Chem. Eng. Res. Des. 194. Fiche « Dispositif d'étude des films liquides », LGPM CentraleSupélec (HCERES 2024).",
    "« Bubble trouble in electric vehicle fluids », Tribology & Lubrication Technology (STLE), juillet 2024 : stle.org/files/TLTArchives/2024/07_July/Feature.aspx",
    "Lubricants 13(2), article 53 (MDPI, 2025), aération des fluides de transmission électrique : mdpi.com/2075-4442/13/2/53",
    "O'Meara M. et al. (2017). Density, viscosity, and surface tension of five vegetable oils at elevated temperatures. Int. J. Food Prop.",
  ];
  s.addText(src.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < src.length - 1 } })), { x: 0.45, y: 1.1, w: 9.1, h: 4.0, fontSize: 11, color: C.text1, margin: 0, valign: "top", paraSpaceAfter: 4, isTextBox: true });
  s.addNotes("Les sources principales : les ouvrages et articles de référence sur la physique des bulles, deux articles sur le passage d'une bulle à travers une interface entre deux liquides, les travaux du laboratoire LGPM sur les films liquides, et deux sources sur l'aération des huiles dans les véhicules électriques.");

  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("écrit :", OUT);
})();
