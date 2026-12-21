import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = file => readFileSync(join(root,file),'utf8');
const suite = JSON.parse(read('tests/evals/guidance-suite.json'));
const results = JSON.parse(read('tests/evals/guidance-results.json'));
const VARIANTS = ['v3','v4'];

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
  const run = spawnSync(process.execPath, [join(root,'skills/prompt-eval/scripts/grade.mjs'),
    join(root,'tests/evals/guidance-suite.json'), join(root,'tests/evals/guidance-results.json'),
    '--baseline','v3','--candidate','v4'], {encoding:'utf8'});
  assert.equal(run.status, 0, run.stderr);
  const report = JSON.parse(run.stdout);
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
  const design = read('docs/design.md');
  for (const row of rows) assert(design.includes('| ' + row.join(' | ') + ' |'), row[0]);
  const line = `${wins} win, ${losses} losses and ${same} ties on the pass criteria (two-sided sign test p = ${sign_test_p.toFixed(2)}), and ${ties} judge ties`;
  assert(design.includes(line), line);
});
