// node test.mjs   (needs the npm package luau-web, or set LUAU_WEB to its folder)
import {readFileSync} from 'node:fs';
import {createRequire} from 'node:module';
import {pathToFileURL} from 'node:url';
import {join} from 'node:path';

const base = process.env.LUAU_WEB ? pathToFileURL(join(process.env.LUAU_WEB, 'x')).href : import.meta.url;
const {LuauState} = await import(pathToFileURL(createRequire(base).resolve('luau-web')).href);
const here = name => readFileSync(new URL(name, import.meta.url), 'utf8');

// Copied from create.roblox.com/docs/reference/engine on 2026-12-28.
const enums = {
  ParticleOrientation: 'FacingCamera FacingCameraWorldUp VelocityParallel VelocityPerpendicular',
  ParticleFlipbookLayout: 'None Grid2x2 Grid4x4 Grid8x8 Custom',
  ParticleFlipbookMode: 'Loop OneShot PingPong Random',
  ParticleEmitterShape: 'Box Sphere Cylinder Disc',
  ParticleEmitterShapeStyle: 'Volume Surface',
  ParticleEmitterShapeInOut: 'Outward Inward InAndOut',
  NormalId: 'Top Bottom Back Front Right Left',
  Material: 'Slate',
};
const props = 'Acceleration Brightness Color Drag EmissionDirection Enabled FlipbookFramerate FlipbookLayout FlipbookMode FlipbookStartRandom Lifetime LightEmission LightInfluence LockedToPart Orientation Rate RotSpeed Rotation Shape ShapeInOut ShapePartial ShapeStyle Size Speed SpreadAngle Squash Texture TimeScale Transparency VelocityInheritance WindAffectsDrag ZOffset';
const table = '{' + Object.entries(enums).map(([k, v]) => `${k}={${v.split(' ').map(i => `["${i}"]=true`).join(',')}}`).join(',') + '}';
const source = `local ENUMS, EMITTER_PROPS = ${table}, "${props}"\nlocal function SOURCE()\n${here('Krakatau.luau').replace('--!strict', '')}\nend\n${here('test.luau')}`
  .replace('return Krakatau\n\nend', 'do return Krakatau end\nend');

const state = await LuauState.createAsync({});
const run = state.loadstring(source, 'krakatau', true);
const [result] = await run();
console.log(result);
