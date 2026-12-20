import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

function expect(ok, message) {
  if (!ok) throw Error(message);
}
function record(value, fields, label) {
  expect(value && typeof value === 'object' && !Array.isArray(value), label + ' must be an object');
  for (const field of Object.keys(value)) expect(fields.includes(field), label + ' unknown field ' + field);
}
function text(value, label) {
  expect(typeof value === 'string' && value.length && value.trim() === value, label + ' needs trimmed text');
}
function list(value, label, required = false) {
  expect(Array.isArray(value) && (!required || value.length), label + ' needs ' + (required ? 'a nonempty ' : 'an ') + 'array');
}
function keys(values, label, required = false, resource = false) {
  list(values, label, required);
  const seen = new Set();
  for (const value of values) {
    text(value, label);
    const valid = resource ? value.split('/').every(s => /^[a-z0-9][a-z0-9._-]*$/.test(s))
      : /^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(value);
    expect(valid, label + ' invalid key ' + value);
    expect(!seen.has(value), label + ' duplicate ' + value);
    seen.add(value);
  }
}
function index(items, fields, label) {
  list(items, label, true);
  for (const item of items) record(item, fields, label);
  keys(items.map(item => item.id), label);
  return new Map(items.map(item => [item.id, item]));
}

function inspectEvidence(task, requirements, revision) {
  const rows = task.evidence === undefined ? [] : task.evidence;
  list(rows, task.id + ' evidence');
  const byCheck = new Map();
  for (const row of rows) {
    record(row, ['check','result','revision','environment','observed'], task.id + ' evidence');
    expect(task.checks.includes(row.check), task.id + ' unassigned observation ' + row.check);
    expect(!byCheck.has(row.check), task.id + ' duplicate observation ' + row.check);
    expect(['pass','fail','skipped','blocked'].includes(row.result), task.id + ' invalid result');
    for (const field of ['revision','environment','observed']) text(row[field], task.id + ' ' + field);
    byCheck.set(row.check, row);
  }
  const issues = [];
  for (const check of task.checks) {
    const row = byCheck.get(check);
    const reason = !row ? 'missing'
      : row.revision !== revision ? 'stale'
      : row.environment !== requirements.get(check).environment ? 'wrong environment'
      : row.result !== 'pass' ? row.result : null;
    if (reason) issues.push({check, reason});
  }
  return issues;
}

// Only walk dependency edges after validating every task, regardless of input order.
function evaluate(tasks, issues) {
  const dependents = new Map();
  const missing = new Map();
  const queue = [];
  for (const task of tasks.values()) {
    missing.set(task.id, task.needs.length);
    if (!task.needs.length) queue.push(task);
    for (const dep of task.needs) {
      expect(tasks.has(dep), task.id + ' unknown dependency ' + dep);
      if (!dependents.has(dep)) dependents.set(dep, []);
      dependents.get(dep).push(task);
    }
  }
  const verified = new Set();
  for (const task of queue) {
    if (task.status === 'done' && !issues.get(task.id).length && task.needs.every(id => verified.has(id))) {
      verified.add(task.id);
    }
    for (const next of dependents.get(task.id) ?? []) {
      const count = missing.get(next.id) - 1;
      missing.set(next.id, count);
      if (!count) queue.push(next);
    }
  }
  if (queue.length !== tasks.size) {
    let id = [...missing].find(([,count]) => count > 0)[0];
    const path = new Map();
    while (!path.has(id)) {
      path.set(id, path.size);
      id = tasks.get(id).needs.find(key => missing.get(key));
    }
    throw Error('Dependency cycle: ' + [...path.keys()].slice(path.get(id)).concat(id).join(' -> '));
  }
  return {verified, order:queue};
}

// Equal keys and parent paths overlap; the deeper key names the shared resource.
function overlap(a, b) {
  const shared = new Set();
  for (const x of a.writes) for (const y of b.writes) {
    if (x === y || x.startsWith(y + '/')) shared.add(x);
    else if (y.startsWith(x + '/')) shared.add(y);
  }
  return [...shared];
}

function conflicts(candidates) {
  const pairs = [];
  for (const [i, a] of candidates.entries()) {
    for (let j = i + 1; j < candidates.length; j++) {
      const resources = overlap(a, candidates[j]);
      if (resources.length) pairs.push({tasks:[a.id, candidates[j].id], resources});
    }
  }
  return pairs;
}

// Order the unverified work. Tasks held by a blocked task wait for the blocker and are left out.
// Each dependency level becomes batches with disjoint write scopes: active work first, then the
// tasks the most remaining work depends on, then input order.
function schedule(tasks, order, verified) {
  const level = new Map();
  const held = new Set();
  for (const task of order) {
    if (verified.has(task.id)) continue;
    if (task.status === 'blocked' || task.needs.some(id => held.has(id))) held.add(task.id);
    else level.set(task.id, 1 + Math.max(-1, ...task.needs.filter(id => level.has(id)).map(id => level.get(id))));
  }
  const below = new Map([...level.keys()].map(id => [id, new Set()]));
  for (const task of [...order].reverse()) {
    if (!level.has(task.id)) continue;
    for (const id of task.needs.filter(id => level.has(id))) {
      below.get(id).add(task.id);
      for (const later of below.get(task.id)) below.get(id).add(later);
    }
  }
  const rank = new Map([...tasks.keys()].map((id, i) => [id, i]));
  const first = (a, b) => (b.status === 'active') - (a.status === 'active')
    || below.get(b.id).size - below.get(a.id).size || rank.get(a.id) - rank.get(b.id);
  const levels = [];
  for (const [id, n] of level) (levels[n] ??= []).push(tasks.get(id));
  const waves = [];
  for (const group of levels) {
    const batches = [];
    for (const task of group.sort(first)) {
      const batch = batches.find(batch => batch.every(other => !overlap(task, other).length));
      if (batch) batch.push(task);
      else batches.push([task]);
    }
    waves.push(...batches.map(batch => batch.map(task => task.id)));
  }
  const writers = [...tasks.values()].filter(task => task.status === 'active');
  const startable = (levels[0] ?? []).filter(task => task.status !== 'active'
    && writers.every(writer => !overlap(task, writer).length));
  return {waves, next:startable.sort(first)[0]?.id ?? null};
}

export function checkPlan(plan, revision) {
  record(plan, ['revision','tasks','requirements'], 'plan');
  text(plan.revision, 'plan revision');
  if (revision === undefined) revision = plan.revision;
  text(revision, 'current revision');
  const requirements = index(plan.requirements, ['id','expect','environment'], 'requirements');
  const tasks = index(plan.tasks, ['id','outcome','needs','writes','checks','status','reason','evidence'], 'tasks');
  for (const req of requirements.values()) {
    text(req.expect, req.id + ' expectation');
    text(req.environment, req.id + ' environment');
  }
  const coverage = new Set();
  const issues = new Map();
  for (const task of tasks.values()) {
    const id = task.id;
    text(task.outcome, id + ' outcome');
    keys(task.needs, id + ' needs');
    keys(task.writes, id + ' writes', false, true);
    keys(task.checks, id + ' checks', true);
    for (const check of task.checks) {
      expect(requirements.has(check), id + ' unknown check ' + check);
      coverage.add(check);
    }
    expect([undefined,'pending','active','blocked','done'].includes(task.status), id + ' invalid status');
    if (task.status === 'blocked' || task.reason !== undefined) text(task.reason, id + ' reason');
    issues.set(id, inspectEvidence(task, requirements, revision));
  }
  for (const id of requirements.keys()) expect(coverage.has(id), 'Unassigned requirement ' + id);
  const {verified, order} = evaluate(tasks, issues);
  const result = {revision, complete:verified.size === tasks.size, verified:[], ready:[], active:[],
    blocked:[], waiting:[], recheck:[]};
  const candidates = [];
  for (const task of tasks.values()) {
    const {id, status, reason} = task;
    const on = task.needs.filter(dep => !verified.has(dep));
    if (status === 'blocked') result.blocked.push({id, reason});
    else if (on.length) result.waiting.push({id, on});
    else if (verified.has(id)) result.verified.push(id);
    else if (status === 'done') result.recheck.push({id, checks:issues.get(id)});
    else if (status === 'active') result.active.push(id);
    else result.ready.push(id);
    if (status === 'active' || (!on.length && (status === undefined || status === 'pending'))) candidates.push(task);
  }
  return {...result, conflicts:conflicts(candidates), ...schedule(tasks, order, verified)};
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  try {
    const {values, positionals} = parseArgs({allowPositionals:true, options:{
      revision:{type:'string'}, complete:{type:'boolean'}, help:{type:'boolean'}
    }});
    const usage = 'node check_plan.mjs FILE [--revision BUILD] [--complete]';
    if (values.help) console.log(usage);
    else {
      expect(positionals.length === 1, usage);
      const plan = JSON.parse(readFileSync(positionals[0], 'utf8').replace(/^\uFEFF/, ''));
      const result = checkPlan(plan, values.revision);
      console.log(JSON.stringify(result, null, 2));
      if (values.complete && !result.complete) process.exitCode = 1;
    }
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
