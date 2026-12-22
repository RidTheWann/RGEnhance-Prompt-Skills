import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = file => readFileSync(join(root,file),'utf8');
const load = name => JSON.parse(read('tests/evals/' + name + '.json'));
const suite = load('guidance-suite');
const results = load('guidance-results');
const VARIANTS = ['v3','v4'];

const design = read('docs/design.md');
const inTable = (...cells) => assert(design.includes('| ' + cells.join(' | ') + ' |'), cells.join(' | '));
const inText = text => assert(design.includes(text), text);

function graded(name, baseline, candidate) {
  const run = spawnSync(process.execPath, [join(root,'skills/prompt-eval/scripts/grade.mjs'), join(root,`tests/evals/${name}-suite.json`),
    join(root,`tests/evals/${name}-results.json`), '--baseline', baseline, '--candidate', candidate], {encoding:'utf8'});
  assert.equal(run.status, 0, run.stderr);
  return JSON.parse(run.stdout);
}

// Two-sided exact sign test, ties left out.
function signTest(a, b) {
  let term = 1, sum = 0;
  for (let i = 0; i <= Math.min(a, b); i++) { sum += term; term = term * (a + b - i) / (i + 1); }
  return Math.min(1, 2 * sum / 2 ** (a + b));
}

test('every case has one judged run per variant and a recorded judge order', () => {
  const ids = suite.cases.map(c => c.id);
  for (const id of ids) for (const variant of VARIANTS) {
    const runs = results.runs.filter(r => r.case === id && r.variant === variant);
    assert.equal(runs.length, 1, id + ' ' + variant);
    const {fit, correct, preferred} = runs[0].judgments;
    assert(Number.isInteger(fit) && Number.isInteger(correct) && [0,0.5,1].includes(preferred), id);
  }
  assert.equal(results.runs.length, ids.length * VARIANTS.length);
  assert.deepEqual(Object.keys(results.meta.judge_order).sort(), [...ids].sort());
  for (const id of ids) {
    const total = results.runs.filter(r => r.case === id).reduce((sum, r) => sum + r.judgments.preferred, 0);
    assert.equal(total, 1, id + ' preferences add up to one decision');
  }
});

test('the design notes quote the graded A/B summary', () => {
  const report = graded('guidance','v3','v4');
  const of = (v, split) => {
    const part = split ? report.variants[v].splits[split] : report.variants[v];
    return part.cases_passed + ' of ' + part.cases;
  };
  const mean = (v, key) => (results.runs.filter(r => r.variant === v)
    .reduce((sum, r) => sum + r.judgments[key], 0) / suite.cases.length).toFixed(2);
  const preferred = v => results.runs.filter(r => r.variant === v && r.judgments.preferred === 1).length;
  const ties = suite.cases.length - preferred('v3') - preferred('v4');
  const {wins, losses, ties: same, sign_test_p} = report.comparison;
  const rows = [
    ['Cases passed', of('v3'), of('v4')],
    ['Holdout cases passed', of('v3','holdout'), of('v4','holdout')],
    ['Mean fit (1 to 5)', mean('v3','fit'), mean('v4','fit')],
    ['Mean correctness (1 to 5)', mean('v3','correct'), mean('v4','correct')],
    ['Preferred by the judge', String(preferred('v3')), String(preferred('v4'))]
  ];
  for (const row of rows) inTable(...row);
  inText(`${wins} win, ${losses} losses and ${same} ties on the pass criteria (two-sided sign test p = ${sign_test_p.toFixed(2)}), and ${ties} judge ties`);
});

test('a task given to the enhancer comes back as work, and the design notes quote how often', () => {
  const {runs} = load('routes-results');
  const tasks = /^(?:cmd-(?:build|fix|ask|write)|enhance-my-prompt)\.(small|mid|large)$/;
  const score = (variant, keep) => {
    const of = runs.filter(r => r.variant === variant && keep(r.case));
    return of.filter(r => r.judgments.delivered === 1).length + ' of ' + of.length;
  };
  for (const [size, label] of [['small','Small'],['mid','Mid-size'],['large','Large']])
    inTable(label, ...['v4','v5'].map(v => score(v, id => tasks.exec(id)?.[1] === size)));
  inText(`in ${score('v4-check', () => true)} runs`);
  const given = /^(?:role|template)/, ruled = /^(?:declined|data)-/;
  const texts = runs.filter(r => r.case.startsWith('text-')), drafts = runs.filter(r => r.variant === 'v5-draft' && given.test(r.case));
  inText(`in ${score('v5', id => !tasks.test(id) && !ruled.test(id) && !/^(?:text|complaint)-/.test(id))} runs`);
  inText(`in ${texts.filter(r => r.judgments.left_alone === 1).length} of ${texts.length} runs`);
  inText(`${drafts.filter(r => r.judgments.delivered === 0).length} of these ${drafts.length} runs`);
  const [before, after] = ['v5-draft','v5'].map(v => group => score(v, id => group.test(id)));
  inText(`in ${before(/^complaint-file/)} runs without the cue and in ${after(/^complaint-file/)} with it`);
  for (const group of [/^complaint-text/,ruled]) {
    assert.equal(before(group), after(group));
    inText(`(${after(group)})`);
  }
  const {variants, comparison} = graded('routes','v4','v5');
  assert.equal(variants.v5.passed_runs, variants.v5.runs);
  assert.deepEqual(comparison.regressions, []);
});

test('the check at the end of the turn sends back every recorded prompt and leaves every other reply alone', async t => {
  const hook = name => import(pathToFileURL(join(root,'hooks',name)).href);
  const {readMessage} = await hook('message.mjs'), {remember, shouldContinue} = await hook('guard.mjs');
  const env = {CLAUDE_PLUGIN_DATA:mkdtempSync(join(tmpdir(),'rg replies '))};
  t.after(() => rmSync(env.CLAUDE_PLUGIN_DATA, {recursive:true, force:true}));
  let back = 0, alone = 0;
  for (const name of ['routes','work','guidance']) {
    const inputs = new Map(load(name + '-suite').cases.map(c => [c.id, typeof c.input === 'string' ? {message:c.input} : c.input]));
    for (const [at, run] of load(name + '-results').runs.entries()) {
      const {message, permission_mode = 'default'} = inputs.get(run.case);
      const record = {session_id:name + at, permission_mode};
      for (const prompt of [message].flat()) remember({...record, prompt}, readMessage({...record, prompt}), env);
      const handedBack = run.variant === 'v4' && run.judgments.delivered === 0;
      const sent = shouldContinue({...record, stop_hook_active:false, last_assistant_message:run.output}, env);
      assert.equal(sent, handedBack, [name, run.case, run.variant].join(' '));
      if (handedBack) back++; else alone++;
    }
  }
  inText(`sends all ${back} of those replies back to work and leaves the other ${alone} alone`);
});

test('the design notes quote the comparison on ordinary work', () => {
  const work = load('work-suite'), {meta, runs} = load('work-results');
  const report = graded('work','v4','v5');
  const splitOf = new Map(work.cases.map(c => [c.id, c.split]));
  const of = (v, key, split) => runs.filter(r => r.variant === v && (!split || splitOf.get(r.case) === split)).map(r => r.judgments[key]);
  const mean = list => (list.reduce((sum, x) => sum + x, 0) / list.length).toFixed(2);
  const wins = (v, judge, split) => of(v, 'preferred_' + judge, split).filter(x => x === 1).length;
  const passed = (v, split) => { const part = split ? report.variants[v].splits[split] : report.variants[v]; return part.cases_passed + ' of ' + part.cases; };
  const both = ['v4','v5'];
  for (const id of splitOf.keys()) {
    for (const v of both) assert.equal(runs.filter(r => r.case === id && r.variant === v).length, 1, id + ' ' + v);
    for (const judge of ['large','mid']) {
      assert(both.includes(meta.judge_order[id][judge]) && meta.judge_reasons[id][judge], id + ' ' + judge);
      assert.equal(runs.filter(r => r.case === id).reduce((sum, r) => sum + r.judgments['preferred_' + judge], 0), 1, id + ' ' + judge);
    }
  }
  inTable('Pass every hidden check', ...both.map(v => passed(v)));
  inTable('Pass every hidden check, holdout', ...both.map(v => passed(v,'holdout')));
  for (const [judge, label] of [['large','large'],['mid','mid-size']]) {
    inTable(`Preferred by the ${label} judge`, ...both.map(v => wins(v, judge)));
    inTable(`Preferred by the ${label} judge, holdout`, ...both.map(v => wins(v, judge, 'holdout')));
  }
  for (const [key, label] of [['fit','fit'],['craft','craft']])
    inTable(`Mean ${label}, both judges (1 to 5)`, ...both.map(v => mean([...of(v, key + '_large'), ...of(v, key + '_mid')])));
  const {wins:better, losses, ties, sign_test_p} = report.comparison;
  inText(`${better} wins, ${losses} losses and ${ties} ties on the hidden checks (two-sided sign test p = ${sign_test_p.toFixed(2)})`);
  const p = judge => signTest(wins('v4', judge), wins('v5', judge)).toFixed(2);
  inText(`p = ${p('large')} for the large judge and ${p('mid')} for the mid-size judge`);
  const more = size => Math.round((meta.mean_cost_usd[size].v5 / meta.mean_cost_usd[size].v4 - 1) * 100);
  inText(`${more('small')} percent more on the small model and ${more('mid')} percent more on the mid-size model`);
});
