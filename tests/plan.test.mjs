import assert from 'node:assert/strict';
import {test} from 'node:test';
import {spawnSync} from 'node:child_process';
import {readFileSync, writeFileSync, mkdtempSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {checkPlan} from '../skills/roblox-execute/scripts/check_plan.mjs';

const script = fileURLToPath(new URL('../skills/roblox-execute/scripts/check_plan.mjs', import.meta.url));
const task = (id, needs = [], writes = []) => ({id, outcome:id, needs, writes, checks:[id]});
function plan(...tasks) {
  return {revision:'v2', tasks, requirements:tasks.map(({id}) => ({id, expect:id, environment:'unit'}))};
}
function done(t) {
  return {...t, status:'done', evidence:t.checks.map(check => ({
    check, result:'pass', revision:'v2', environment:'unit', observed:'1'
  }))};
}

test('out of order tasks separate runnable, blocked, active, waiting and verified work', () => {
  const input = plan(task('d',['a','b','c']), {...task('b'),status:'blocked',reason:'access'},
    done(task('a')), {...task('c',['a']),status:'active'},task('e',['a']));
  const r = checkPlan(input);
  assert.deepEqual(r.ready,['e']);
  assert.deepEqual(r.blocked,[{id:'b',reason:'access'}]);
  assert.deepEqual(r.active,['c']);
  assert.deepEqual(r.waiting,[{id:'d',on:['b','c']}]);
  assert.deepEqual(r.verified,['a']);
  assert.equal(r.complete,false);
});

test('a failed or stale observation holds dependent tasks even if all are marked done', () => {
  for (const change of [{revision:'v1'}, {environment:'solo'}, {result:'fail'}, {result:'skipped'}, {result:'blocked'}]) {
    const input = plan(done(task('c',['b'])),done(task('a')),done(task('b',['a'])));
    Object.assign(input.tasks[1].evidence[0],change);
    const result = checkPlan(input);
    assert.deepEqual(result.recheck.map(x=>x.id),['a']);
    assert.deepEqual(result.waiting,[{id:'c',on:['b']},{id:'b',on:['a']}]);
    assert.equal(result.complete,false);
    assert.deepEqual(result.verified,[]);
  }
});

test('all required checks must pass per task on the selected build', () => {
  const input = plan(done(task('a')),done(task('b',['a'])));
  assert.equal(checkPlan(input).complete,true);
  assert.equal(checkPlan(input,'v3').complete,false);
  input.tasks[1].checks.push('a');
  assert.deepEqual(checkPlan(input).recheck,[{id:'b',checks:[{check:'a',reason:'missing'}]}]);
  input.tasks[1].evidence.push(input.tasks[0].evidence[0]);
  assert.equal(checkPlan(input).complete,true);
  delete input.tasks[0].evidence;
  assert.equal(checkPlan(input).complete,false);
});

test('write conflicts detect exact and nested resource keys only for concurrent candidates', () => {
  const input = plan(task('a',[],['studio/rig']),task('b',[],['studio/rig/arm']),
    task('c',[],['studio/rigs']),task('d',['a'],['studio/rig']),{...task('e',[],['studio/rig']),status:'active'});
  assert.deepEqual(checkPlan(input).conflicts.map(c=>c.tasks),[['a','b'],['a','e'],['b','e']]);
});

test('malformed dependency graphs cannot appear ready', () => {
  assert.throws(()=>checkPlan(plan(task('a',['x']))),/unknown.*x/i);
  assert.throws(()=>checkPlan(plan(task('a',['a']))),/cycle/i);
  assert.throws(()=>checkPlan(plan(task('a',['b']),task('b',['a']),task('c',['a']))),/cycle/i);
  const duplicate = plan(task('a'));
  duplicate.tasks.push(task('a'));
  assert.throws(()=>checkPlan(duplicate),/duplicate/i);
  const orphan = plan(task('a'),task('b'));
  orphan.tasks.pop();
  assert.throws(()=>checkPlan(orphan),/unassigned.*b/i);
});

test('reject ambiguous or malformed input instead of guessing', () => {
  const invalid = [
    p=>p.tasks=[],p=>p.requirements.push(p.requirements[0]),p=>p.revision=' ',
    p=>p.tasks[0].needs=['b','b'],p=>p.tasks[0].writes=['../a'],p=>p.tasks[0].writes=['a//b'],
    p=>p.tasks[0].needs=null,p=>p.tasks[0].status='blocked',p=>p.tasks[0].status='complete',
    p=>p.tasks[0].checks=['x'],p=>p.tasks[0].checks=[],p=>p.tasks[0].need=['b'],
    p=>p.tasks[0].evidence.push(p.tasks[0].evidence[0]),p=>p.tasks[0].evidence[0].check='b',
    p=>p.tasks[0].evidence[0].observed=' ',p=>p.tasks[0].evidence[0].result='ok'
  ];
  for (const edit of invalid) {
    const input = plan(done(task('a')),task('b'));
    edit(input);
    assert.throws(()=>checkPlan(input), undefined, String(edit));
  }
});

test('CLI checks only its input, with separate exit codes for incomplete and invalid plans', t => {
  const dir = mkdtempSync(join(tmpdir(),'plan test '));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const file = join(dir,'plan.json');
  const run = (...args)=>spawnSync(process.execPath,[script,file,...args],{encoding:'utf8',cwd:dir});
  const source = JSON.stringify(plan(done(task('a'))));
  writeFileSync(file,source);
  assert.equal(run('--complete').status,0);
  assert.equal(run('--complete','--revision','v3').status,1);
  assert.equal(JSON.parse(run('--revision','v3').stdout).complete,false);
  assert.equal(run('--revision','v3').status,0);
  assert.equal(readFileSync(file,'utf8'),source);
  writeFileSync(file,'{');
  assert.equal(run().status,2);
  assert.equal(run('--wrong').status,2);
});

test('waves order a diamond by dependency level and next takes the task most work depends on', () => {
  const input = plan(task('x'), task('d',['b','c']), task('c',['a']), task('b',['a']), task('a'));
  let r = checkPlan(input);
  assert.deepEqual(r.waves, [['a','x'],['c','b'],['d']]);
  assert.equal(r.next, 'a');
  input.tasks[4] = done(input.tasks[4]);
  r = checkPlan(input);
  assert.deepEqual(r.waves, [['c','b','x'],['d']]);
  assert.equal(r.next, 'c');
});

test('write conflicts split a level into batches, active work first, and next avoids active writers', () => {
  const input = plan(task('a',[],['studio/rig']), task('b',[],['studio/rig/arm']), task('c',[],['ui']),
    {...task('e',[],['studio/rig']),status:'active'}, task('f',['a']), task('h',['a']));
  let r = checkPlan(input);
  assert.deepEqual(r.waves, [['e','c'],['a'],['b'],['f','h']]);
  assert.equal(r.next, 'c');
  input.tasks[3] = done(input.tasks[3]);
  r = checkPlan(input);
  assert.deepEqual(r.waves, [['a','c'],['b'],['f','h']]);
  assert.equal(r.next, 'a');
});

test('work behind a blocked task stays out of waves and does not raise next', () => {
  const input = plan({...task('b'),status:'blocked',reason:'access'}, task('y'), task('a'),
    task('c',['b']), task('d',['c']), task('z1',['y','b']), task('z2',['y','b']), task('e',['a']));
  const r = checkPlan(input);
  assert.deepEqual(r.waves, [['a','y'],['e']]);
  assert.equal(r.next, 'a');
});

test('next can be a completed task to recheck and is null when nothing can start', () => {
  let r = checkPlan(plan(task('c'), done(task('a')), task('b',['a'])), 'v3');
  assert.deepEqual(r.recheck.map(x => x.id), ['a']);
  assert.deepEqual(r.waves, [['a','c'],['b']]);
  assert.equal(r.next, 'a');
  r = checkPlan(plan({...task('a'),status:'active'}, task('b',['a'])));
  assert.deepEqual([r.waves, r.next], [[['a'],['b']], null]);
  r = checkPlan(plan(done(task('a'))));
  assert.deepEqual([r.waves, r.next], [[], null]);
});

test('waves and next extend the earlier report without changing it', () => {
  const failed = done(task('g'));
  failed.evidence[0].result = 'fail';
  const input = plan(task('d',['a','b','c'],['ui/hud']), {...task('b'),status:'blocked',reason:'access'},
    done(task('a')), {...task('c',['a'],['studio/rig']),status:'active'}, task('e',['a'],['studio/rig/arm']),
    task('f',[],['ui']), failed);
  const r = checkPlan(input);
  assert.deepEqual(Object.keys(r), ['revision','complete','verified','ready','active','blocked','waiting',
    'recheck','conflicts','waves','next']);
  assert.deepEqual(r, {revision:'v2', complete:false, verified:['a'], ready:['e','f'], active:['c'],
    blocked:[{id:'b',reason:'access'}], waiting:[{id:'d',on:['b','c']}],
    recheck:[{id:'g',checks:[{check:'g',reason:'fail'}]}],
    conflicts:[{tasks:['c','e'],resources:['studio/rig/arm']}],
    waves:[['c','f','g'],['e']], next:'f'});
});
