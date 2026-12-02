// 3D assembly of the contactor box: Hammond 1554VB2GY (drawing 1554VB) with the parts inside. One STL per colour group.
// Usage, from contactor_box/tools: node build_assembly.mjs ../models/assembly
// Frame: x along the 230 mm inside length, y along the 146 mm inside width, z up; origin = inside corner on the floor.
import Module from 'manifold-3d';
import fs from 'fs';
import path from 'path';

const wasm = await Module(); wasm.setup();
const { Manifold } = wasm;
const OUT = process.argv[2] || '../models/assembly'; fs.mkdirSync(OUT, { recursive: true });

const IN = { x: 230.24, y: 146.24 }, WALL = (240 - 230.24) / 2, WALLY = (160 - 146.24) / 2, FLOOR = 3.2, ZBOX = 96.8;   // base shell; the lid closes the 113.3 mm inside height
const LIDH = 20, LIDZ = ZBOX;
const box = (x0, y0, z0, x1, y1, z1) => Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0]);
const cyl = (x, y, z0, z1, d) => Manifold.cylinder(z1 - z0, d / 2, d / 2, 40).translate([x, y, z0]);
const U = a => Manifold.union(a);
const CY = IN.y / 2, ZWIN = 55;                       // snap-in windows: centred on the end walls, centre 55 mm above the floor
const STAND = 6, PT = 1.5, RAILT = 7.5;
const CX = IN.x / 2, ZSEAT = STAND + PT + RAILT;

// box base with the two wall windows (40 x 60) and the hole of the coil BNC jack (Amphenol 031-221-RFX; 9.7 mm: ASSUMED, to confirm on the drawing)
let shell = box(-WALL, -WALLY, -FLOOR, IN.x + WALL, IN.y + WALLY, ZBOX).subtract(box(0, 0, 0, IN.x, IN.y, ZBOX + 1));
shell = shell.subtract(box(-WALL - 1, CY - 20, ZWIN - 30, 1, CY + 20, ZWIN + 30)).subtract(box(IN.x - 1, CY - 20, ZWIN - 30, IN.x + WALL + 1, CY + 20, ZWIN + 30));
shell = shell.subtract(Manifold.cylinder(20, 4.85, 4.85, 40).rotate([90, 0, 0]).translate([175, 4, 55]));
const screwXY = [[6.1, 6.1], [IN.x / 2, 3.5], [IN.x - 6.1, 6.1], [6.1, IN.y - 6.1], [IN.x / 2, IN.y - 3.5], [IN.x - 6.1, IN.y - 6.1]];
shell = U([shell, ...screwXY.map(([x, y]) => cyl(x, y, 0, ZBOX, 8))]).subtract(U(screwXY.map(([x, y]) => cyl(x, y, ZBOX - 10, ZBOX + 1, 4))));
const bosses = [[11, 20], [11, IN.y - 20], [IN.x - 11, 20], [IN.x - 11, IN.y - 20]];
shell = U([shell, ...bosses.map(([x, y]) => cyl(x, y, 0, STAND, 7))]);
const lid = box(-WALL, -WALLY, LIDZ, IN.x + WALL, IN.y + WALLY, LIDZ + LIDH).subtract(box(0, 0, LIDZ - 1, IN.x, IN.y, LIDZ + LIDH - 3.5));

const panel = box((IN.x - 226.8) / 2, (IN.y - 145.5) / 2, STAND, (IN.x + 226.8) / 2, (IN.y + 145.5) / 2, STAND + PT)
  .subtract(U(screwXY.map(([x, y]) => cyl(x, y, 0, 12, 18.8))));
const z0 = STAND + PT;
const rail = U([box(CX - 17.5, CY - 35, z0, CX - 12.5, CY + 35, z0 + 1), box(CX + 12.5, CY - 35, z0, CX + 17.5, CY + 35, z0 + 1),
  box(CX - 13.5, CY - 35, z0, CX - 12.5, CY + 35, ZSEAT), box(CX + 12.5, CY - 35, z0, CX + 13.5, CY + 35, ZSEAT), box(CX - 13.5, CY - 35, ZSEAT - 1, CX + 13.5, CY + 35, ZSEAT)]);
// Finder 22.32: 17.5 wide, 90 long, 61 deep (retailer figures); stepped modular profile
let contactor = U([box(CX - 45, CY - 8.75, ZSEAT, CX + 45, CY + 8.75, ZSEAT + 44), box(CX - 22.5, CY - 8.75, ZSEAT + 44, CX + 22.5, CY + 8.75, ZSEAT + 61)]);
const terms = [[-37, -4], [-37, 4], [37, -4], [37, 4]];
contactor = contactor.subtract(U(terms.map(([dx, dy]) => cyl(CX + dx, CY + dy, ZSEAT + 38, ZSEAT + 45, 5))));
const termMetal = U(terms.map(([dx, dy]) => cyl(CX + dx, CY + dy, ZSEAT + 37, ZSEAT + 41, 5)));
const diode = U([cyl(0, 0, -5, 5, 5).rotate([0, 90, 0]).translate([CX, CY, ZSEAT + 64])]);

// snap-in plates (printed, outside of the walls) and parts
const plate = (xa, w, h) => box(xa, CY - 35, ZWIN - 45, xa + 1.6, CY + 35, ZWIN + 45).subtract(box(xa - 1, CY - w / 2, ZWIN - h / 2, xa + 3, CY + w / 2, ZWIN + h / 2));
const plates = U([plate(-WALL - 1.6, 28, 48), plate(IN.x + WALL, 26.2, 47)]);
const screws = U([-WALL - 1.6 - 2, IN.x + WALL + 1.6].flatMap(x => [-30, 30].flatMap(dy => [-38, 38].map(dz => Manifold.cylinder(2, 2.8, 2.8, 30).rotate([0, 90, 0]).translate([x, CY + dy, ZWIN + dz])))));
const xi = -WALL - 1.6, xo = IN.x + WALL + 1.6;
let inlet = U([box(xi - 2, CY - 16, ZWIN - 27, xi, CY + 16, ZWIN + 27), box(xi, CY - 14, ZWIN - 24, 32, CY + 14, ZWIN + 24)]);
inlet = inlet.subtract(box(xi - 3, CY - 10, ZWIN - 4, xi + 14, CY + 10, ZWIN + 12));     // C14 recess
const pins = U([[0, 9], [-5, 1], [5, 1]].map(([dy, dz]) => box(xi - 1, CY + dy - 1, ZWIN + dz - 2.5, xi + 14, CY + dy + 1, ZWIN + dz + 2.5)));
const drawer = box(xi - 3, CY - 11, ZWIN - 22, xi - 2, CY + 11, ZWIN - 9);
let outlet = U([box(xo, CY - 17, ZWIN - 26, xo + 2.5, CY + 17, ZWIN + 26), box(IN.x - 32, CY - 13, ZWIN - 23.5, xo, CY + 13, ZWIN + 23.5)]);
const slots = [[-6.4, 6, 1.8, 8], [6.4, 6, 1.8, 7]].map(([dy, dz, w, h]) => box(xo - 8, CY + dy - w / 2, ZWIN + dz - h / 2, xo + 4, CY + dy + w / 2, ZWIN + dz + h / 2));
outlet = outlet.subtract(U([...slots, Manifold.cylinder(14, 2.6, 2.6, 30).rotate([0, 90, 0]).translate([xo - 8, CY, ZWIN - 8])]));

// wires (schematic routing)
const ball = (p, d) => Manifold.sphere(d / 2, 16).translate(p);
const wire = (pts, d = 3.6) => U(pts.slice(1).map((p, i) => Manifold.hull([ball(pts[i], d), ball(p, d)])));
const zt = ZSEAT + 41;
const live = U([wire([[32, CY + 8, ZWIN], [52, CY + 20, 70], [CX - 37, CY + 4, zt]]), wire([[CX + 37, CY + 4, zt], [180, CY + 20, 70], [IN.x - 32, CY + 8, ZWIN + 5]])]);
const neutral = U([wire([[32, CY - 8, ZWIN], [52, CY - 20, 70], [CX - 37, CY - 4, zt]]), wire([[CX + 37, CY - 4, zt], [180, CY - 20, 70], [IN.x - 32, CY - 8, ZWIN + 5]])]);
const earth = wire([[32, CY, ZWIN - 18], [50, CY + 45, 18], [180, CY + 45, 18], [IN.x - 32, CY, ZWIN - 14]]);
const coil = U([wire([[CX - 5, CY - 2, ZSEAT + 61], [CX + 8, 45, 85], [173, 30, 62], [174, 10, 56.5]], 2.6), wire([[CX + 5, CY - 2, ZSEAT + 61], [CX + 16, 45, 82], [179, 30, 60], [176.5, 5, 52]], 2.6)]);

// panel BNC jack on the front long wall (simplified): barrel with the two bayonet studs outside, nut and solder cup inside
const alongY = (y0, y1, r) => Manifold.cylinder(y1 - y0, r, r, 40).rotate([-90, 0, 0]).translate([175, y0, 55]);
const yo = -WALLY;
let bnc = U([alongY(yo - 2, yo, 7.2), alongY(yo - 15, yo - 2, 4.8), alongY(yo, 4, 4.75), alongY(0, 2.5, 6.8), alongY(4, 10, 2.2),
  box(175 - 6, yo - 11, 54, 175 + 6, yo - 9, 56)]).subtract(alongY(yo - 16, yo - 6, 4.0));
bnc = U([bnc, alongY(yo - 14, yo - 6, 0.8)]);

function stl(m, name) {
  const mesh = m.getMesh(); const nT = mesh.numTri, v = mesh.vertProperties, t = mesh.triVerts, np = mesh.numProp;
  const buf = Buffer.alloc(84 + nT * 50); buf.write('Contactor box assembly', 0); buf.writeUInt32LE(nT, 80);
  let o = 84;
  for (let i = 0; i < nT; i++) {
    const p = k => [v[t[3 * i + k] * np], v[t[3 * i + k] * np + 1], v[t[3 * i + k] * np + 2]];
    const A = p(0), B = p(1), C = p(2);
    const u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], w = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    const l = Math.hypot(...n) || 1; n = n.map(x => x / l);
    for (const x of n) { buf.writeFloatLE(x, o); o += 4; }
    for (const q of [A, B, C]) for (const x of q) { buf.writeFloatLE(x, o); o += 4; }
    buf.writeUInt16LE(0, o); o += 2;
  }
  fs.writeFileSync(path.join(OUT, name + '.stl'), buf);
}
const parts = { box: shell, lid, panel, rail, contactor, terminals: termMetal, diode, plates, screws, inlet, pins, drawer, outlet, bnc, live, neutral, earth, coil };
for (const [n, m] of Object.entries(parts)) stl(m, n);
// cut view: front wall (small y) removed above 12 mm so that the inside is visible
stl(shell.subtract(box(-WALL + 3.6, -20, 12, IN.x + WALL - 3.6, 2, 200)), 'box_cut');
stl(U(Object.entries(parts).filter(([n]) => n !== 'lid').map(([, m]) => m)), '_assembly_without_lid');
stl(lid.translate([0, 0, 60]), 'lid_exploded');
const clash = (a, b) => a.intersect(b).volume().toFixed(1);
console.log('clash contactor/inlet', clash(contactor, inlet), 'contactor/outlet', clash(contactor, outlet), 'headroom', (113.3 - ZSEAT - 64 - 2.5).toFixed(1));
