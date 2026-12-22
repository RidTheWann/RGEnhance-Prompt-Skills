import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';
import vm from 'node:vm';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = path => readFileSync(path, 'utf8');
const plugin = JSON.parse(read(join(root, '.claude-plugin/plugin.json')));
const marketplace = JSON.parse(read(join(root, '.claude-plugin/marketplace.json')));
const names = plugin.skills.map(p => p.split('/').at(-1));
const clients = ['.agents', '.claude'];

function temp(t) {
  const path = mkdtempSync(join(tmpdir(), 'enhance check '));
  t.after(() => rmSync(path, {recursive:true, force:true}));
  return path;
}

function files(dir) {
  return readdirSync(dir, {withFileTypes:true}).flatMap(item => {
    assert(!item.isSymbolicLink(), item.name);
    if (item.name === '__pycache__') return [];
    if (item.isDirectory()) return files(join(dir, item.name)).map(f => join(item.name, f));
    return [item.name];
  }).sort();
}

test('release manifests and installed folders agree', () => {
  assert.match(plugin.version, /^\d+\.\d+\.\d+$/);
  assert.equal(marketplace.plugins.length, 1);
  const [entry] = marketplace.plugins;
  assert.equal(entry.source, './');
  for (const key of ['name','version','description']) assert.equal(plugin[key], entry[key]);
  assert.deepEqual([...plugin.skills].sort(), readdirSync(join(root,'skills')).sort().map(n=>'./skills/'+n));
  const docs = read(join(root,'README.md'));
  const repo = new URL(plugin.repository).pathname.slice(1);
  assert(docs.includes('claude plugin install ' + plugin.name + ' --marketplace ' + repo));
  assert(docs.includes('codex plugin marketplace add ' + repo));
  assert(docs.includes(plugin.name + '@' + marketplace.name));
  for (const name of names) {
    assert.match(name, /^(?:prompt|roblox)-[a-z0-9]+(-[a-z0-9]+)*$/);
    for (const prefix of ['/', '$']) assert(docs.includes(prefix + plugin.name + ':' + name));
  }
});

test('entry metadata parses and each guide is reachable without a sibling skill', () => {
  for (const name of names) {
    const dir = join(root,'skills',name);
    const entry = join(dir, 'SKILL.md');
    const head = read(entry).replaceAll('\r\n','\n').match(/^---\nname: ([a-z0-9-]+)\ndescription: (".*")\n---\n/);
    assert(head, name);
    assert(read(entry).split('\n').length <= 500, name + ' entry stays under 500 lines');
    assert.equal(head[1], name);
    const description = JSON.parse(head[2]);
    assert(description.trim() && description.length <= 1024);
    const ui = read(join(dir,'agents/openai.yaml'));
    for (const key of ['display_name','short_description']) {
      const line = ui.split(/\r?\n/).find(s=>s.startsWith('  '+key+': '));
      assert(line && JSON.parse(line.slice(line.indexOf(':')+1)).trim(), name);
    }
    const reachable = new Set([entry]);
    for (const file of reachable) {
      if (!file.endsWith('.md')) continue;
      for (const [,path] of read(file).matchAll(/\]\(([^)]+)\)/g)) {
        const target = resolve(dirname(file),path);
        assert(target.startsWith(dir+sep) && existsSync(target), file+' → '+path);
        reachable.add(target);
      }
    }
    for (const f of files(dir)) if (f.endsWith('.md')) assert(reachable.has(join(dir,f)), f);
  }
});

test('skills hand over the work, and prompt text only when that is what the user asks for', () => {
  const parts = name => {
    const [, head, body] = read(join(root,'skills',name,'SKILL.md')).replaceAll('\r\n','\n').match(/^---\n([\s\S]*?)\n---\n([\s\S]*)$/);
    return {description:JSON.parse(head.split('description: ')[1]), body};
  };
  const inOrder = (text, ...marks) => marks.reduce((from, mark) => {
    const at = text.indexOf(mark,from);
    assert(at !== -1, mark);
    return at;
  },0);

  const enhance = parts('prompt-enhance');
  assert.match(enhance.description,/understand the request in depth, then do it/);
  assert.match(enhance.description,/gets the finished work, not a prompt about it/);
  // The choice comes before any advice on writing prompts, and work comes first.
  inOrder(enhance.body,'**The work.**','finished result','nothing done','**Prompt text.**','## Enhance the work','## Refine a prompt',
    'gives no permission to carry it out');

  const art = parts('roblox-art-prompt');
  assert.match(art.description,/renders and reviews the image when an image tool is connected/);
  assert.doesNotMatch(art.body,/prompts by default/);
  inOrder(art.body,'**The art.**','render it','Without an image tool, say so in the first line','**The prompt.**','## Work through the brief');

  const game = parts('roblox-game-dev');
  assert.doesNotMatch(game.description,/refine development prompts/);
  inOrder(game.body,'**Build, enhance or repair**','the feature itself gets better','**Write a prompt or brief** only when');
});

test('documentation uses local links and contains no external URLs', () => {
  for (const doc of ['README.md', ...['skills','docs'].flatMap(d=>files(join(root,d)).map(f=>join(d,f)))]) {
    if (!doc.endsWith('.md')) continue;
    const path = join(root,doc);
    const text = read(path);
    assert.doesNotMatch(text, /https?:\/\//i);
    for (const [,dest] of text.matchAll(/\]\(([^)]+)\)/g)) {
      const file = resolve(dirname(path),dest);
      assert(file.startsWith(root) && existsSync(file), doc + ' → ' + dest);
    }
  }
});

const shell = process.platform === 'win32' ? 'powershell.exe' : 'pwsh';
const available = (command, args) => spawnSync(command,args,{encoding:'utf8'}).error?.code !== 'ENOENT';

for (const mode of ['node','shell']) {
  const run = (project,args = []) => {
    const [exe, ...argv] = mode === 'node'
      ? [process.execPath,join(root,'install.mjs'),'--project',project]
      : [shell,'-NoProfile','-NonInteractive','-File',join(root,'install.ps1'),'-Project',project];
    return spawnSync(exe,[...argv,...args],{encoding:'utf8', cwd:project});
  };
  const skip = mode === 'shell' && !available(shell,['-NoProfile','-Command','exit 0']);
  const single = mode === 'node' ? ['claude','--skill',names.at(-1)] : ['-Client','claude','-Skill',names.at(-1)];
  test(mode + ' installs every file and can run again', {skip}, t => {
    const path = temp(t);
    for (let i=0;i<2;i++) {
      const result = run(path);
      assert.equal(result.status,0,result.stderr);
    }
    for (const client of clients) {
      const dest = join(path,client,'skills');
      assert.deepEqual(files(dest),files(join(root,'skills')));
      for (const f of files(dest)) assert.deepEqual(readFileSync(join(dest,f)),readFileSync(join(root,'skills',f)));
    }
  });
  test(mode + ' filters and protects edits before writing any other skill', {skip}, t => {
    const path = temp(t);
    const result = run(path,single);
    assert.equal(result.status,0,result.stderr);
    const dir = join(path,'.claude','skills');
    assert.deepEqual(readdirSync(dir),[names.at(-1)]);
    const file = join(dir,names.at(-1),'SKILL.md');
    writeFileSync(file,'local');
    assert.notEqual(run(path).status,0);
    assert.equal(read(file),'local');
    assert.deepEqual(readdirSync(dir),[names.at(-1)]);
    assert(!existsSync(join(path,'.agents')));
  });
  test(mode + ' checks selected copies without writing, including missing and edited files', {skip}, t => {
    const path = temp(t);
    const check = mode === 'node' ? '--check' : '-Check';
    const inspect = () => run(path,[...single,check]);
    const absent = inspect();
    assert.equal(absent.status,1,absent.stderr);
    assert.match(absent.stdout,/Missing:/);
    assert.deepEqual(readdirSync(path),[]);
    assert.equal(run(path,single).status,0);
    assert.equal(inspect().status,0);
    const file = join(path,'.claude','skills',names.at(-1),'SKILL.md');
    writeFileSync(file,'local edit');
    const changed = run(path,[check]);
    assert.equal(changed.status,1,changed.stderr);
    assert.match(changed.stdout,/Different:/);
    assert.match(changed.stdout,/Missing:/);
    assert.equal(read(file),'local edit');
    assert(!existsSync(join(path,'.agents')));
  });
  test(mode + ' can install only the prompt editor without registering hooks', {skip}, t => {
    const path = temp(t);
    const id = 'prompt-enhance';
    const args = mode === 'node' ? ['codex','--skill',id] : ['-Client','codex','-Skill',id];
    const result = run(path,args);
    assert.equal(result.status,0,result.stderr);
    assert.deepEqual(files(path),files(join(root,'skills',id)).map(file=>join('.agents','skills',id,file)));
  });
  test(mode + ' refuses linked destination', {skip}, t => {
    const path = temp(t);
    const target = join(path,'target');
    mkdirSync(target);
    symlinkSync(target,join(path,'.agents'),process.platform === 'win32' ? 'junction' : 'dir');
    assert.notEqual(run(path).status,0);
    assert.deepEqual(readdirSync(target),[]);
    assert(!existsSync(join(path,'.claude')));
  });
}

test('the execution skill runs as an isolated editable copy', t => {
  const path = temp(t);
  const name = 'roblox-execute';
  const cli = spawnSync(process.execPath,[join(root,'install.mjs'),'codex','--project',path,'--skill',name],{cwd:path,encoding:'utf8'});
  assert.equal(cli.status,0,cli.stderr);
  const skills = join(path,'.agents','skills');
  assert.deepEqual(readdirSync(skills),[name]);
  const script = join(skills,name,'scripts','check_plan.mjs');
  const result = spawnSync(process.execPath,[script,'--help'],{cwd:path,encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
  assert.match(result.stdout,/--complete/);
});

test('Luau action timeline', {skip: !available('luau',['--help'])}, () => {
  const result = spawnSync('luau',[join(root,'tests/clock.luau')],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
});

test('Luau playtest observation', {skip: !available('luau',['--help'])}, () => {
  const result = spawnSync('luau',[join(root,'tests/observe.luau')],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
});

test('Luau debug trace', {skip: !available('luau',['--help'])}, () => {
  const result = spawnSync('luau',[join(root,'tests/trace.luau')],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
});

test('editor script syntax', () => {
  const result = spawnSync(process.execPath,['--check'],{
    input:read(join(root,'skills/roblox-game-dev/scripts/comp_audit.jsx')), encoding:'utf8'
  });
  assert.equal(result.status,0,result.stderr);
});

test('composition audit reports source frame rates and mismatches', () => {
  const context = vm.createContext({});
  vm.runInContext(`
    function Item(props) { for (var key in props) this[key] = props[key]; }
    function CompItem(props) { Item.call(this, props); }
    function FootageItem(props) { Item.call(this, props); }
    function AVLayer(props) { Item.call(this, props); }
    var written = null;
    function File(path) { this.fsName = path; this.name = path; this.exists = false; }
    File.prototype.open = function () { return true; };
    File.prototype.write = function (text) { written = text; return true; };
    File.prototype.close = function () {};
    File.saveDialog = function () { return new File('report.tsv'); };
    function alert(message) { throw new Error(message); }
    function layer(source) {
      return new AVLayer({name: 'L', enabled: true, inPoint: 0, outPoint: 2, stretch: 100, timeRemapEnabled: false, source: source});
    }
    var layers = [
      layer(new FootageItem({frameRate: 24, footageMissing: false, mainSource: {isStill: false}})),
      layer(new FootageItem({frameRate: 0, footageMissing: false, mainSource: {isStill: true}})),
      layer(new CompItem({frameRate: 30})),
      {name: 'Camera', enabled: true, inPoint: 0, outPoint: 2, stretch: 100},
      layer(new FootageItem({frameRate: 29.97, footageMissing: false, mainSource: {isStill: false}}))
    ];
    var app = {project: {activeItem: new CompItem({name: 'Main', width: 1920, height: 1080, pixelAspect: 1,
      frameRate: 30, frameDuration: 1 / 30, displayStartTime: 0, duration: 2, workAreaStart: 0,
      workAreaDuration: 2, numLayers: layers.length, markerProperty: null,
      layer: function (i) { return layers[i - 1]; }})}};
  `, context);
  vm.runInContext(read(join(root,'skills/roblox-game-dev/scripts/comp_audit.jsx')), context);
  const rows = context.written.trimEnd().split('\n');
  for (const line of ['comp\t0\tframeRate\t30', 'layer\t1\tmissingFootage\tfalse', 'layer\t1\ttimeRemap\tfalse',
    'layer\t1\tsourceFrameRate\t24', 'layer\t1\tframeRateMismatch\t24 vs 30', 'layer\t3\tsourceFrameRate\t30',
    'layer\t5\tframeRateMismatch\t29.97 vs 30']) assert(rows.includes(line), line);
  assert(!rows.some(line => /^layer\t2\t(sourceFrameRate|frameRateMismatch)/.test(line)));
  assert(!rows.some(line => /^layer\t[34]\tframeRateMismatch/.test(line)));
  assert.equal(rows.filter(line => line.includes('frameRateMismatch')).length, 2);
});

test('mesh audit counts topology and skin influences without Blender', {skip: !available('python3',['--version'])}, () => {
  const result = spawnSync('python3',['-I','-B',join(root,'tests/mesh_audit.py')],{encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
  assert.equal(result.stdout.trim(),'ok');
});

test('mesh report and overwrite protection', {skip: !available('blender',['--version'])}, t => {
  const report = join(temp(t),'mesh.json');
  const run = () => spawnSync('blender',['-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
    '--python',join(root,'skills/roblox-game-dev/scripts/blender_audit.py'),'--',report],{encoding:'utf8'});
  const result = run();
  assert.equal(result.status,0,result.stderr);
  const data = JSON.parse(read(report));
  assert(data.triangles > 0);
  assert.equal(data.triangles,data.meshes.reduce((sum,m)=>sum+m.triangles,0));
  for (const mesh of data.meshes) for (const key of ['ngons','loose_vertices','non_manifold_edges','max_influences','over_4_influences'])
    assert(Number.isInteger(mesh[key]) && mesh[key] >= 0, key);
  assert.notEqual(run().status,0);
});
