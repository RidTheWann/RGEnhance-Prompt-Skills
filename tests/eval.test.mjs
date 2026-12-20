import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {mkdtempSync, rmSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {grade} from '../skills/prompt-eval/scripts/grade.mjs';

const script = fileURLToPath(new URL('../skills/prompt-eval/scripts/grade.mjs', import.meta.url));
const single = (assertion, output, extra = {}) => grade(
  {name:'s', cases:[{id:'c', input:'x', assert:[assertion]}]},
  {runs:[{case:'c', variant:'v', output, ...extra}]}
).cases[0].variants.v;

test('each assertion type passes and fails on the right output', () => {
  const people = '{"items":[{"name":"a"},{"name":"b"}]}';
  const table = [
    [{type:'contains', value:'Paris'}, 'The capital is Paris.', true],
    [{type:'contains', value:'paris'}, 'The capital is Paris.', false],
    [{type:'contains', value:'paris', ignore_case:true}, 'The capital is Paris.', true],
    [{type:'not_contains', value:'As an AI'}, 'Sure.', true],
    [{type:'not_contains', value:'as an ai', ignore_case:true}, 'As an AI, I can help.', false],
    [{type:'regex', pattern:'^\\d{4}-\\d{2}-\\d{2}$'}, '2026-12-20', true],
    [{type:'regex', pattern:'^yes$', flags:'i'}, 'YES', true],
    [{type:'regex', pattern:'^yes$'}, 'YES', false],
    [{type:'not_regex', pattern:'\\bTODO\\b'}, 'Done.', true],
    [{type:'not_regex', pattern:'\\bTODO\\b'}, 'TODO later', false],
    [{type:'equals', value:'42'}, ' 42\n', true],
    [{type:'equals', value:'42'}, '42.0', false],
    [{type:'starts_with', value:'Dear'}, '  Dear team,', true],
    [{type:'starts_with', value:'Dear'}, 'Hi, Dear team', false],
    [{type:'ends_with', value:'Thanks.'}, 'Bye. Thanks.\n', true],
    [{type:'ends_with', value:'Thanks.'}, 'Thanks. Bye.', false],
    [{type:'max_chars', value:5}, '\u{1F600}'.repeat(5), true],
    [{type:'max_chars', value:4}, 'hello', false],
    [{type:'min_chars', value:3}, 'hi', false],
    [{type:'min_chars', value:2}, 'hi', true],
    [{type:'max_words', value:3}, 'one two  three', true],
    [{type:'max_words', value:2}, 'one two three', false],
    [{type:'max_lines', value:2}, 'a\nb\n', true],
    [{type:'max_lines', value:2}, 'a\nb\nc', false],
    [{type:'json'}, ' {"a":1}\n', true],
    [{type:'json'}, '```json\n{"a":1}\n```', false],
    [{type:'json_path', path:'items[1].name'}, people, true],
    [{type:'json_path', path:'items[1].name', value:'b'}, people, true],
    [{type:'json_path', path:'items[1].name', value:'a'}, people, false],
    [{type:'json_path', path:'items[2].name'}, people, false],
    [{type:'json_path', path:'a', value:{b:[1]}}, '{"a":{"b":[1]}}', true],
    [{type:'json_path', path:'a'}, 'not json', false],
    [{type:'one_of', values:['positive','negative']}, 'negative', true],
    [{type:'one_of', values:['positive','negative']}, 'mixed', false],
    [{type:'one_of', values:['Positive'], ignore_case:true}, 'positive\n', true]
  ];
  for (const [assertion, output, pass] of table) {
    const result = single(assertion, output);
    assert.equal(result.passed, pass ? 1 : 0, JSON.stringify([assertion, output]));
    if (!pass) assert.deepEqual(result.failures.map(f => [f.index, f.type]), [[0, assertion.type]]);
  }
});

test('judge assertions read the run judgments, and a missing judgment fails', () => {
  const assertion = {type:'judge', id:'helpful', min:4};
  assert.equal(single(assertion, 'x', {judgments:{helpful:4}}).passed, 1);
  assert.equal(single(assertion, 'x', {judgments:{helpful:3.5}}).passed, 0);
  const missing = single(assertion, 'x', {judgments:{other:5}});
  assert.equal(missing.passed, 0);
  assert.match(missing.failures[0].reason, /missing judgment helpful/);
});

test('variants report run and case pass rates per split, means and flaky cases', () => {
  const check = [{type:'contains', value:'ok'}];
  const suite = {name:'s', cases:[{id:'a', input:'1', assert:check}, {id:'b', input:'2', split:'holdout', assert:check}]};
  const report = grade(suite, {runs:[
    {case:'a', variant:'v1', output:'ok', tokens:10, ms:100},
    {case:'a', variant:'v1', output:'no', tokens:20, ms:300},
    {case:'b', variant:'v1', output:'ok', tokens:30},
    {case:'a', variant:'v2', output:'ok'}
  ]});
  assert.deepEqual(Object.keys(report.variants), ['v1', 'v2']);
  const v1 = report.variants.v1;
  assert.deepEqual([v1.runs, v1.passed_runs, v1.cases, v1.cases_passed, v1.tokens_mean, v1.ms_mean], [3, 2, 2, 1, 20, 200]);
  assert.equal(v1.pass_rate, 2 / 3);
  assert.deepEqual(v1.splits, {
    dev:{runs:2, passed_runs:1, pass_rate:0.5, cases:1, cases_passed:0},
    holdout:{runs:1, passed_runs:1, pass_rate:1, cases:1, cases_passed:1}
  });
  assert.equal('tokens_mean' in report.variants.v2, false);
  assert.deepEqual(report.flaky, [{case:'a', variant:'v1'}]);
  assert.deepEqual(report.cases.map(c => [c.id, c.split, Object.keys(c.variants)]), [['a', 'dev', ['v1', 'v2']], ['b', 'holdout', ['v1']]]);
  assert.equal('comparison' in report, false);
});

test('a baseline and candidate comparison counts wins, losses and ties with a sign test', () => {
  const cases = Array.from({length:10}, (_, i) => ({id:'c' + i, input:String(i), assert:[{type:'contains', value:'ok'}]}));
  const runs = cases.flatMap(({id}, i) => [
    {case:id, variant:'old', output:i >= 8 ? 'ok' : 'no'},
    {case:id, variant:'new', output:i === 8 ? 'no' : 'ok'}
  ]);
  assert.deepEqual(grade({name:'s', cases}, {runs}, {baseline:'old', candidate:'new'}).comparison, {
    baseline:'old', candidate:'new', wins:8, losses:1, ties:1,
    improvements:['c0', 'c1', 'c2', 'c3', 'c4', 'c5', 'c6', 'c7'], regressions:['c8'], sign_test_p:0.0390625
  });
  const even = grade({name:'s', cases}, {runs:runs.map(r => ({...r, output:'ok'}))}, {baseline:'old', candidate:'new'});
  assert.deepEqual([even.comparison.ties, even.comparison.sign_test_p], [10, 1]);
});

test('invalid suites, results and options are rejected', () => {
  const ok = {name:'s', cases:[{id:'c', input:'x', assert:[{type:'contains', value:'a'}]}]};
  const runs = {runs:[{case:'c', variant:'v', output:'a'}]};
  const bad = [
    [{...ok, cases:[{...ok.cases[0], expected:'a'}]}, runs, undefined, /unknown field expected/],
    [{...ok, cases:[{...ok.cases[0], assert:[{type:'regex', pattern:'('}]}]}, runs, undefined, /invalid regex/],
    [{...ok, cases:[{...ok.cases[0], assert:[{type:'fuzzy', value:'a'}]}]}, runs, undefined, /unknown assertion type/],
    [{...ok, cases:[ok.cases[0], ok.cases[0]]}, runs, undefined, /duplicate case/],
    [ok, {runs:[{case:'zzz', variant:'v', output:'a'}]}, undefined, /unknown case zzz/],
    [ok, {runs:[{case:'c', variant:'v', output:3}]}, undefined, /output/],
    [ok, runs, {baseline:'v'}, /baseline and candidate/],
    [ok, runs, {baseline:'v', candidate:'w'}, /unknown variant w/]
  ];
  for (const [suite, results, options, message] of bad) assert.throws(() => grade(suite, results, options), message);
});

test('CLI prints the report and fails only on regressions when asked', t => {
  const dir = mkdtempSync(join(tmpdir(), 'grade-'));
  t.after(() => rmSync(dir, {recursive:true, force:true}));
  const suite = {name:'s', cases:[{id:'c', input:'x', assert:[{type:'contains', value:'ok'}]}]};
  writeFileSync(join(dir, 'suite.json'), '\uFEFF' + JSON.stringify(suite));
  writeFileSync(join(dir, 'worse.json'), JSON.stringify({runs:[{case:'c', variant:'a', output:'ok'}, {case:'c', variant:'b', output:'no'}]}));
  writeFileSync(join(dir, 'bad.json'), JSON.stringify({runs:[{case:'nope', variant:'a', output:'ok'}]}));
  const run = (...args) => spawnSync(process.execPath, [script, ...args], {cwd:dir, encoding:'utf8'});
  const plain = run('suite.json', 'worse.json', '--baseline', 'a', '--candidate', 'b');
  assert.equal(plain.status, 0, plain.stderr);
  assert.deepEqual(JSON.parse(plain.stdout).comparison.regressions, ['c']);
  assert.equal(run('suite.json', 'worse.json', '--baseline', 'a', '--candidate', 'b', '--fail-on-regression').status, 1);
  assert.equal(run('suite.json', 'worse.json', '--baseline', 'b', '--candidate', 'a', '--fail-on-regression').status, 0);
  for (const args of [['suite.json', 'bad.json'], ['suite.json'], ['suite.json', 'missing.json'], ['suite.json', 'worse.json', '--baseline', 'a']]) {
    const failed = run(...args);
    assert.equal(failed.status, 2, args.join(' '));
    assert.equal(failed.stdout, '');
  }
});
