import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const skill = join(root,'skills/roblox-vfx');
const read = path => readFileSync(path,'utf8');
const kits = ['blaze','crimson','frost'];
const spec = name => JSON.parse(read(join(skill,'kits',name,'kit.json')));
const python = ['python3','python'].find(p => spawnSync(p,['-c','import numpy, PIL']).status === 0);
const luau = spawnSync('luau',['--help'],{encoding:'utf8'}).error?.code !== 'ENOENT';

test('the texture library holds 113 greyscale masters in 14 categories', () => {
  const dir = join(skill,'assets/textures');
  const index = JSON.parse(read(join(dir,'index.json')));
  const categories = readdirSync(dir,{withFileTypes:true}).filter(d=>d.isDirectory()).map(d=>d.name).sort();
  assert.deepEqual(categories,['arcane','beams','dark','earth','explosions','fire','hits','holy','ice','lightning','particles','smoke','water','wind']);
  const names = categories.flatMap(c=>readdirSync(join(dir,c)).map(f=>c+'/'+f.replace(/\.png$/,'')));
  assert.equal(names.length,113);
  assert.deepEqual(names.sort(),Object.keys(index).sort());
  const catalogue = read(join(skill,'references/textures.md'));
  for (const name of names) {
    const png = readFileSync(join(dir,name+'.png'));
    assert.equal(png.toString('latin1',1,4),'PNG',name);
    assert.deepEqual([png.readUInt32BE(16),png.readUInt32BE(20)],index[name].size,name);
    assert.equal(png[25],4,name+' is greyscale with alpha');
    for (const side of index[name].size) assert(side <= 1024,name);
    assert(index[name].use && index[name].coverage > 0,name);
    assert(catalogue.includes('`'+name.split('/')[1]+'`'),name+' is in the catalogue');
  }
});

test('flipbooks are square value sheets, move from cell to cell and leave their borders clear', {skip: !python}, () => {
  const dir = join(skill,'assets/flipbooks');
  const index = JSON.parse(read(join(dir,'index.json')));
  const names = readdirSync(dir).filter(f=>f.endsWith('.png')).map(f=>f.replace(/\.png$/,'')).sort();
  assert.deepEqual(names,Object.keys(index).sort());
  const catalogue = read(join(skill,'references/textures.md'));
  for (const name of names) assert(catalogue.includes('`'+name+'`'),name+' is in the catalogue');
  const code = `
import json, sys
import numpy as np
from PIL import Image
out = {}
for name, s in json.load(open(sys.argv[1] + '/index.json')).items():
    im = Image.open(f'{sys.argv[1]}/{name}.png')
    g = s['grid']; c = 1024 // g
    a = np.asarray(im.getchannel(1), float) / 255
    cells = a.reshape(g, c, g, c).transpose(0, 2, 1, 3).reshape(g * g, c, c)
    border = np.concatenate([cells[:, 0], cells[:, -1], cells[:, :, 0], cells[:, :, -1]], 1)
    step = np.abs(np.diff(cells, axis=0)).mean((1, 2))
    seam = np.abs(cells[0] - cells[-1]).mean()
    cover = (cells > 0.3).mean((1, 2))
    out[name] = dict(mode=im.mode, size=im.size, border=float(border.max()), moves=float(np.median(step)), seam=float(seam / max(step.mean(), 1e-9)), last=float(cover[-1]), peak=float(cover.max()), frames=s['frames'] == g * g, loop=s['loop'])
print(json.dumps(out))
`;
  const result = spawnSync(python,['-c',code,dir],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
  for (const [name,s] of Object.entries(JSON.parse(result.stdout))) {
    assert.deepEqual([s.mode,s.size,s.frames],['LA',[1024,1024],true],name);
    assert(s.border < 0.06,name+' bleeds into its neighbour cell: '+s.border);
    assert(s.moves > 0.002,name+' hardly moves: '+s.moves);
    assert(s.peak > 0.04,name+' is nearly empty: '+s.peak);
    if (s.loop) assert(s.seam < 1.6,name+' jumps at its seam: '+s.seam);
    else assert(s.last < s.peak * 0.25,name+' is still there on its last frame: '+s.last);
  }
});

test('every kit names real textures and meshes and keeps human timing', () => {
  assert.deepEqual(readdirSync(join(skill,'kits')).sort(),kits);
  const index = JSON.parse(read(join(skill,'assets/textures/index.json')));
  const flips = JSON.parse(read(join(skill,'assets/flipbooks/index.json')));
  const poses = JSON.parse(read(join(skill,'preview/poses.json')));
  const glb = readFileSync(join(skill,'assets/meshes/kit_meshes.glb'));
  const meshes = new Set(JSON.parse(glb.toString('utf8',20,20+glb.readUInt32LE(12))).nodes.map(n=>n.name));
  for (const name of kits) {
    const kit = spec(name);
    for (const layer of kit.layers) {
      const flip = layer.tex?.startsWith('flip/') && layer.tex.slice(5);
      if (layer.tex) assert(flip ? flips[flip] : index[layer.tex],name+' → '+layer.tex);
      if (flip) assert(['burst','card'].includes(layer.t),name+' plays '+flip+' on a card or burst');
      if (layer.t === 'ribbon' || layer.tile) assert(index[layer.tex].tile_x,name+' tiles '+layer.tex);
      for (const mesh of layer.mesh ?? []) assert(meshes.has(mesh),name+' → '+mesh);
      if (layer.shatter) for (const mesh of layer.mesh) assert(meshes.has(mesh+'_p0'),mesh+' has pieces');
    }
    for (const actor of Object.values(kit.actors)) for (const [,pose] of actor.poses) assert(poses[pose],pose);
    const {hits,holds,snaps,impact,clear} = kit.beats;
    const gaps = hits.slice(1).map((h,i)=>h-hits[i]);
    assert(gaps.every((g,i)=>g > 0 && g !== gaps[i-1]),name+' gaps '+gaps);
    assert(holds.length && snaps.length && impact.length <= 3 && clear < kit.length);
    const held = Object.fromEntries(kit.stops ?? []);
    const flash = f => impact.includes(f) ? 1 + (held[f] ?? 0) + flash(f+1) : 0;
    assert(Math.max(...impact.map(flash)) <= 3,name+' holds a flash for more than three shown frames');
    for (const [f] of kit.stops) assert(hits.includes(f),name+' stops the clock only on a hit');
    const kinds = new Set(kit.layers.map(l=>l.t));
    for (const kind of ['debris','solid','light']) assert(kinds.has(kind),name+' has '+kind);
    assert(kit.layers.filter(l=>l.tex?.startsWith('flip/')).length >= 8,name+' has bodies that churn');
  }
});

test('baked Roblox files match their specs', {skip: !python}, () => {
  for (const name of kits) {
    const result = spawnSync(python,[join(skill,'scripts/bake_kit.py'),join(skill,'kits',name,'kit.json'),'--check'],{encoding:'utf8'});
    assert.equal(result.status,0,name+': '+result.stderr);
  }
  const ids = read(join(skill,'roblox/Assets.luau'));
  for (const name of kits) for (const {key,file} of JSON.parse(read(join(skill,'kits',name,'assets.json'))).upload) {
    assert(existsSync(join(skill,'kits',name,file)),file);
    assert(ids.includes('["'+key+'"]'),key+' has a slot in Assets.luau');
  }
});

test('the picture and motion tests catch a flat, blown-out, evenly timed move', {skip: !python}, t => {
  const dir = mkdtempSync(join(tmpdir(),'vfx check '));
  t.after(() => rmSync(dir,{recursive:true, force:true}));
  const code = `
import sys, json
sys.path.insert(0, sys.argv[1])
from PIL import Image, ImageDraw
from pathlib import Path
from check_kit import run, LIMITS
from vfx_metrics import measure
out = Path(sys.argv[2])
def film(name, draw):
    d = out / name; d.mkdir(); files = []
    for f in range(60):
        im = Image.new('RGB', (640, 360), (10, 12, 26)); draw(ImageDraw.Draw(im), f); p = d / f'{f:04d}.png'; im.save(p); files.append(p)
    return measure(files, jobs=2)
def lines(d, f):
    if 30 <= f < 44:
        k = [0.8, 1, 1][min(2, f - 30)] * (1 if f < 38 else 0.6)
        for i in range(14):
            d.line((320, 180, 320 + (i * 41 - 270) * k, 180 - (150 - abs(i - 7) * 14) * k), fill=(255, 190, 110), width=4)
        for i in range(260):
            x, y = (i * 97) % 620 + 8, (i * 61) % 100 + 210
            d.rectangle((x, y, x + 2, y + 2), fill=(255, 190, 110))
def blob(d, f):
    if 30 <= f < 58:
        r = min(1, (f - 29) / 12) * 420; d.ellipse((320 - r, 180 - r, 320 + r, 180 + r), fill=(255, 255, 255))
layers = lambda w: [dict(t='burst', waves=[[x, 2] for x in w])]
good = dict(name='good', beats=dict(hits=[10, 19, 23, 30], holds=[[24, 29]], snaps=[30], impact=[], clear=50), layers=layers([1, 4, 11, 13]))
bad = dict(name='bad', beats=dict(hits=[10, 20, 30, 40], holds=[], snaps=[30], impact=[], clear=50), layers=layers([1, 4, 7, 10]))
r = lambda kit, m: sorted(t['test'] for t in run(kit, m, LIMITS) if not t['ok'])
print(json.dumps([r(good, film('good', lines)), r(bad, film('bad', blob))]))
`;
  const file = join(dir,'probe.py');
  writeFileSync(file,code);
  const result = spawnSync(python,[file,join(skill,'scripts'),dir],{encoding:'utf8', env:{...process.env, PYTHONDONTWRITEBYTECODE:'1'}});
  assert.equal(result.status,0,result.stderr);
  const [good,bad] = JSON.parse(result.stdout);
  assert.deepEqual(good,[]);
  assert.deepEqual(bad,['motion: clean ending','motion: snap at 30','motion: uneven hits','motion: waves','picture: dark space','picture: detail','picture: lines, not blobs','picture: no white-out']);
});

test('the Roblox player keeps time, geometry and clean-up', {skip: !luau}, t => {
  const dir = mkdtempSync(join(tmpdir(),'vfx luau '));
  t.after(() => rmSync(dir,{recursive:true, force:true}));
  // Members copied from the engine reference on create.roblox.com, 28 December 2026.
  const enums = {ParticleOrientation:'FacingCamera FacingCameraWorldUp VelocityParallel VelocityPerpendicular', NormalId:'Top Bottom Back Front Right Left',
    TextureMode:'Stretch Wrap Static', Material:'SmoothPlastic Neon', SurfaceGuiSizingMode:'FixedSize PixelsPerStud', RenderPriority:'Camera', CameraType:'Scriptable Custom',
    ParticleFlipbookLayout:'None Grid2x2 Grid4x4 Grid8x8 Custom', ParticleFlipbookMode:'Loop OneShot PingPong Random'};
  const props = {
    ParticleEmitter:'Acceleration Brightness Color Drag EmissionDirection Enabled FlipbookBlendFrames FlipbookFramerate FlipbookLayout FlipbookMode FlipbookStartRandom LightEmission LightInfluence Lifetime Orientation RotSpeed Rotation Size Speed SpreadAngle Texture Transparency ZOffset',
    Beam:'Attachment0 Attachment1 Brightness Color CurveSize0 CurveSize1 Enabled FaceCamera LightEmission LightInfluence Segments Texture TextureLength TextureMode TextureSpeed Transparency Width0 Width1 ZOffset',
    Trail:'Attachment0 Attachment1 Brightness Color Enabled FaceCamera Lifetime LightEmission LightInfluence MinLength Texture TextureLength TextureMode Transparency WidthScale',
    PointLight:'Brightness Color Enabled Range Shadows', Attachment:'CFrame Position', ColorCorrectionEffect:'Brightness Contrast Enabled Saturation TintColor'};
  const set = o => '{'+Object.entries(o).map(([k,v])=>k+'={'+v.split(' ').map(i=>'["'+i+'"]=true').join(',')+'}').join(',')+'}';
  const wrap = text => 'function() '+text.replace('--!strict','')+'\nend';
  const file = join(dir,'run.luau');
  writeFileSync(file,`local ENUMS, PROPS = ${set(enums)}, ${set(props)}\nlocal PLAYER = ${wrap(read(join(skill,'roblox/KitPlayer.luau')))}\n`+
    `local KITS = {}\n${kits.map(k=>`KITS.${k} = (${wrap(read(join(skill,'kits',k,'Kit.luau')))})()`).join('\n')}\n`+read(join(root,'tests/kits.luau')));
  const result = spawnSync('luau',[file],{encoding:'utf8'});
  assert.equal(result.status,0,result.stdout+result.stderr);
  if (process.env.VFX_VERBOSE) console.log(result.stdout);
});
