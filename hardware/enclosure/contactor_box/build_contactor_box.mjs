// Mains contactor box (Finder 22.32.0.012.4320 on a DIN rail), printed in PLA: base + lid.
// Usage: node build_contactor_box.mjs <output folder>
// Frame: x east, y north, z up; origin = inner south-west corner at the floor top. Right-handed, no mirror.
import Module from 'manifold-3d';
import fs from 'fs';
import path from 'path';

const wasm = await Module(); wasm.setup();
const { Manifold } = wasm;
const OUT = process.argv[2] || 'stl'; fs.mkdirSync(OUT, { recursive: true });

// ---------------------------------------------------------------- parameters (mm)
const W = 3.6, FLOOR = 4.0, LID = 4.5, LAP = 4.0, SEG = 48;
const IN = { x: 150, y: 110, z: 92 };                 // inner volume
// Finder 22.32 modular contactor: 17.5 wide (along the rail), ~89 high, 60.8 deep (retailer figures: check the Finder drawing)
const CT = { w: 17.5, h: 90, d: 61.5 };
const RAIL = { w: 35, t: 7.5, len: 70, boss: 6, pitch: 50, insertD: 5.6 };   // 35 x 7.5 DIN rail cut to 70 mm, on two bosses, M4 heat-set inserts
const ctX = IN.x / 2, ctY = 55;                        // contactor centre (height axis along x, rail along y)
const ZSEAT = RAIL.boss + RAIL.t;                      // back of the contactor
// panel parts (not priced, NOT measured: values to replace by the parts in hand)
const C14 = { y: 95, z: 40, w: 28.0, h: 48.0, panel: 2.0, body: 45 };          // inlet with fuse drawer, snap-in
const NEMA = { y: 15, z: 40, w: 26.2, h: 47.0, panel: 1.6, body: 40 };        // Schurter 3-119-051 snap-in (1.6 mm panel max)
const COILHOLE = { x: 105, z: 50, d: 8.0 };           // 2-core 12 V coil cable through the south wall, with grommet
const POSTS = [[75, 5.5], [75, 104.5], [5.5, 68], [144.5, 40]];   // lid screw posts (M3 heat-set insert)
const INSERT = 4.0, INSERT_DEPTH = 8.0;

// ---------------------------------------------------------------- tools
const box = (x0, y0, z0, x1, y1, z1) => Manifold.cube([x1 - x0, y1 - y0, z1 - z0]).translate([x0, y0, z0]);
const cyl = (x, y, z0, z1, d) => Manifold.cylinder(z1 - z0, d / 2, d / 2, SEG).translate([x, y, z0]);
const cylY = (ya, yb, x, z, d) => Manifold.cylinder(yb - ya, d / 2, d / 2, SEG).rotate([-90, 0, 0]).translate([x, ya, z]);
const union = a => Manifold.union(a);
const log = []; const L = s => { console.log(s); log.push(s); };

// ---------------------------------------------------------------- base
const X0 = -W, X1 = IN.x + W, Y0 = -W, Y1 = IN.y + W, Z0 = -FLOOR, ZT = IN.z;
let base = box(X0, Y0, Z0, X1, Y1, ZT).subtract(box(0, 0, 0, IN.x, IN.y, ZT + 1));
base = union([base, ...POSTS.map(([x, y]) => cyl(x, y, 0, ZT, 10))]);                       // lid screw posts
base = base.subtract(union(POSTS.map(([x, y]) => cyl(x, y, ZT - INSERT_DEPTH, ZT + 0.1, INSERT))));
const bossY = [ctY - RAIL.pitch / 2, ctY + RAIL.pitch / 2];                                  // DIN rail bosses, M4 inserts
base = union([base, ...bossY.map(y => cyl(ctX, y, 0, RAIL.boss, 12))]);
base = base.subtract(union(bossY.map(y => cyl(ctX, y, RAIL.boss - 7, RAIL.boss + 0.1, RAIL.insertD))));
// west wall: C14 inlet; recess from the outside down to the panel thickness, then the opening
base = base.subtract(box(X0 - 1, C14.y - 22, C14.z - 31, -C14.panel, C14.y + 22, C14.z + 31))
           .subtract(box(X0 - 1, C14.y - C14.w / 2, C14.z - C14.h / 2, 1, C14.y + C14.w / 2, C14.z + C14.h / 2));
// east wall: NEMA 5-15R outlet
base = base.subtract(box(IN.x + NEMA.panel, NEMA.y - 20, NEMA.z - 31, X1 + 1, NEMA.y + 20, NEMA.z + 31))
           .subtract(box(IN.x - 1, NEMA.y - NEMA.w / 2, NEMA.z - NEMA.h / 2, X1 + 1, NEMA.y + NEMA.w / 2, NEMA.z + NEMA.h / 2));
// south wall: coil cable
base = base.subtract(cylY(Y0 - 1, 1, COILHOLE.x, COILHOLE.z, COILHOLE.d));

// ---------------------------------------------------------------- lid
const lidPlate = box(X0, Y0, ZT, X1, Y1, ZT + LID);
const lip = box(0.3, 0.3, ZT - LAP, IN.x - 0.3, IN.y - 0.3, ZT).subtract(box(W, W, ZT - LAP - 1, IN.x - W, IN.y - W, ZT + 0.1));
let lid = union([lidPlate, lip]);
lid = lid.subtract(union(POSTS.map(([x, y]) => cyl(x, y, ZT - LAP - 1, ZT, 10.6))));          // lip clears the posts
lid = lid.subtract(union(POSTS.map(([x, y]) => union([cyl(x, y, ZT - 1, ZT + LID + 1, 3.4), Manifold.cylinder(2.0, 3.4 / 2, 3.2, SEG).translate([x, y, ZT + LID - 2.0])]))));   // M3 countersunk
// two notches to pry the lid
lid = lid.subtract(union([[75, Y0, 1], [75, Y1, -1]].map(([x, y, s]) => box(x - 7, Math.min(y, y + s * 2), ZT - 0.01, x + 7, Math.max(y, y + s * 2), ZT + 2))));

// ---------------------------------------------------------------- preview parts (not printed)
const rail = box(ctX - RAIL.w / 2, ctY - RAIL.len / 2, RAIL.boss, ctX + RAIL.w / 2, ctY + RAIL.len / 2, ZSEAT);
const contactor = box(ctX - CT.h / 2, ctY - CT.w / 2, ZSEAT, ctX + CT.h / 2, ctY + CT.w / 2, ZSEAT + CT.d);
const inlet = union([box(-C14.panel - 2, C14.y - 17, C14.z - 26, -C14.panel, C14.y + 17, C14.z + 26), box(0, C14.y - C14.w / 2, C14.z - C14.h / 2, C14.body, C14.y + C14.w / 2, C14.z + C14.h / 2)]);
const outlet = union([box(IN.x + NEMA.panel, NEMA.y - 17, NEMA.z - 26, IN.x + NEMA.panel + 14, NEMA.y + 17, NEMA.z + 26), box(IN.x - NEMA.body, NEMA.y - NEMA.w / 2, NEMA.z - NEMA.h / 2, IN.x, NEMA.y + NEMA.w / 2, NEMA.z + NEMA.h / 2)]);
const parts = union([rail, contactor, inlet, outlet]);

// ---------------------------------------------------------------- checks
const clash = (a, b) => a.intersect(b).volume();
L(`clash contactor/outlet ${clash(contactor, outlet).toFixed(1)} mm3, contactor/inlet ${clash(contactor, inlet).toFixed(1)}, inlet/outlet ${clash(inlet, outlet).toFixed(1)}`);
L(`posts/parts clash ${clash(union(POSTS.map(([x, y]) => cyl(x, y, 0, ZT, 10))), parts).toFixed(1)} mm3`);
L(`contactor top ${ZSEAT + CT.d} mm, lid underside ${ZT} mm, headroom ${(ZT - ZSEAT - CT.d).toFixed(1)} mm`);
L(`contactor to west/east inner wall: ${(ctX - CT.h / 2).toFixed(1)} / ${(IN.x - ctX - CT.h / 2).toFixed(1)} mm`);

function stl(m, name, flip = false) {
  let mm = m;
  if (flip) { mm = m.rotate([180, 0, 0]); mm = mm.translate([0, 0, -mm.boundingBox().min[2]]); }
  const mesh = mm.getMesh(); const nT = mesh.numTri, v = mesh.vertProperties, t = mesh.triVerts, np = mesh.numProp;
  const buf = Buffer.alloc(84 + nT * 50); buf.write('Contactor box', 0); buf.writeUInt32LE(nT, 80);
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
  const bb = mm.boundingBox();
  L(`${name}.stl: ${(bb.max[0] - bb.min[0]).toFixed(1)} x ${(bb.max[1] - bb.min[1]).toFixed(1)} x ${(bb.max[2] - bb.min[2]).toFixed(1)} mm, ${(mm.volume() * 1.24 / 1000).toFixed(0)} g solid PLA`);
}
stl(base, 'base'); stl(lid, 'lid', true);
stl(union([base, parts]), 'preview_without_lid'); stl(union([base, parts, lid]), 'preview_full');
fs.writeFileSync(path.join(OUT, 'design_log.txt'), log.join('\n') + '\n');
