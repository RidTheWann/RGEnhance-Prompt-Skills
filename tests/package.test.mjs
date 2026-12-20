import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join, resolve, sep} from 'node:path';
import {fileURLToPath} from 'node:url';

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

test('mesh report and overwrite protection', {skip: !available('blender',['--version'])}, t => {
  const report = join(temp(t),'mesh.json');
  const run = () => spawnSync('blender',['-b','--factory-startup','--disable-autoexec','--python-exit-code','1',
    '--python',join(root,'skills/roblox-game-dev/scripts/blender_audit.py'),'--',report],{encoding:'utf8'});
  const result = run();
  assert.equal(result.status,0,result.stderr);
  const data = JSON.parse(read(report));
  assert(data.triangles > 0);
  assert.equal(data.triangles,data.meshes.reduce((sum,m)=>sum+m.triangles,0));
  assert.notEqual(run().status,0);
});
