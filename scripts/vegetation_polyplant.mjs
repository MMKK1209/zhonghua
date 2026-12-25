// Grow the PolyPlant part of the vegetation pack into raw buffers for Blender.
//   node scripts/vegetation_polyplant.mjs <polyplant checkout> <output folder> [name ...]
// Species, sizes and seeds are in models/vegetation/recipes.json.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';
import zlib from 'node:zlib';

const [checkout, out, ...only] = process.argv.slice(2);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const pack = JSON.parse(fs.readFileSync(path.join(root, 'models/vegetation/recipes.json'), 'utf8'));
const head = execFileSync('git', ['-C', checkout, 'rev-parse', 'HEAD'], { encoding: 'utf8' }).trim();
if (head !== pack.commit) throw new Error(`PolyPlant is at ${head}, the recipes need ${pack.commit}`);
const load = (f) => import(pathToFileURL(path.resolve(checkout, 'src', f)));
const plant = await load('plant.js');
const { meshLevel } = await load('viewer/levels.js');

function png(rgba, size) {
  const raw = Buffer.alloc(size * (4 * size + 1));
  for (let y = 0; y < size; y++) Buffer.from(rgba.buffer ?? rgba, (rgba.byteOffset ?? 0) + 4 * size * y, 4 * size).copy(raw, y * (4 * size + 1) + 1);
  const chunk = (type, data) => {
    const body = Buffer.concat([Buffer.from(type), data]), b = Buffer.alloc(body.length + 8);
    b.writeUInt32BE(data.length); body.copy(b, 4); b.writeUInt32BE(zlib.crc32(body), body.length + 4);
    return b;
  };
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(size, 0); ihdr.writeUInt32BE(size, 4); ihdr.set([8, 6, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}

fs.mkdirSync(out, { recursive: true });
for (const [name, { id, levels, set, fit }] of Object.entries(pack.plants)) {
  if (only.length && !only.includes(name)) continue;
  const model = plant.generate(plant.recipe(id, set));
  for (const [k, v] of Object.entries(set)) if (model.settings[k] !== v) throw new Error(`${name}: ${k} is ${model.settings[k]}, asked for ${v}`);
  if (model.groups.some((g) => g.matrices.length !== 1 || g.matrices[0].some((v, i) => v !== (i % 5 ? 0 : 1)))) throw new Error(`${name}: instanced group`);
  const packed = model.groups.map(({ kind, mesh }) => ({ kind, ...mesh }));
  const meta = { name, id, species: model.species, latin: model.latin, set, lods: [], materials: [] };
  model.groups.forEach((g, i) => {
    const { maps } = g.material;
    for (const k of ['albedo', 'normal', 'orm']) if (maps[k]) fs.writeFileSync(path.join(out, `${name}_${g.kind}_${k}.png`), png(Uint8Array.from(maps[k]), maps.size));
    meta.materials.push({ kind: g.kind, maps: ['albedo', 'normal', 'orm'].filter((k) => maps[k]), mask: !!g.material.mask, cutoff: g.material.cutoff ?? 0.5, roughness: g.material.roughness });
  });
  // Recipe heights are only nominal: "fit" is the height the finished plant must have.
  const top = Math.max(...packed.map((g) => { let y = 0; for (let i = 1; i < g.positions.length; i += 3) y = Math.max(y, g.positions[i]); return y; }));
  const scale = fit ? fit / top : 1;
  // A level is [wood, foliage], so near trees can keep every leaf on lighter branches.
  for (const [lod, pair] of levels.entries()) {
    const [a, b] = [pair].flat(), byLevel = { [a]: meshLevel(model, packed, a), [b ?? a]: meshLevel(model, packed, b ?? a) };
    const file = `${name}_LOD${lod}.bin`, parts = [], groups = [];
    let offset = 0;
    packed.forEach(({ kind }, i) => {
      const m = byLevel[kind === 'wood' ? a : b ?? a][i], g = { kind };
      for (const [k, T] of [['positions', Float32Array], ['normals', Float32Array], ['colors', Float32Array], ['uvs', Float32Array], ['indices', Uint32Array]]) {
        const v = T.from(m[k]); if (k === 'positions') for (let j = 0; j < v.length; j++) v[j] *= scale;
        const b = Buffer.from(v.buffer);
        g[k] = [offset, b.length / 4]; offset += b.length; parts.push(b);
      }
      groups.push(g);
    });
    fs.writeFileSync(path.join(out, file), Buffer.concat(parts));
    meta.lods.push({ file, level: pair, groups });
  }
  fs.writeFileSync(path.join(out, `${name}.json`), JSON.stringify(meta));
  console.log(name, model.species, meta.lods.map((l) => l.groups.map((g) => `${g.kind} ${g.indices[1] / 3}`).join(' + ')).join(' | '));
}
