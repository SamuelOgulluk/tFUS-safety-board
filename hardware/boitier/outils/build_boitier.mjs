// Boitier RF Safety Board : generation parametrique (Manifold) des pieces imprimables en PLA.
// Usage : node build_boitier.mjs <pcb.json> <dossier_sortie>
// Repere : coordonnees de la carte KiCad (x vers l'est, y vers le sud), z = 0 sous le plancher du boitier.
import Module from 'manifold-3d';
import fs from 'fs';
import path from 'path';

const wasm = await Module(); wasm.setup();
const { Manifold, CrossSection } = wasm;
const pcb = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const OUT = process.argv[3]; fs.mkdirSync(OUT, { recursive: true });
const TXT = JSON.parse(fs.readFileSync(path.join(path.dirname(process.argv[2]), 'textes.json'), 'utf8'));
const ENGR = 0.6;   // profondeur de gravure (mm)
const HOLE = 22.7, BODY = 50.2, HALF = 15.0;   // boutons IDEC HW : trou, profondeur sous le panneau, demi-largeur supposee du corps
const LED_HOLE = 8.0, LED_PIPE = 7.7;   // trous de voyant carres de 8,0 mm ; conduits carres de 7,7 mm d'une barre PETG transparente unique (serrage par nervures)

// ------------------------------------------------------------------ parametres
const P = {
  bay: 58.0, bayX1: 250.0, wall: 3.6, floor: 4.0, standoff: 8.0, pcbT: 1.6, headroom: 46.0, lidT: 4.5, feet: 4.0,
  gapEdge: 15.0, gapEast: 45.0, gapNorth: 15.8, gapSouth: 15.0,        // jeu carte-paroi : 15 mm ouest/est, 15,8 mm nord (canons des BNC Amphenol qui depassent de 20 mm) ; sud : bande de 45 mm (boutons vertical d'arret d'urgence et marche sur le couvercle), boitier rectangulaire
  seamX: 145.0, floorLap: 10.0, lidLap: 4.0,
  bncTop: 16.0,                         // hauteur du BNC 031-5539 au-dessus de la carte : A VERIFIER sur le plan Amphenol
  bncAxisZ: 7.1, bncTipOut: 16.0,       // BNC horizontaux Amphenol B6252HB-NPP3G-50 : axe a 7,1 mm au-dessus de la carte, canon a 33,5 mm de la broche d'ame (modele 3D KiCad ; hauteur totale 19,4 mm), depasse de 15 mm (nord) / 16 mm (ouest) du bord
  smaAxisZ: 0.4,                        // axe des SMA au-dessus de la face superieure de la carte (modele 3D)
  insertD: 4.0, insertDepth: 8.0,       // insert a chaud M3
  seg: 48,
};
const zPcbBot = P.floor + P.standoff, zPcbTop = zPcbBot + P.pcbT, zLidU = zPcbTop + P.headroom, zTop = zLidU + P.lidT;
const B = pcb.board;
const y1main = B.y1main, tab = B.tab;
const xW = B.x0 - P.gapEdge, xE = B.x1 + P.gapEast, yN = B.y0 - P.gapNorth, yS = y1main + P.gapSouth;
const comp = Object.fromEntries(pcb.comps.map(c => [c.ref, c]));
const BOARD_POSTS = ['H4', 'H5', 'H6', 'H7', 'H8', 'H9', 'H10', 'H11', 'H12', 'H13'].filter(r => comp[r]);   // trous M3 de la carte : un plot a insert chaud sous chacun
const log = []; const L = s => { console.log(s); log.push(s); };

// ------------------------------------------------------------------ outils
const box = (x0, y0, z0, x1, y1, z1) => Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0]);
const cyl = (x, y, z0, z1, d) => Manifold.cylinder(z1 - z0, d / 2, d / 2, P.seg).translate([x, y, z0]);
const cylX = (xa, xb, y, z, d) => Manifold.cylinder(xb - xa, d / 2, d / 2, P.seg).rotate([0, 90, 0]).translate([xa, y, z]);
const cylY = (ya, yb, x, z, d) => Manifold.cylinder(yb - ya, d / 2, d / 2, P.seg).rotate([90, 0, 0]).translate([x, yb, z]);
const union = a => Manifold.union(a);
// fentes (trou allonge en hauteur : tolerance sur la hauteur d'axe des embases) : largeur w, hauteur h, centre (x, z)
function slotY(ya, yb, x, z, w, h) { const d = (h - w) / 2; return union([cylY(ya, yb, x, z - d, w), cylY(ya, yb, x, z + d, w), box(x - w / 2, ya, z - d, x + w / 2, yb, z + d)]); }
function slotX(xa, xb, y, z, w, h) { const d = (h - w) / 2; return union([cylX(xa, xb, y, z - d, w), cylX(xa, xb, y, z + d, w), box(xa, y - w / 2, z - d, xb, y + w / 2, z + d)]); }
const hexNut = (x, y, z0, z1, af = 5.7) => Manifold.cylinder(z1 - z0, af / Math.sqrt(3), af / Math.sqrt(3), 6).translate([x, y, z0]);
function slotZ(cx, cy, w, l, z0, z1) { return box(cx - w / 2, cy - l / 2, z0, cx + w / 2, cy + l / 2, z1); }


// ------------------------------------------------------------------ inscriptions gravees
function textCS(key) { const g = TXT[key]; return new CrossSection(g.polys, 'EvenOdd').translate([-(g.x0 + g.x1) / 2, -(g.y0 + g.y1) / 2]); }
// dessus du couvercle : lecture depuis le dessus, nord en haut
function engraveTop(key, cx, cy) { return Manifold.extrude(textCS(key).mirror([0, 1]), ENGR + 0.2).translate([cx, cy, zTop - ENGR]); }
// parois : texte lisible depuis l'exterieur ; (u droite, v haut) -> axes de la carte
function engraveWall(side, key, c, zc) {
  const m = Manifold.extrude(textCS(key), ENGR + 0.2);
  if (side === 'S') return m.rotate([90, 0, 0]).translate([c, yF + P.wall + 0.2, zc]);
  if (side === 'N') return m.rotate([90, 0, 0]).rotate([0, 0, 180]).translate([c, yN - P.wall - 0.2, zc]);
  if (side === 'W') return m.rotate([90, 0, 0]).rotate([0, 0, 90]).translate([xW - P.wall - 0.2, c, zc]);
  return m.rotate([90, 0, 0]).rotate([0, 0, 270]).translate([xE + P.wall + 0.2, c, zc]);
}

// ------------------------------------------------------------------ contour du boitier
const bncN = ['J6', 'J7', 'J21', 'J22', 'J23'].map(r => comp[r]);   // BNC horizontaux, paroi nord (J21 et J23 y ont ete deplaces le 23/11)
const bncW = comp.J24;
const pockets = [];   // plus de poche : J25 est maintenant sur le bord est (le SMA reste dans le jeu de 15 mm)
const mainIn = [xW, yN, xE, yS];
const yF = yS;                                      // paroi avant (plus de soute en saillie : boitier rectangulaire)
const expand = (r, d) => [r[0] - d, r[1] - d, r[2] + d, r[3] + d];
function footprintSolid(rects, z0, z1) { return union(rects.map(r => box(r[0], r[1], z0, r[2], r[3], z1))); }
const innerRects = [mainIn, ...pockets.map(p => p.r)];
const outerRects = innerRects.map(r => expand(r, P.wall));
// les extremites des poches doivent rester accrochees : on prolonge les rectangles de poche dans le principal
const outerFoot = (z0, z1) => footprintSolid(outerRects, z0, z1);
const innerFoot = (z0, z1) => footprintSolid(innerRects, z0, z1);

// ------------------------------------------------------------------ pattes de fixation du couvercle (exterieures)
const lugs = [];
const yNo = yN - P.wall, ySo = yF + P.wall, xWo = xW - P.wall, xEo = xE + P.wall;
function lugPos(l) {
  if (l.side === 'N') return { cx: l.x, cy: yNo - 6.0, box: [l.x - 8, yNo - 11, l.x + 8, yNo + 0.5] };
  if (l.side === 'S') return { cx: l.x, cy: ySo + 6.0, box: [l.x - 8, ySo - 0.5, l.x + 8, ySo + 11] };
  if (l.side === 'W') return { cx: xWo - 6.0, cy: l.y, box: [xWo - 11, l.y - 8, xWo + 0.5, l.y + 8] };
  return { cx: xEo + 6.0, cy: l.y, box: [xEo - 0.5, l.y - 8, xEo + 11, l.y + 8] };
}

// ------------------------------------------------------------------ elements de face avant (paroi sud) : placement sans collision
const wallY = yF;                                  // face interieure de la paroi avant (soute)
const zc = 20.0;                                   // hauteur commune des axes de la face avant (au-dessus des composants bas)
const items = [];   // plus d'organe en face avant : M8, jack et SMA sont sur la carte (bord sud), les boutons sont sur le couvercle
function collides(x, it) {
  if (tab && (x + it.w / 2 > tab.x0 - 0.5 && x - it.w / 2 < tab.x1 + 0.5) && (wallY - it.depth < tab.y1 + 0.5) && (zc - it.hz / 2 < zPcbTop + 0.5)) return 'languette';
  const bx0 = x - it.w / 2, bx1 = x + it.w / 2, by0 = wallY - it.depth, by1 = wallY;
  const bz0 = zc - it.hz / 2, bz1 = zc + it.hz / 2;
  for (const c of pcb.comps) {
    if (c.h < 0.01) continue;
    const cz0 = zPcbTop, cz1 = zPcbTop + c.h;
    if (bz1 <= cz0 || bz0 >= cz1) continue;
    if (bx1 > c.x0 - 0.5 && bx0 < c.x1 + 0.5 && by1 > c.y0 - 0.5 && by0 < c.y1 + 0.5) return c.ref;
  }
  return null;
}
let rightEdge = 30;
const placed = [];
for (const it of items) {
  let x = rightEdge + it.w / 2, hit;
  for (; x < xE - 40; x += 0.5) {
    if (Math.abs(x - P.seamX) < it.w / 2 + 3) continue;     // pas de percage sur le joint des demi-boitiers
    hit = collides(x, it);
    if (!hit) break;
  }
  it.x = x; placed.push(it);
  rightEdge = x + it.w / 2 + (it.id.startsWith('led') ? 1.0 : 4.0);
  L(`face avant : ${it.id} a x=${x.toFixed(1)}  (${it.label})`);
}
// controle du recouvrement entre organes
for (let i = 1; i < placed.length; i++) {
  const a = placed[i - 1], b = placed[i];
  if (b.x - a.x < (a.w + b.w) / 2 + 0.99) L(`ATTENTION recouvrement ${a.id}/${b.id}`);
}

// plus aucune oreille exterieure : les vis du couvercle vont dans des plots a l'interieur du boitier (le vide est assume)
const inPosts = [];
// 4 vis de couvercle SEULEMENT (2 par moitie de couvercle) ; les autres plots sont de simples appuis sous le couvercle (sans insert ni trou de vis)
const SCREWS = [[40, yN + 6], [30, yS - 6], [277.5, yN + 6], [175, yS - 6]];
const RESTS = [[156, yN + 6], [xW + 6, 100], [xW + 6, yS - 6], [235, yS - 6], [222, yS - 6]];   // plus d'appui dans la bande est : les boutons IDEC y descendent jusqu'a 50 mm sous le couvercle
for (const [x, y] of SCREWS) inPosts.push({ cx: x, cy: y, screw: true });
for (const [x, y] of RESTS) inPosts.push({ cx: x, cy: y, screw: false });
for (const p of inPosts) for (const c of pcb.comps) {
  if (c.h < 0.01) continue;
  const dx = Math.max(c.x0 - p.cx, 0, p.cx - c.x1), dy = Math.max(c.y0 - p.cy, 0, p.cy - c.y1);
  if (Math.hypot(dx, dy) < 6.5) L(`ATTENTION plot de couvercle (${p.cx.toFixed(0)}, ${p.cy.toFixed(0)}) trop pres de ${c.ref}`);
}
L('vis de couvercle : ' + inPosts.filter(p => p.screw).length + ' (4 seulement) ; appuis de couvercle sans vis : ' + inPosts.filter(p => !p.screw).length);
const modPosts = [];   // plus de module LED : les voyants sont sur la carte (languette)
// ------------------------------------------------------------------ BASE
function makeBase() {
  let base = outerFoot(0, zLidU).subtract(innerFoot(P.floor, zLidU + 1));
  const add = [];
  // pattes exterieures
  for (const l of lugs) {
    const p = lugPos(l);
    add.push(box(p.box[0], p.box[1], 0, p.box[2], p.box[3], zLidU));
  }
  // plots de carte aux trous de fixation H4..H7
  const posts = BOARD_POSTS.map(r => comp[r]);
  for (const c of posts) add.push(cyl(c.x, c.y, P.floor - 0.1, zPcbBot, 9.0));
  // portees de bord (gauche/droite/haut/bas) sous la carte, la ou le bord est libre de cuivre
  const ledges = [
    { side: 'N', c: 70 }, { side: 'N', c: 110 }, { side: 'S', c: 70 }, { side: 'S', c: 110 },
    { side: 'W', c: 85 }, { side: 'W', c: 115 }, { side: 'E', c: 45 }, { side: 'E', c: 115 },
  ];
  for (const e of ledges) {
    const over = 1.0, len = 8;
    if (e.side === 'N') add.push(box(e.c - len / 2, yN - 0.1, P.floor - 0.1, e.c + len / 2, B.y0 + over, zPcbBot));
    if (e.side === 'S') add.push(box(e.c - len / 2, y1main - over, P.floor - 0.1, e.c + len / 2, y1main + 3.0, zPcbBot));
    if (e.side === 'W') add.push(box(xW - 0.1, e.c - len / 2, P.floor - 0.1, B.x0 + over, e.c + len / 2, zPcbBot));
    if (e.side === 'E') add.push(box(B.x1 - over, e.c - len / 2, P.floor - 0.1, B.x1 + 3.0, e.c + len / 2, zPcbBot));   // portee courte : la bande est reste libre pour les boutons
  }
  // plots du module LED (carte perforee 50 x 28 mm, entraxe 44 x 22 mm), dans la soute
  for (const [x, y] of modPosts) add.push(cyl(x, y, P.floor - 0.1, P.floor + 6.0, 7.0));
  if (tab) for (const [x, y] of [[tab.x0 + 3.5, tab.y1 - 4], [tab.x1 - 3.0, tab.y0 + 6]]) add.push(cyl(x, y, P.floor - 0.1, zPcbBot, 8.0));
  for (const p of inPosts) add.push(cyl(p.cx, p.cy, P.floor - 0.1, zLidU, 10.0));
  // nervures de plancher (3 mm x 4 mm), sous la carte : 3 mm de jeu sous la face inferieure de la carte
  for (const y of [45, 75, 110]) add.push(box(xW, y - 1.5, P.floor - 0.1, xE, y + 1.5, P.floor + 4));
  for (const x of [60, 100, 190, 230]) add.push(box(x - 1.5, yN, P.floor - 0.1, x + 1.5, yS, P.floor + 4));
  for (const x of [60, 120, 180, 225]) add.push(box(x - 1.5, y1main + 3, P.floor - 0.1, x + 1.5, yS, P.floor + 5));
  // pieds
  const feet = [[40, 40], [40, 120], [250, 40], [250, 120], [105, 80], [190, 80], [60, yS - 12], [225, yS - 12]];
  base = union([base, ...add]);
  const footSolids = feet.map(([x, y]) => cyl(x, y, -P.feet, 0.2, 14));
  base = union([base, ...footSolids]);
  // trous : inserts des pattes et des plots
  const holes = [];
  for (const l of lugs) { const p = lugPos(l); holes.push(cyl(p.cx, p.cy, zLidU - P.insertDepth, zLidU + 0.5, P.insertD)); }
  for (const c of posts) holes.push(cyl(c.x, c.y, zPcbBot - P.insertDepth, zPcbBot + 0.5, P.insertD));
  for (const p of inPosts.filter(q => q.screw)) holes.push(cyl(p.cx, p.cy, zLidU - P.insertDepth, zLidU + 0.5, P.insertD));
  for (const [x, y] of modPosts) holes.push(cyl(x, y, P.floor + 6.0 - 5.5, P.floor + 6.5, 2.6));
  // events de plancher (dans les zones sans plots)
  for (const x of [114, 120, 126, 132]) holes.push(slotZ(x, 107, 3, 26, -0.5, P.floor + 0.5));
  for (const x of [156, 162, 168]) holes.push(slotZ(x, 107, 3, 26, -0.5, P.floor + 0.5));
  for (let x = 210; x <= 258; x += 6) holes.push(slotZ(x, 82, 3, 14, -0.5, P.floor + 0.5));
  // percages de face avant (paroi sud)
  for (const it of placed) {
    if (it.kind === 'round') holes.push(cylY(wallY - 0.5, wallY + P.wall + 0.5, it.x, zc, it.d));
    else {
      holes.push(box(it.x - it.w / 2, wallY - 0.5, zc - it.h / 2, it.x + it.w / 2, wallY + P.wall + 0.5, zc + it.h / 2));
      for (const h of it.holes || []) holes.push(cylY(wallY - 0.5, wallY + P.wall + 0.5, it.x + h.dx, zc, h.d));
    }
  }
  // SMA : paroi ouest (J1, J2) et paroi sud (J25), trous O11 a l'axe de l'embase
  const zSma = zPcbTop + P.smaAxisZ;
  holes.push(slotX(xW - P.wall - 0.5, xW + 0.5, comp.J1.y, zSma, 11.5, 14));
  holes.push(slotX(xW - P.wall - 0.5, xW + 0.5, comp.J2.y, zSma, 11.5, 14));
  // paroi sud : M8 J27/J28 (O8,3), jack J29 (O11), SMA J25 (O11) ; hauteurs d'axe supposees (a verifier)
  const zM8 = zPcbTop + 6.0, zJack = zPcbTop + 6.5;   // jack PJ-102AH : axe a 6,5 mm au-dessus de la carte (fiche CUI/Same Sky)
  holes.push(slotY(yS - 0.5, yS + P.wall + 0.5, comp.J27.x0 + 7.5 + 1.75, zM8, 8.7, 11.5));   // M8 : decoupe 8,1 +0,1, panneau 2 a 4 mm (fiche Amphenol LTW)
  holes.push(slotY(yS - 0.5, yS + P.wall + 0.5, comp.J28.x0 + 7.5 + 1.75, zM8, 8.7, 11.5));
  holes.push(slotY(yS - 0.5, yS + P.wall + 0.5, comp.J29.x, zJack, 14.5, 16.5));   // jack : le corps de la fiche doit entrer dans la paroi
  holes.push(slotY(yS - 0.5, yS + P.wall + 0.5, comp.J25.x, zSma, 11.5, 14));
  const xSD = comp.J13.x0 + 4.5;   // prise M8 de panneau (SHUTDOWN, +5 V AUX, GND vers le Tomco), en face de J13
  // Amphenol LTW 8P-03PMMS-SF7001 (M8 mâle 3 pôles, type à vis) : trou recommandé O8,1 +-0,1 (agrandi a 8,3 pour le retrait du PLA), panneau 1,9 mm maximum -> alvéole O14 par l'intérieur qui laisse 1,8 mm de paroi (ecrou 10 mm sur plats)
  holes.push(cylY(yS - 0.5, yS + P.wall + 0.5, xSD, zPcbTop + 8.0, 8.3));
  holes.push(cylY(yS - 0.5, yS + 1.8, xSD, zPcbTop + 8.0, 14.0));
  const zBnc = zPcbTop + P.bncAxisZ;
  for (const c of bncN) holes.push(slotY(yN - P.wall - 0.5, yN + 0.5, c.x, zBnc, 13.6, 16.5));   // BNC B6252HB : fut 1/2-28 UNEF, trou recommande O12,83, panneau 5 mm max (catalogue Amphenol p.94)
  holes.push(slotX(xW - P.wall - 0.5, xW + 0.5, bncW.y, zBnc, 13.6, 16.5));
  // encoches d'ouverture : deux sur la paroi nord, deux sur la paroi sud (14 x 2 mm, sous le couvercle) pour glisser un tournevis plat
  for (const x of [60, 110]) holes.push(box(x - 7, yN - P.wall - 0.5, zLidU - 2.2, x + 7, yN - P.wall + 1.4, zLidU + 0.01));
  for (const x of [30, 200]) holes.push(box(x - 7, yS + P.wall - 1.4, zLidU - 2.2, x + 7, yS + P.wall + 0.5, zLidU + 0.01));
  // inscriptions gravees sur les parois
  const zLab = zPcbTop + 8.2, zSmaLab = zPcbTop + 9.5;
  for (const k of ['J6', 'J7', 'J21', 'J22', 'J23']) holes.push(engraveWall('N', k, comp[k].x, zBnc + 11.0));
  holes.push(engraveWall('W', 'J1', comp.J1.y, zSmaLab));
  holes.push(engraveWall('W', 'J2', comp.J2.y, zSmaLab));
  holes.push(engraveWall('W', 'J24', bncW.y, zBnc + 11.0));
  holes.push(engraveWall('S', 'J25', comp.J25.x, zSmaLab + 7));
  holes.push(engraveWall('S', 'shutdown', xSD, zPcbTop + 8.0 + 8.0));
  holes.push(engraveWall('S', 'estop1', comp.J27.x0 + 7.5 + 1.75, zM8 + 9));
  holes.push(engraveWall('S', 'estop2', comp.J28.x0 + 7.5 + 1.75, zM8 + 9));
  holes.push(engraveWall('S', 'dc', comp.J29.x, zJack + 12));
  for (const it of placed) holes.push(engraveWall('S', it.id, it.x, zc - it.d / 2 - 3.6));
  base = base.subtract(union(holes));
  return base;
}
const baseFull = makeBase();

// decoupe en deux demi-boitiers avec recouvrement de plancher
function splitBase(base) {
  const sx = P.seamX, lap = P.floorLap, h = P.floor / 2;
  const innerMask = (x0, x1, z0, z1) => innerFoot(z0, z1).intersect(box(x0, -1000, z0, x1, 1000, z1));
  const left = base.intersect(box(-1000, -1000, -100, sx, 1000, 1000));
  const right = base.intersect(box(sx, -1000, -100, 1000, 1000, 1000));
  // L : retire la moitie haute du plancher sur [sx-lap, sx] ; ajoute la moitie basse sur [sx, sx+lap]
  let L = left.subtract(innerMask(sx - lap, sx, h, P.floor + 0.001));
  L = union([L, innerMask(sx, sx + lap, 0, h)]);
  // R : retire la moitie basse sur [sx, sx+lap] ; ajoute la moitie haute sur [sx-lap, sx]
  let R = right.subtract(innerMask(sx, sx + lap, 0, h));
  R = union([R, innerMask(sx - lap, sx, h, P.floor)]);
  // boulons de joint : O3.4 traversants, ecrou M3 dans le pied (en dessous)
  const bolts = [35, 65, 95, 115, 130];
  L = union([L, ...bolts.map(y => cyl(sx, y, -P.feet, 0.2, 15))]);
  const boltHoles = union(bolts.map(y => cyl(sx, y, -P.feet - 0.5, P.floor + 0.5, 3.4)));
  const nuts = union(bolts.map(y => hexNut(sx, y, -P.feet - 0.5, -P.feet + 2.7)));
  L = L.subtract(boltHoles).subtract(nuts);
  R = R.subtract(boltHoles);
  return { L, R };
}
const { L: baseL, R: baseR } = splitBase(baseFull);

// ------------------------------------------------------------------ COUVERCLE
const noCollar = new Set();
for (const r of []) {   // plus de BNC verticaux dans le couvercle
  const c0 = comp[r];
  for (const c of pcb.comps) {
    if (c.ref === r || c.h <= P.bncTop + 0.6) continue;
    const dx = Math.max(c.x0 - c0.x, 0, c0.x - c.x1), dy = Math.max(c.y0 - c0.y, 0, c0.y - c.y1);
    if (Math.hypot(dx, dy) < 10.75 + 0.3) { noCollar.add(r); }
  }
}
const COLRECTS = [];
function makeLid() {
  let lid = outerFoot(zLidU, zTop);
  for (const l of lugs) { const p = lugPos(l); lid = lid.add(box(p.box[0], p.box[1], zLidU, p.box[2], p.box[3], zTop)); }
  // levre de centrage a l'interieur des parois
  const lipOuter = innerRects.map(r => [r[0] + 0.25, r[1] + 0.25, r[2] - 0.25, r[3] - 0.25]);
  const lipInner = innerRects.map(r => [r[0] + 1.6, r[1] + 1.6, r[2] - 1.6, r[3] - 1.6]);
  const lip = footprintSolid(lipOuter, zLidU - 2.0, zLidU + 0.01).subtract(footprintSolid(lipInner, zLidU - 3, zLidU + 1));
  lid = lid.add(lip);
  const add = [], cut = [];
  // nervures de couvercle (3 mm x 5 mm) la ou aucun composant haut, BNC ou poussoir ne gene
  const ribH = 5.0, tall = pcb.comps.filter(c => zPcbTop + c.h > zLidU - ribH - 0.5);
  const usbWin = [104, 58, 130, 80];   // fenetre de couvercle devant le mini-USB de la Nucleo (position estimee d'apres la vue 3D de la carte : a verifier)
  const ribClear = (x0, y0, x1, y1) => {
    if (x1 > usbWin[0] - 2 && x0 < usbWin[2] + 2 && y1 > usbWin[1] - 2 && y0 < usbWin[3] + 2) return false;
    if (tall.some(c => x1 > c.x0 - 1.5 && x0 < c.x1 + 1.5 && y1 > c.y0 - 1.5 && y0 < c.y1 + 1.5)) return false;
    if (x1 > 24 - 1 && x0 < 104 + 1 && y1 > 28 - 1 && y0 < 98.5 + 1) return false;                // bloc Nucleo
    for (const r of ['D14', 'D15', 'D16', 'D17']) { const c = comp[r]; if (x1 > c.x0 - 7 && x0 < c.x1 + 7 && y1 > c.y0 - 12 && y0 < c.y1 + 7) return false; }
    for (const r of ['J6', 'J7', 'J21', 'J22', 'J23', 'J24']) { const c = comp[r]; if (x1 > c.x - 13 && x0 < c.x + 13 && y1 > c.y - 13 && y0 < c.y + 13) return false; }
    if (x1 > B.x1 - 1) return false;   // bande est : boutons IDEC dessous
    return true;
  };
  const ribs = [];
  for (const y of [60, 95, 125]) for (let x = xW + 4; x < xE - 10; x += 4) if (ribClear(x, y - 1.5, x + 4, y + 1.5)) ribs.push([x, y - 1.5, x + 4.001, y + 1.5]);
  for (const x of [75, 175, 235]) for (let y = yN + 4; y < yF - 6; y += 4) if (ribClear(x - 1.5, y, x + 1.5, y + 4)) ribs.push([x - 1.5, y, x + 1.5, y + 4.001]);
  for (const r of ribs) add.push(box(r[0], r[1], zLidU - ribH, r[2], r[3], zLidU + 0.01));
  L('nervures de couvercle : ' + ribs.length + ' tronçons de 4 mm');
  // trous de vis (O3.4, fraisure O6.5)
  for (const l of lugs) { const p = lugPos(l); cut.push(cyl(p.cx, p.cy, zLidU - 1, zTop + 1, 3.4)); cut.push(Manifold.cylinder(2.2, 3.25, 3.25 + 0.001, P.seg).translate([p.cx, p.cy, zTop - 2.2 + 0.001])); }
  for (const p of inPosts.filter(q => q.screw)) { cut.push(cyl(p.cx, p.cy, zLidU - 1, zTop + 1, 3.4)); cut.push(Manifold.cylinder(2.2, 3.25, 3.25 + 0.001, P.seg).translate([p.cx, p.cy, zTop - 2.2 + 0.001])); }
  // BNC : trou O17 et collerette de guidage descendant vers le BNC
  const bncs = [];   // J21 et J23 sont maintenant horizontaux sur le bord nord
  const bncGuide = zPcbTop + P.bncTop + 0.6;
  for (const r of bncs) {
    const c = comp[r];
    if (!noCollar.has(r)) add.push(cyl(c.x, c.y, bncGuide, zLidU + 0.01, 21.5));
    cut.push(cyl(c.x, c.y, bncGuide - 1, zTop + 1, 17.2));
  }
  cut.push(box(usbWin[0], usbWin[1], zLidU - 1, usbWin[2], usbWin[3], zTop + 1));
  cut.push(engraveTop('USB', usbWin[2] + 16, (usbWin[1] + usbWin[3]) / 2 - 1.7));
  L('fenetre USB Nucleo (couvercle) : x ' + usbWin[0] + ' a ' + usbWin[2] + ', y ' + usbWin[1] + ' a ' + usbWin[3] + ' ; marge Nucleo/couvercle ' + (P.headroom - 18.6).toFixed(1) + ' mm (Nucleo ~18,6 mm de haut)');
  // voyants soudes sur la carte (D14 a D17) : conduit de lumiere + trou O5,4 dans le couvercle
  const ledKeys = { D14: 'LED_OK', D15: 'LED_ERR', D16: 'LED_ARM', D17: 'LED_RF' };
  for (const [r, key] of Object.entries(ledKeys)) {
    const c = comp[r], x = (c.x0 + c.x1) / 2, y = (c.y0 + c.y1) / 2, zTopLed = zPcbTop + c.h;
    add.push(box(x - 5.0, y - 5.0, zTopLed + 0.6, x + 5.0, y + 5.0, zLidU + 0.01));
    cut.push(box(x - LED_HOLE / 2, y - LED_HOLE / 2, zTopLed + 0.2, x + LED_HOLE / 2, y + LED_HOLE / 2, zTop + 1));
    cut.push(engraveTop(key, x, y - 8.0));
  }
  L('voyants D14 a D17 : quatre trous carres de 8,0 mm + une barre de lumiere PETG transparente unique (LED a ' + (comp.D14.h).toFixed(1) + ' mm au-dessus de la carte)');
  // boutons IDEC serie HW 22 mm (trou O22,3 + 0,4 ; panneau 0,8 a 6 mm : couvercle de 4,5 mm) tous dans la bande est, hors de la carte :
  // profondeur sous le panneau 50,2 mm (arret d'urgence HW1B-V4F02-R, 1 ou 2 blocs) ; poussoirs HW1B-M1F10 / HW1B-A1F10 : cote d'apres la page A-116 du catalogue, non lue -> meme enveloppe par prudence
  const xS = B.x1 + 25;           // axe des poussoirs
  const xE1 = B.x1 + 22;          // axe de l'arret d'urgence (tete O40 qui deborde de 40/2 sans toucher la paroi)
  const sw = [
    { name: 'ESTOP', cx: xE1, cy: 40, hole: HOLE, head: 40, label: ['estopbtn', xE1, 40 - 20 - 4.5], ref: 'J18/J19' },
    { name: 'power', cx: xS, cy: 74, hole: HOLE, head: 15, label: ['power', xS - 28, 74], ref: 'J32', rect: [13.2, 19.4], pocket: [18, 26], half: 11, depth: 30 },   // bascule E-Switch R1966 : decoupe 19,2 x 13 mm (+0,2), panneau 0,7 a 3,0 mm -> alvéole par dessous qui ramene le couvercle a 3,0 mm
    { name: 'ARM', cx: xS, cy: 106, hole: HOLE, head: 24, label: ['ARM', xS - 21.5, 106], ref: 'J31' },
    { name: 'STOP', cx: xS, cy: 138, hole: HOLE, head: 24, label: ['STOP', xS - 21.5, 138], ref: 'J30' },
  ];
  // renforts contre les coups (poing sur l'arret d'urgence) : plaque locale de 6,0 mm (maximum admis par les boutons HW : panneau 0,8 a 6 mm),
  // deux longerons de 10 mm de profondeur de part et d'autre de chaque colonne de boutons (hors du carre de 31 mm du corps du bouton)
  // et des colonnes de 8 x 8 mm jusqu'au plancher (jeu de 0,3 mm) sous les longerons, entre les boutons et aux extremites
  const BAR_D = 10.0, BAR_W = 7.0, COL = 8.0, GAPB = 19.0;   // longerons a 19 mm de l'axe : l'ecrou de blocage (environ O33) doit rester accessible
  const clipIn = (x0, y0, x1, y1) => [Math.max(x0, mainIn[0] + 0.2), Math.max(y0, mainIn[1] + 0.2), Math.min(x1, mainIn[2] - 0.2), Math.min(y1, mainIn[3] - 0.2)];
  const cols = [];
  const stacks = [[sw_x(0), [40]], [sw_x(1), [74, 106, 138]]];
  function sw_x(i) { return i === 0 ? B.x1 + 22 : B.x1 + 25; }
  for (const [cx, ys] of stacks) {
    const yA = ys[0] - 24, yB = ys[ys.length - 1] + 24;
    for (const sgn of [-1, 1]) {
      const x0 = sgn < 0 ? cx - GAPB - BAR_W : cx + GAPB, x1 = x0 + BAR_W;
      const r = clipIn(x0, yA, x1, yB);
      if (r[2] > r[0] + 1) add.push(box(r[0], r[1], zLidU - BAR_D, r[2], r[3], zLidU + 0.01));
      const yc = [yA + COL / 2 + 0.5, ...ys.slice(0, -1).map((y, i) => (y + ys[i + 1]) / 2), yB - COL / 2 - 0.5];
      for (const y of yc) {
        const xc = (x0 + x1) / 2;
        const cr = clipIn(xc - COL / 2, y - COL / 2, xc + COL / 2, y + COL / 2);
        if (cr[2] > cr[0] + 1 && cr[3] > cr[1] + 1 && box(cr[0], cr[1], P.floor + 0.3, cr[2], cr[3], zLidU).intersect(baseFull).volume() > 0.5) { L('colonne de renfort omise (collision avec la base) : x ' + cr[0].toFixed(0) + ' y ' + cr[1].toFixed(0)); continue; }
        if (cr[2] > cr[0] + 1 && cr[3] > cr[1] + 1) { cols.push(cr); COLRECTS.push(cr); add.push(box(cr[0], cr[1], P.floor + 0.3, cr[2], cr[3], zLidU - BAR_D + 0.01)); }
      }
    }
  }
  L('renforts anti-coup : plaque de 6,0 mm autour des 4 boutons, longerons de ' + BAR_D + ' mm, ' + cols.length + ' colonnes de ' + COL + ' x ' + COL + ' mm jusqu au plancher');
  for (const s_ of sw) {
    if (s_.rect) {
      // bascule encliquetable : panneau 3,0 mm maximum -> pas de plaque, alveole par dessous (couvercle 4,5 mm -> 3,0 mm), puis decoupe rectangulaire
      cut.push(box(s_.cx - s_.pocket[0] / 2, s_.cy - s_.pocket[1] / 2, zLidU - 2, s_.cx + s_.pocket[0] / 2, s_.cy + s_.pocket[1] / 2, zLidU + P.lidT - 3.0));
      cut.push(box(s_.cx - s_.rect[0] / 2, s_.cy - s_.rect[1] / 2, zLidU - 2, s_.cx + s_.rect[0] / 2, s_.cy + s_.rect[1] / 2, zTop + 1));
      cut.push(engraveTop(s_.label[0], s_.label[1], s_.label[2]));
      L('bouton ' + s_.name + ' (bascule E-Switch R1966, decoupe ' + (s_.rect[1]) + ' x ' + s_.rect[0] + ' mm, panneau 3,0 mm) a x=' + s_.cx.toFixed(1) + ' y=' + s_.cy + ' -> ' + s_.ref);
      continue;
    }
    add.push(box(s_.cx - 22, s_.cy - 22, zLidU - 1.5, s_.cx + 22, s_.cy + 22, zLidU + 0.01));   // 4,5 + 1,5 = 6,0 mm autour du trou
    cut.push(cyl(s_.cx, s_.cy, zLidU - 2, zTop + 1, s_.hole));
    cut.push(box(s_.cx - 1.6, s_.cy - s_.hole / 2 - 1.6, zLidU - 2, s_.cx + 1.6, s_.cy - s_.hole / 2 + 1.2, zTop + 1));   // encoche anti-rotation (nord) : cote a verifier sur la fiche IDEC
    cut.push(engraveTop(s_.label[0], s_.label[1], s_.label[2]));
    L('bouton ' + s_.name + ' (O22,3, IDEC HW) a x=' + s_.cx.toFixed(1) + ' y=' + s_.cy + ' -> ' + s_.ref);
  }
  // events du couvercle : zones des regulateurs (A) et des convertisseurs isoles (B)
  for (const x of [114, 120, 126, 132, 138, 156, 162, 168]) cut.push(slotZ(x, 108, 3, 30, zLidU - 1, zTop + 1));
  for (const x of [224, 230, 236, 242, 248, 254, 260]) cut.push(slotZ(x, 102, 3, 16, zLidU - 1, zTop + 1));
  lid = lid.add(union(add)).subtract(union(cut));
  return { lid, sw };
}
const { lid: lidFull, sw } = makeLid();
for (const cr of COLRECTS) { const v = box(cr[0], cr[1], P.floor + 0.3, cr[2], cr[3], zLidU).intersect(baseFull).volume(); if (v > 0.5) L('ATTENTION colonne de renfort x ' + cr[0].toFixed(0) + ' y ' + cr[1].toFixed(0) + ' en collision avec la base (' + v.toFixed(1) + ' mm3)'); }
L('colonnes de renfort : controle de collision avec la base termine (' + COLRECTS.length + ' colonnes)');
// controle : le corps de chaque bouton (carre de 30 mm, 50,2 mm sous le panneau) ne doit toucher ni la base ni la carte ni un composant
for (const s_ of sw) {
  const hf = s_.half || HALF, dp = s_.depth || BODY;
  const body = box(s_.cx - hf, s_.cy - hf, zLidU + P.lidT - dp, s_.cx + hf, s_.cy + hf, zLidU);
  const hit = body.intersect(baseFull).volume();
  const bad = pcb.comps.filter(c => c.h > 0.01 && s_.cx + hf > c.x0 && s_.cx - hf < c.x1 && s_.cy + hf > c.y0 && s_.cy - hf < c.y1 && zPcbTop + c.h > zLidU + P.lidT - dp).map(c => c.ref);
  L(`corps du bouton ${s_.name} : intersection avec la base ${hit.toFixed(1)} mm3 ; composants touches : ${bad.join(', ') || 'aucun'} ; fond du corps a ${(zLidU + P.lidT - dp).toFixed(1)} mm (plancher a ${P.floor} mm)`);
  if (hit > 0.5 || bad.length) L('ATTENTION corps de bouton ' + s_.name + ' en collision');
}
function splitLid(lid) {
  const sx = P.seamX, lap = P.lidLap, h = P.lidT / 2;
  const left = lid.intersect(box(-1000, -1000, -100, sx, 1000, 1000));
  const right = lid.intersect(box(sx, -1000, -100, 1000, 1000, 1000));
  const slab = (x0, x1, z0, z1) => outerFoot(z0, z1).intersect(box(x0, -1000, z0, x1, 1000, z1));
  const innerSlab = (x0, x1, z0, z1) => outerFoot(z0, z1).intersect(box(x0, -1000, z0, x1, 1000, z1));
  let L = left.subtract(slab(sx - lap, sx, zLidU + h, zTop + 0.01));
  L = union([L, slab(sx, sx + lap, zLidU, zLidU + h)]);
  let R = right.subtract(slab(sx, sx + lap, zLidU, zLidU + h));
  R = union([R, slab(sx - lap, sx, zLidU + h, zTop)]);
  // les events de la zone de jonction ne doivent pas etre coupes : ils sont a x >= 114 donc proches du joint ; on garde tel quel
  return { L, R };
}
const { L: lidL, R: lidR } = splitLid(lidFull);

L(`collerettes de guidage BNC omises (composants hauts a proximite) : ${[...noCollar].join(', ') || 'aucune'}`);
// controle de la levre du couvercle (z > zLidU - 2) contre les composants les plus hauts
for (const c of pcb.comps) {
  if (zPcbTop + c.h <= zLidU - 2.0) continue;
  const dW = c.x0 - xW, dE = xE - c.x1, dN = c.y0 - yN;
  const m = Math.min(dW, dE, dN);
  L(`composant haut ${c.ref} (${c.h} mm) : distance a la paroi ${m.toFixed(1)} mm (levre de couvercle : 1.6 mm)`);
}
// ------------------------------------------------------------------ CONDUIT DE LUMIERE DES VOYANTS (PETG transparent, a imprimer en 4 exemplaires)
const zTopLed = zPcbTop + comp.D14.h;
const pipeLen = (zTop + 1.0) - (zTopLed + 0.8);
const ledC = ['D14', 'D15', 'D16', 'D17'].map(r => [(comp[r].x0 + comp[r].x1) / 2, (comp[r].y0 + comp[r].y1) / 2]);
// UNE seule barre : plaque de 1 mm posee sur le couvercle, recouvrant les quatre trous, avec quatre conduits carres qui descendent vers les LED
function makeBar() {
  const x0 = ledC[0][0], y0 = ledC[0][1], xl = ledC[3][0];
  const plate = box(-6.7, -4.9, pipeLen - 1.0, xl - x0 + 6.7, 4.9, pipeLen);
  const pipes = ledC.map(([x]) => box(x - x0 - LED_PIPE / 2, -LED_PIPE / 2, 0, x - x0 + LED_PIPE / 2, LED_PIPE / 2, pipeLen));
  const ribs = ledC.flatMap(([x]) => [-1, 1].map(s => box(x - x0 + s * (LED_PIPE / 2 - 0.1) - 0.15 + s * 0.15, -0.5, 2.0, x - x0 + s * (LED_PIPE / 2 - 0.1) + 0.15 + s * 0.15, 0.5, 2.0 + P.lidT + 0.5)));
  // rainures entre les voyants (limitent la diaphonie lumineuse dans la plaque)
  const grooves = [0, 1, 2].map(i => box((ledC[i][0] + ledC[i + 1][0]) / 2 - x0 - 0.3, -4.95, pipeLen - 0.6, (ledC[i][0] + ledC[i + 1][0]) / 2 - x0 + 0.3, 4.95, pipeLen + 0.01));
  return union([plate, ...pipes, ...ribs]).subtract(union(grooves));
}
const bar = makeBar();
// ------------------------------------------------------------------ sorties
function stl(m, name, flipForPrint = false) {
  // le modele est construit dans le repere KiCad (y vers le sud) : miroir en y pour obtenir un modele droit (nord en haut, textes lisibles)
  let mm = m.mirror([0, 1, 0]);
  if (flipForPrint) { const bb = m.boundingBox(); mm = m.rotate([180, 0, 0]); const b2 = mm.boundingBox(); mm = mm.translate([0, 0, -b2.min[2]]); }
  const mesh = mm.getMesh();
  const nT = mesh.numTri; const v = mesh.vertProperties; const t = mesh.triVerts; const np = mesh.numProp;
  const buf = Buffer.alloc(84 + nT * 50);
  buf.write('RF Safety Board enclosure', 0); buf.writeUInt32LE(nT, 80);
  let o = 84;
  for (let i = 0; i < nT; i++) {
    const a = [], bq = [], c = [];
    const p = (k) => [v[t[3 * i + k] * np], v[t[3 * i + k] * np + 1], v[t[3 * i + k] * np + 2]];
    const A = p(0), Bv = p(1), C = p(2);
    const u = [Bv[0] - A[0], Bv[1] - A[1], Bv[2] - A[2]], w = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    const l = Math.hypot(...n) || 1; n = n.map(x => x / l);
    for (const x of n) { buf.writeFloatLE(x, o); o += 4; }
    for (const q of [A, Bv, C]) for (const x of q) { buf.writeFloatLE(x, o); o += 4; }
    buf.writeUInt16LE(0, o); o += 2;
  }
  fs.writeFileSync(path.join(OUT, name + '.stl'), buf);
  const bb = mm.boundingBox();
  L(`${name}.stl : ${nT} triangles, ${(bb.max[0] - bb.min[0]).toFixed(1)} x ${(bb.max[1] - bb.min[1]).toFixed(1)} x ${(bb.max[2] - bb.min[2]).toFixed(1)} mm, volume ${(mm.volume() / 1000).toFixed(1)} cm3 (PLA ~${(mm.volume() * 1.24 / 1000).toFixed(0)} g plein)`);
}
stl(baseL, 'base_gauche');
stl(baseR, 'base_droite');
stl(bar, 'voyants_PETG', true);
stl(lidL, 'couvercle_gauche', true);
stl(lidR, 'couvercle_droit', true);
// assemblage pour les rendus (carte representee par sa plaque et les boitiers de composants)
const pcbPlate = union([box(B.x0, B.y0, zPcbBot, B.x1, y1main, zPcbTop), ...(tab ? [box(tab.x0, tab.y0 - 0.1, zPcbBot, tab.x1, tab.y1, zPcbTop)] : [])]);
const BNCREF = ['J6', 'J7', 'J21', 'J22', 'J23', 'J24'];
// BNC horizontaux : fut cylindrique le long de l'axe (nord : y ; ouest : x) + corps carre cote carte, au lieu d'une boite de 36 mm
const bncShapes = pcb.comps.filter(c => BNCREF.includes(c.ref)).map(c => c.ref === 'J24'
  ? union([cylX(c.x0, c.x1, c.y, zPcbTop + P.bncAxisZ, 12.8), box(c.x1 - 10, c.y - 7.9, zPcbTop, c.x1, c.y + 7.9, zPcbTop + c.h)])
  : union([cylY(c.y0, c.y1, c.x, zPcbTop + P.bncAxisZ, 12.8), box(c.x - 7.9, c.y1 - 10, zPcbTop, c.x + 7.9, c.y1, zPcbTop + c.h)]));
const compBoxes = union([...pcb.comps.filter(c => c.h > 3 && !BNCREF.includes(c.ref)).map(c => box(c.x0, c.y0, zPcbTop, c.x1, c.y1, zPcbTop + c.h)), ...bncShapes]);
const nucleo = box(24, 28, zPcbTop + 8.5, 104, 98.5, zPcbTop + 18.6);
const assembly = union([baseL, baseR, pcbPlate, compBoxes, nucleo]);
fs.writeFileSync(path.join(OUT, 'log_conception.txt'), log.join(String.fromCharCode(10)) + String.fromCharCode(10));
stl(assembly, 'apercu_sans_couvercle');
const btns = sw.map(s_ => s_.rect ? union([box(s_.cx - 6.2, s_.cy - 9.2, zLidU - s_.depth + 4.5, s_.cx + 6.2, s_.cy + 9.2, zTop), box(s_.cx - 7.4, s_.cy - 10.4, zTop, s_.cx + 7.4, s_.cy + 10.4, zTop + 1.7), box(s_.cx - 6.2, s_.cy - 9.2, zTop, s_.cx + 6.2, s_.cy + 9.2, zTop + 6.1)]) : union([cyl(s_.cx, s_.cy, zLidU - (s_.depth || BODY) + 4.5, zTop, 2 * (s_.half || HALF) - 2), cyl(s_.cx, s_.cy, zTop, zTop + (s_.name === 'ESTOP' ? 32 : 13), s_.head)]));   // boutons de panneau (apercu seulement)
stl(union([assembly, lidL, lidR, ...btns, bar.translate([ledC[0][0], ledC[0][1], zTopLed + 0.8])]), 'apercu_complet');
fs.writeFileSync(path.join(OUT, 'dimensions.json'), JSON.stringify({ zPcbTop, zLidU, zTop, xW, xE, yN, yS, placed: placed.map(p => ({ id: p.id, x: p.x })), lugs, sw }, null, 1));
fs.writeFileSync(path.join(OUT, 'plan.json'), JSON.stringify({
  inner: innerRects, outer: outerRects, lugs: lugs.map(l => ({ ...l, ...lugPos(l) })), bncs: [].map(r => ({ r, x: comp[r].x, y: comp[r].y, collar: !noCollar.has(r) })),
  items: placed.map(p => ({ id: p.id, x: p.x, w: p.w, depth: p.depth, label: p.label })), wallY, sw: sw.map(s => ({ name: s.name, cx: s.cx, cy: s.cy, hole: s.hole, sleeve: 0 })),
  posts: BOARD_POSTS.map(r => [comp[r].x, comp[r].y]), board: { ...B, y1: y1main }, tab, seamX: P.seamX,
  sma: [[comp.J1.x, comp.J1.y], [comp.J2.x, comp.J2.y], [comp.J25.x, comp.J25.y]],
  lidVentsA: [114, 120, 126, 132, 138, 156, 162, 168].map(x => [x, 108, 3, 30]), lidVentsB: [224, 230, 236, 242, 248, 254, 260].map(x => [x, 102, 3, 16]),
  floorVents: [...[114, 120, 126, 132, 156, 162, 168].map(x => [x, 107, 3, 26]), ...[210, 216, 222, 228, 234, 240, 246, 252, 258].map(x => [x, 82, 3, 14])],
  modPosts, inPosts, comps: pcb.comps.filter(c => c.h > 3).map(c => [c.x0, c.y0, c.x1, c.y1, c.h]),
}));
