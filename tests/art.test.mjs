import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, writeFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {crc32, deflateSync} from 'node:zlib';
import {fileURLToPath} from 'node:url';
import {buildPack} from '../skills/roblox-art-prompt/scripts/build_pack.mjs';
import {audit} from '../skills/roblox-art-prompt/scripts/alpha_audit.mjs';

const style = {name:'s', version:1, brief:'__STYLE__'};
const base = {id:'a', route:'cutout', subject:'__SUBJECT__'};
const make = (patch = {}) => buildPack({style,assets:[{...base, ...patch}]}).assets[0];

test('route defaults, ordering and framing', () => {
  const routes = {
    thumbnail:['16:9','opaque'], 'game-icon':['1:1','opaque'], ui:['4:3','alpha'],
    cutout:['1:1','alpha'], pass:['1:1','opaque'], badge:['1:1','alpha'],
    'pixel-item':['1:1','alpha'], tile:['1:1','opaque'],
  };
  const assets = Object.keys(routes).map(route=>({...base,id:route,route}));
  assets[2].ratio='4:3';
  const result = buildPack({style,assets});
  assert.deepEqual(result.assets.map(a=>a.id), Object.keys(routes));
  for (const a of result.assets) {
    assert.deepEqual([a.ratio,a.background],routes[a.route]);
    assert(a.prompt.includes(style.brief) && a.prompt.endsWith('no text'));
    assert.equal(a.prompt.includes('transparent margin'),a.background==='alpha');
    assert.equal(a.prompt.includes('widget itself to 4:3'),a.route==='ui');
  }
});

test('live labels stay blank and baked copy preserves Unicode and spaces', () => {
  const text = {mode:'live',reserve:'__REGION__'};
  const live = make({text}).prompt;
  assert(live.includes(text.reserve) && live.endsWith('no text'));
  const baked = make({text:{...text, mode:'baked',copy:'  É  × 星',position:'__POS__',font:'__FONT__'}}).prompt;
  for (const s of ['"  É  × 星"','__POS__','__FONT__','__REGION__']) assert(baked.includes(s));
  assert(!baked.includes('no text'));
});

test('invalid pack, route, overrides, text and ambiguous IDs fail closed', () => {
  for (const patch of [
    {id:'../bad'},{ratio:'0:1'},{ratio:'5.5:2'},{route:'ui'},{route:'tile',background:'alpha'},
    {route:'constructor'},{background:'toString'},{subject:' '},{backgrond:'alpha'},
    {text:{mode:'none',copy:'x'}},{text:{mode:'live'}},{text:null},
    {text:{mode:'baked',copy:' ',position:'x'}},{text:{mode:'baked',copy:'x'}},{text:{mode:'hidden'}},
  ]) assert.throws(()=>make(patch));
  for (const pack of [{style,assets:[]},{style,assets:[base,base]},{style:{...style,version:true},assets:[base]}])
    assert.throws(()=>buildPack(pack));
});

test('changing one subject preserves peer prompts', () => {
  const assets=[base,{...base,id:'b'}];
  const old = buildPack({style,assets});
  const revised = buildPack({style,assets:[{...base,subject:'__EDIT__'}, assets[1]]});
  assert.deepEqual(revised.assets[1],old.assets[1]);
  assert.notEqual(revised.assets[0].prompt,old.assets[0].prompt);
});

test('CLI accepts UTF-8 BOM and whitespace in paths, returns no partial pack on error', t => {
  const root=mkdtempSync(join(tmpdir(),'pack test '));
  t.after(()=>rmSync(root,{recursive:true,force:true}));
  const path=join(root,'input.json');
  const cli=fileURLToPath(new URL('../skills/roblox-art-prompt/scripts/build_pack.mjs',import.meta.url));
  const run=(...args)=>spawnSync(process.execPath,[cli,path,...args],{encoding:'utf8'});
  writeFileSync(path,'\uFEFF'+JSON.stringify({style,assets:[base]}));
  const result = run();
  assert.ifError(result.error);
  assert.equal(result.status,0,result.stderr);
  assert.deepEqual(JSON.parse(result.stdout).assets,[make()]);
  assert.equal(run('--plain').stdout.trim(),make().prompt);
  writeFileSync(path,JSON.stringify({style,assets:[base,{}]}));
  const bad=run();
  assert.equal(bad.status,2);
  assert.equal(bad.stdout,'');
  assert.match(bad.stderr,/assets\[1\]/);
});

// In-memory decoder checks. No project assets or style presets are shipped.
function uint(value) {
  const b=Buffer.alloc(4);
  b.writeUInt32BE(value);
  return b;
}
function chunk(name,data=[]) {
  const body=Buffer.concat([Buffer.from(name),Buffer.from(data)]);
  return Buffer.concat([uint(data.length),body,uint(crc32(body))]);
}
function png(w,h,depth,type,rows,extra=[],interlace=0) {
  const header=Buffer.concat([uint(w),uint(h),Buffer.from([depth,type,0,0,interlace])]);
  return Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),chunk('IHDR',header),...extra,
    chunk('IDAT',deflateSync(Buffer.from(rows))),chunk('IEND')]);
}

test('PNG bounds distinguish fringe, solid and empty', () => {
  const a=audit(png(4,2,8,4,[0,0,1,0,128,0,255,0,0, 0,0,0,0,0,0,0,0,0]));
  assert.equal(a.any_alpha.aspect,3);
  assert.deepEqual(a.half_alpha.insets_ltrb,[1,0,1,1]);
  assert.equal(a.transparent_fraction,5/8);
  assert.equal(audit(png(1,1,8,6,[0,0,0,0,0])).any_alpha,null);
});

test('PNG filters restore alpha across scanlines', () => {
  for (const filter of [0,1,2,3,4]) {
    const delta=[255,127,127,127,127][filter];
    const rows=[0,0,128,0,128, filter,0,[128,128,0,64,0][filter],0,delta];
    const res=audit(png(2,2,8,4,rows));
    assert.deepEqual(res.half_alpha.insets_ltrb,[0,0,0,0]);
    assert.equal(res.transparent_fraction,0);
  }
});

test('palette, grayscale key, RGB key, 16-bit alpha and interlaced passes', () => {
  const pal=chunk('PLTE',[0,0,0,255,255,255]);
  assert.equal(audit(png(2,1,1,3,[0,64],[pal,chunk('tRNS',[0])])).transparent_fraction,0.5);
  assert.equal(audit(png(2,1,1,0,[0,64],[chunk('tRNS',[0,0])])).transparent_fraction,0.5);
  assert.equal(audit(png(1,1,8,2,[0,1,2,3],[chunk('tRNS',[0,1,0,2,0,3])])).any_alpha,null);
  assert.equal(audit(png(1,1,16,4,[0,0,0,127,255])).half_alpha,null);
  assert.deepEqual(audit(png(2,2,8,4,[0,0,0,0,0,255,0,0,0,0,0],[],1)).half_alpha.insets_ltrb,[1,0,0,1]);
});

test('reject corrupt input, impossible sizes and invalid filters', () => {
  const bad=png(1,1,8,0,[0,0]);
  bad[29]^=1;
  for (const data of [bad,bad.subarray(0,15),png(2,2,8,6,[0]),png(1,1,8,0,[5,0]),png(99999,99999,8,0,[0])])
    assert.throws(()=>audit(data));
});
