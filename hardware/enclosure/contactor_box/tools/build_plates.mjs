// Mounting plates for the snap-in mains parts of the Hammond 1554VB2GY box, plus a cutting template.
// The box walls are 3.5 mm thick; the Schurter outlet snaps into 0.8-1.6 mm only. Each part snaps into a 1.6 mm printed plate,
// the plate is screwed on the OUTSIDE of the wall over a larger window cut by hand.
// Usage, from contactor_box/tools: node build_plates.mjs ../models/plates      (parameters below to be replaced by measurements of the real parts)
import Module from 'manifold-3d';
import fs from 'fs';
import path from 'path';

const wasm = await Module(); wasm.setup();
const { Manifold } = wasm;
const OUT = process.argv[2] || '../models/plates'; fs.mkdirSync(OUT, { recursive: true });

const T = 1.6;                                   // plate thickness = snap-in panel thickness (1.6 mm = maximum of the Schurter NR020)
const PLATE = { w: 70, h: 90, r: 5 };            // plate outside size (w along the wall width, h vertical)
const SCREWS = { dx: 30, dy: 38, d: 3.4 };       // 4 x M3 clearance holes, 60 x 76 mm pattern
const WINDOW = { w: 40, h: 60, r: 4 };           // window cut by hand in the wall, behind the plate
const OUTLET = { w: 26.2, h: 47.0 };             // Schurter 3-119-051: 26.2 mm = length L at 1.6 mm (datasheet); the other side (47) is an ASSUMPTION
const INLET = { w: 28.0, h: 48.0 };              // C14 with fuse drawer, lab part, NOT measured
const SEG = 48;

const rrect = (w, h, r, t) => {
  const c = Manifold.cylinder(t, r, r, SEG);
  return Manifold.hull([[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([sx, sy]) => c.translate([sx * (w / 2 - r), sy * (h / 2 - r), 0])));
};
const hole = (x, y, d, t) => Manifold.cylinder(t + 2, d / 2, d / 2, SEG).translate([x, y, -1]);

function plate(win) {
  let p = rrect(PLATE.w, PLATE.h, PLATE.r, T);
  p = p.subtract(Manifold.cube([win.w, win.h, T + 2]).translate([-win.w / 2, -win.h / 2, -1]));
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) p = p.subtract(hole(sx * SCREWS.dx, sy * SCREWS.dy, SCREWS.d, T));
  return p;
}
// cutting template: same outside and screw holes, 3 mm thick, window outline = hole to cut, with 8 mm drill guides in the corners
function template() {
  const t = 3;
  let p = rrect(PLATE.w, PLATE.h, PLATE.r, t);
  p = p.subtract(rrect(WINDOW.w, WINDOW.h, WINDOW.r, t + 2).translate([0, 0, -1]));
  for (const sx of [-1, 1]) for (const sy of [-1, 1]) p = p.subtract(hole(sx * SCREWS.dx, sy * SCREWS.dy, SCREWS.d, t));
  return p;
}

function stl(m, name) {
  const mesh = m.getMesh(); const nT = mesh.numTri, v = mesh.vertProperties, tv = mesh.triVerts, np = mesh.numProp;
  const buf = Buffer.alloc(84 + nT * 50); buf.write('Contactor box plates', 0); buf.writeUInt32LE(nT, 80);
  let o = 84;
  for (let i = 0; i < nT; i++) {
    const p = k => [v[tv[3 * i + k] * np], v[tv[3 * i + k] * np + 1], v[tv[3 * i + k] * np + 2]];
    const A = p(0), B = p(1), C = p(2);
    const u = [B[0] - A[0], B[1] - A[1], B[2] - A[2]], w = [C[0] - A[0], C[1] - A[1], C[2] - A[2]];
    let n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]];
    const l = Math.hypot(...n) || 1; n = n.map(x => x / l);
    for (const x of n) { buf.writeFloatLE(x, o); o += 4; }
    for (const q of [A, B, C]) for (const x of q) { buf.writeFloatLE(x, o); o += 4; }
    buf.writeUInt16LE(0, o); o += 2;
  }
  fs.writeFileSync(path.join(OUT, name + '.stl'), buf);
  const bb = m.boundingBox();
  console.log(`${name}.stl: ${(bb.max[0] - bb.min[0]).toFixed(1)} x ${(bb.max[1] - bb.min[1]).toFixed(1)} x ${(bb.max[2] - bb.min[2]).toFixed(1)} mm`);
}
stl(plate(OUTLET), 'plate_outlet_NEMA');
stl(plate(INLET), 'plate_inlet_C14');
stl(template(), 'cutting_template');
