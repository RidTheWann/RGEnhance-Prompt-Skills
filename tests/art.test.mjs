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

function rgba(w,h,pixel) {
  const rows=[];
  for (let y=0;y<h;y++) {
    rows.push(0);
    for (let x=0;x<w;x++) rows.push(...pixel(x,y));
  }
  return png(w,h,8,6,rows);
}

test('surface checks measure light and dark fringes around a cutout', () => {
  const art=ring=>rgba(6,6,(x,y)=>{
    if (x<1||x>4||y<1||y>4) return [0,0,0,0];
    return x===1||x===4||y===1||y===4?ring:[200,30,30,255];
  });
  assert.deepEqual(audit(art([250,250,250,255])).checks.fringe,{pixels:12,light_fraction:1,dark_fraction:0});
  assert.deepEqual(audit(art([10,10,10,255])).checks.fringe,{pixels:12,light_fraction:0,dark_fraction:1});
  assert.deepEqual(audit(art([200,30,30,255])).checks.fringe,{pixels:12,light_fraction:0,dark_fraction:0});
  assert.equal(audit(rgba(2,2,()=>[9,9,9,255])).checks.fringe,null);
});

test('circle overflow separates a square badge from a disc', () => {
  const inside=(x,y)=>(x+0.5-4)**2+(y+0.5-4)**2<=16;
  assert.equal(audit(rgba(8,8,()=>[1,2,3,255])).checks.circle_overflow,12/64);
  assert.equal(audit(rgba(8,8,(x,y)=>inside(x,y)?[1,2,3,255]:[0,0,0,0])).checks.circle_overflow,0);
  assert.equal(audit(rgba(8,4,()=>[1,2,3,255])).checks.circle_overflow,null);
  assert.equal(audit(rgba(2,2,()=>[0,0,0,0])).checks.circle_overflow,null);
});

test('wrap checks compare tile seams with interior steps and skip images with alpha', () => {
  const tile=values=>rgba(4,2,x=>[values[x],values[x],values[x],255]);
  let checks=audit(tile([0,64,128,64])).checks;
  assert.deepEqual([checks.wrap_x,checks.wrap_y],[{edge:64,interior:64},{edge:0,interior:0}]);
  checks=audit(tile([0,85,170,255])).checks;
  assert.deepEqual(checks.wrap_x,{edge:255,interior:85});
  checks=audit(rgba(4,2,x=>[0,0,0,x?255:254])).checks;
  assert.deepEqual([checks.wrap_x,checks.wrap_y],[null,null]);
});

test('slice detection finds the longest stretchable run inside the visible bounds', () => {
  const panel=(x,y)=>x===0||x===7||y===0||y===5?[20,20,90,255]:[100+x%2,100,100,255];
  assert.deepEqual(audit(rgba(8,6,panel)).checks.slice,{x:[1,6],y:[1,4]});
  assert.deepEqual(audit(rgba(8,6,panel),{tolerance:0}).checks.slice,{x:null,y:[1,4]});
  const frame=(x,y)=>x===0||x===7||y===0||y===5?[20,20,90,255]:[x*30,y*50,9,0];
  assert.deepEqual(audit(rgba(8,6,frame)).checks.slice,{x:[1,6],y:[1,4]});
  const margin=(x,y)=>x<8||x>11?[x*12,y*50,9,0]:x===8||x===11||y===0||y===3?[20,20,90,255]:[100,100,100,255];
  assert.deepEqual(audit(rgba(20,4,margin)).checks.slice,{x:[9,10],y:[1,2]});
  assert.deepEqual(audit(rgba(3,3,()=>[0,0,0,0])).checks.slice,{x:null,y:null});
});

test('alpha levels, partial alpha and colors separate hard and soft edges', () => {
  const strip=alphas=>rgba(4,1,x=>[10,20,30,alphas[x]]);
  const hard=audit(strip([0,255,255,0])).checks;
  assert.deepEqual([hard.partial_alpha_fraction,hard.alpha_levels,hard.colors,hard.colors_capped],[0,2,1,false]);
  const soft=audit(strip([0,85,170,255])).checks;
  assert.deepEqual([soft.partial_alpha_fraction,soft.alpha_levels,soft.colors],[0.5,4,3]);
  const many=audit(rgba(256,257,(x,y)=>[x,y&255,y>>8,255])).checks;
  assert.deepEqual([many.colors,many.colors_capped],[65536,true]);
});

test('surface checks read palette, low-depth grayscale and 16-bit samples', () => {
  const pal=chunk('PLTE',[0,0,0,255,255,255]);
  const palette=audit(png(2,1,1,3,[0,64],[pal,chunk('tRNS',[0])])).checks;
  assert.deepEqual([palette.colors,palette.alpha_levels,palette.wrap_x],[1,2,null]);
  const gray=audit(png(4,1,2,0,[0,0b00011011])).checks;
  assert.deepEqual([gray.colors,gray.wrap_x],[4,{edge:255,interior:85}]);
  const deep=audit(png(2,1,16,0,[0,0x12,0x34,0xab,0xcd])).checks;
  assert.deepEqual(deep.wrap_x,{edge:153,interior:153});
});

test('surface checks stop above the pixel threshold while base metrics stay intact', () => {
  const image=rgba(4,4,(x,y)=>[x*60,y*60,0,x?255:0]);
  const {checks:all,...full}=audit(image);
  const {checks:none,...limited}=audit(image,{maxCheckPixels:15});
  assert.equal(none,null);
  assert.notEqual(all,null);
  assert.deepEqual(limited,full);
  assert.notEqual(audit(image,{maxCheckPixels:16}).checks,null);
  for (const options of [{maxCheckPixels:-1},{maxCheckPixels:1.5},{tolerance:256},{tolerance:'2'},{tolerence:2},null,[]])
    assert.throws(()=>audit(image,options),undefined,JSON.stringify(options));
});
