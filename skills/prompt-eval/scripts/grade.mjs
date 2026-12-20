// Grades recorded prompt runs against a suite of cases and assertions, and compares two variants.
// CLI: node grade.mjs SUITE RESULTS [--baseline A --candidate B] [--fail-on-regression]
// Prints a JSON report. Exit 1 only with --fail-on-regression when the candidate regresses; 2 on invalid input.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {isDeepStrictEqual, parseArgs} from 'node:util';

const NAME = /^[A-Za-z0-9][\w.-]*$/;
const SPLITS = ['dev', 'holdout'];
const TEXT = ['value', 'ignore_case'];
const TYPES = {
  contains:TEXT, not_contains:TEXT, equals:TEXT, starts_with:TEXT, ends_with:TEXT,
  regex:['pattern', 'flags'], not_regex:['pattern', 'flags'],
  max_chars:['value'], min_chars:['value'], max_words:['value'], max_lines:['value'],
  json:[], json_path:['path', 'value'], one_of:['values', 'ignore_case'], judge:['id', 'min']
};

function expect(ok, message) {
  if (!ok) throw Error(message);
}
function record(value, fields, label) {
  expect(value && typeof value === 'object' && !Array.isArray(value), label + ' must be an object');
  for (const key of Object.keys(value)) expect(fields.includes(key), label + ' has unknown field ' + key);
}
function name(value, label) {
  expect(typeof value === 'string' && NAME.test(value), label + ' needs a name of letters, digits, ".", "_" or "-"');
}
function amount(value, label) {
  expect(typeof value === 'number' && Number.isFinite(value) && value >= 0, label + ' needs a non-negative number');
}

function parsePath(path, label) {
  expect(typeof path === 'string' && path.length > 0, label + ' needs a path');
  const steps = [];
  const step = /(?:^|\.)([^.[\]]+)|\[(\d+)\]/y;
  while (step.lastIndex < path.length) {
    const at = step.lastIndex;
    const match = step.exec(path);
    expect(match && match.index === at, label + ' has an invalid path ' + path);
    steps.push(match[1] !== undefined ? {key:match[1]} : {index:Number(match[2])});
  }
  return steps;
}

function quote(text) {
  return JSON.stringify(text.length > 60 ? text.slice(0, 57) + '...' : text);
}

// Validates one assertion and returns a function (output, run) -> null when it passes, or the reason.
function compile(assertion, label) {
  expect(assertion && typeof assertion === 'object' && !Array.isArray(assertion), label + ' must be an object');
  const {type} = assertion;
  expect(typeof type === 'string' && Object.hasOwn(TYPES, type), label + ' has unknown assertion type ' + type);
  record(assertion, ['type', ...TYPES[type]], label);
  if (TYPES[type] === TEXT || type === 'one_of')
    expect(assertion.ignore_case === undefined || typeof assertion.ignore_case === 'boolean', label + ' ignore_case must be boolean');
  const fold = text => assertion.ignore_case ? text.toLowerCase() : text;
  const value = assertion.value;
  if (TYPES[type] === TEXT) {
    expect(typeof value === 'string' && (type === 'equals' || value.length > 0), label + ' needs a text value');
    const want = fold(value);
    if (type === 'contains') return out => fold(out).includes(want) ? null : 'missing ' + quote(value);
    if (type === 'not_contains') return out => fold(out).includes(want) ? 'contains ' + quote(value) : null;
    if (type === 'equals') return out => fold(out.trim()) === want.trim() ? null : 'differs from ' + quote(value);
    if (type === 'starts_with') return out => fold(out.trimStart()).startsWith(want) ? null : 'does not start with ' + quote(value);
    return out => fold(out.trimEnd()).endsWith(want) ? null : 'does not end with ' + quote(value);
  }
  if (type === 'regex' || type === 'not_regex') {
    const flags = assertion.flags ?? '';
    expect(typeof assertion.pattern === 'string' && assertion.pattern.length > 0, label + ' needs a pattern');
    expect(typeof flags === 'string' && /^[imsu]*$/.test(flags) && new Set(flags).size === flags.length,
      label + ' flags may only use i, m, s and u once each');
    let pattern;
    try {
      pattern = new RegExp(assertion.pattern, flags);
    } catch {
      throw Error(label + ' has an invalid regex ' + assertion.pattern);
    }
    const shown = '/' + assertion.pattern + '/' + flags;
    return type === 'regex' ? out => pattern.test(out) ? null : 'no match for ' + shown
      : out => pattern.test(out) ? 'matches ' + shown : null;
  }
  if (type.startsWith('max_') || type === 'min_chars') {
    expect(Number.isInteger(value) && value >= 0, label + ' needs a non-negative integer value');
    const measure = {
      max_chars:out => [...out].length, min_chars:out => [...out].length,
      max_words:out => out.trim().split(/\s+/).filter(Boolean).length,
      max_lines:out => out.trim() ? out.trim().split(/\r\n|\r|\n/).length : 0
    }[type];
    const unit = type.split('_')[1];
    return type === 'min_chars' ? out => measure(out) >= value ? null : measure(out) + ' chars, under ' + value
      : out => measure(out) <= value ? null : measure(out) + ' ' + unit + ', over ' + value;
  }
  if (type === 'json' || type === 'json_path') {
    const steps = type === 'json_path' ? parsePath(assertion.path, label) : [];
    return out => {
      let current;
      try {
        current = JSON.parse(out.trim());
      } catch {
        return 'not valid JSON';
      }
      for (const step of steps) {
        const found = step.key !== undefined
          ? current && typeof current === 'object' && !Array.isArray(current) && Object.hasOwn(current, step.key)
          : Array.isArray(current) && step.index < current.length;
        if (!found) return 'path ' + assertion.path + ' missing';
        current = step.key !== undefined ? current[step.key] : current[step.index];
      }
      if (type === 'json_path' && 'value' in assertion && !isDeepStrictEqual(current, value))
        return 'path ' + assertion.path + ' has a different value';
      return null;
    };
  }
  if (type === 'one_of') {
    const values = assertion.values;
    expect(Array.isArray(values) && values.length > 0 && values.every(v => typeof v === 'string'), label + ' needs a list of texts');
    const allowed = values.map(fold);
    return out => allowed.includes(fold(out.trim())) ? null : 'not one of ' + quote(values.join(', '));
  }
  name(assertion.id, label + ' judge id');
  expect(typeof assertion.min === 'number' && Number.isFinite(assertion.min), label + ' needs a numeric min');
  return (out, run) => {
    const score = run.judgments?.[assertion.id];
    if (typeof score !== 'number') return 'missing judgment ' + assertion.id;
    return score >= assertion.min ? null : 'judgment ' + assertion.id + ' ' + score + ' below ' + assertion.min;
  };
}

function readSuite(suite) {
  record(suite, ['name', 'description', 'cases'], 'suite');
  expect(typeof suite.name === 'string' && suite.name.trim(), 'suite needs a name');
  expect(suite.description === undefined || typeof suite.description === 'string', 'suite description must be text');
  expect(Array.isArray(suite.cases) && suite.cases.length > 0, 'suite needs a nonempty cases array');
  const cases = new Map();
  for (const item of suite.cases) {
    record(item, ['id', 'input', 'split', 'note', 'assert'], 'case');
    name(item.id, 'case id');
    expect(!cases.has(item.id), 'duplicate case ' + item.id);
    expect(item.input !== undefined, 'case ' + item.id + ' needs an input');
    expect(item.split === undefined || SPLITS.includes(item.split), 'case ' + item.id + ' split must be dev or holdout');
    expect(item.note === undefined || typeof item.note === 'string', 'case ' + item.id + ' note must be text');
    expect(Array.isArray(item.assert) && item.assert.length > 0, 'case ' + item.id + ' needs a nonempty assert array');
    const checks = item.assert.map((a, i) => ({type:a?.type, test:compile(a, 'case ' + item.id + ' assertion ' + i)}));
    cases.set(item.id, {id:item.id, split:item.split ?? 'dev', checks});
  }
  return cases;
}

function readRuns(results, cases) {
  record(results, ['runs', 'meta'], 'results');
  expect(Array.isArray(results.runs), 'results need a runs array');
  expect(results.meta === undefined || (results.meta && typeof results.meta === 'object' && !Array.isArray(results.meta)),
    'results meta must be an object');
  return results.runs.map((run, i) => {
    const label = 'run ' + i;
    record(run, ['case', 'variant', 'output', 'judgments', 'tokens', 'ms'], label);
    expect(typeof run.case === 'string' && cases.has(run.case), label + ' has unknown case ' + run.case);
    name(run.variant, label + ' variant');
    expect(typeof run.output === 'string', label + ' output must be text');
    if (run.judgments !== undefined) {
      record(run.judgments, Object.keys(run.judgments), label + ' judgments');
      for (const [id, score] of Object.entries(run.judgments))
        expect(typeof score === 'number' && Number.isFinite(score), label + ' judgment ' + id + ' must be a number');
    }
    for (const field of ['tokens', 'ms']) if (run[field] !== undefined) amount(run[field], label + ' ' + field);
    return run;
  });
}

// Two-sided exact sign test on wins against losses, ties excluded.
function signTest(wins, losses) {
  const n = wins + losses;
  if (!n) return 1;
  const k = Math.min(wins, losses);
  let term = 1n, sum = 0n;
  for (let i = 0; i <= k; i++) {
    sum += term;
    term = term * BigInt(n - i) / BigInt(i + 1);
  }
  const scale = 10n ** 18n;
  return Math.min(1, Number(2n * sum * scale / (1n << BigInt(n))) / 1e18);
}

function rate(passed, total) {
  return {runs:total.runs, passed_runs:total.passed, pass_rate:total.passed / total.runs, cases:total.cases, cases_passed:passed};
}

export function grade(suite, results, options) {
  const cases = readSuite(suite);
  const runs = readRuns(results, cases);
  if (options !== undefined) record(options, ['baseline', 'candidate'], 'options');
  const {baseline, candidate} = options ?? {};
  expect((baseline === undefined) === (candidate === undefined), 'baseline and candidate go together');

  const variants = [];
  const cells = new Map();
  for (const run of runs) {
    if (!variants.includes(run.variant)) variants.push(run.variant);
    const key = run.case + '\u0000' + run.variant;
    if (!cells.has(key)) cells.set(key, {runs:0, passed:0, failures:[], seen:new Set(), tokens:[], ms:[]});
    const cell = cells.get(key);
    const failed = cases.get(run.case).checks.flatMap(({type, test}, index) => {
      const reason = test(run.output, run);
      return reason === null ? [] : [{index, type, reason}];
    });
    cell.runs++;
    if (!failed.length) cell.passed++;
    for (const failure of failed) {
      const id = failure.index + '\u0000' + failure.reason;
      if (!cell.seen.has(id)) {
        cell.seen.add(id);
        cell.failures.push(failure);
      }
    }
    if (run.tokens !== undefined) cell.tokens.push(run.tokens);
    if (run.ms !== undefined) cell.ms.push(run.ms);
  }
  const cell = (id, variant) => cells.get(id + '\u0000' + variant);
  for (const variant of [baseline, candidate])
    if (variant !== undefined) expect(variants.includes(variant), 'unknown variant ' + variant);
  expect(baseline === undefined || baseline !== candidate, 'baseline and candidate must differ');

  const mean = values => values.reduce((a, b) => a + b, 0) / values.length;
  const report = {suite:suite.name, variants:{}, cases:[], flaky:[]};
  for (const variant of variants) {
    const total = {runs:0, passed:0, cases:0}, splits = {};
    let passed = 0;
    const tokens = [], ms = [];
    for (const item of cases.values()) {
      const c = cell(item.id, variant);
      if (!c) continue;
      const split = splits[item.split] ??= {total:{runs:0, passed:0, cases:0}, passed:0};
      for (const bucket of [total, split.total]) {
        bucket.runs += c.runs;
        bucket.passed += c.passed;
        bucket.cases++;
      }
      if (c.passed === c.runs) {
        passed++;
        split.passed++;
      }
      tokens.push(...c.tokens);
      ms.push(...c.ms);
    }
    const entry = rate(passed, total);
    if (tokens.length) entry.tokens_mean = mean(tokens);
    if (ms.length) entry.ms_mean = mean(ms);
    entry.splits = Object.fromEntries(SPLITS.filter(s => splits[s]).map(s => [s, rate(splits[s].passed, splits[s].total)]));
    report.variants[variant] = entry;
  }
  for (const item of cases.values()) {
    const entry = {id:item.id, split:item.split, variants:{}};
    for (const variant of variants) {
      const c = cell(item.id, variant);
      if (!c) continue;
      entry.variants[variant] = {runs:c.runs, passed:c.passed, failures:c.failures};
      if (c.passed > 0 && c.passed < c.runs) report.flaky.push({case:item.id, variant});
    }
    report.cases.push(entry);
  }
  if (baseline !== undefined) {
    const comparison = {baseline, candidate, wins:0, losses:0, ties:0, improvements:[], regressions:[]};
    for (const item of cases.values()) {
      const a = cell(item.id, baseline), b = cell(item.id, candidate);
      if (!a || !b) continue;
      const delta = b.passed / b.runs - a.passed / a.runs;
      if (delta > 0) {
        comparison.wins++;
        comparison.improvements.push(item.id);
      } else if (delta < 0) {
        comparison.losses++;
        comparison.regressions.push(item.id);
      } else comparison.ties++;
    }
    comparison.sign_test_p = signTest(comparison.wins, comparison.losses);
    report.comparison = comparison;
  }
  return report;
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const usage = 'node grade.mjs SUITE RESULTS [--baseline A --candidate B] [--fail-on-regression]';
  try {
    const {values, positionals} = parseArgs({allowPositionals:true, options:{
      baseline:{type:'string'}, candidate:{type:'string'}, 'fail-on-regression':{type:'boolean'}, help:{type:'boolean'}
    }});
    if (values.help) console.log(usage);
    else {
      expect(positionals.length === 2, usage);
      const [suite, results] = positionals.map(file => JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, '')));
      const options = values.baseline === undefined && values.candidate === undefined ? undefined
        : {baseline:values.baseline, candidate:values.candidate};
      expect(!values['fail-on-regression'] || options, '--fail-on-regression needs --baseline and --candidate');
      const report = grade(suite, results, options);
      console.log(JSON.stringify(report, null, 2));
      if (values['fail-on-regression'] && report.comparison.regressions.length) process.exitCode = 1;
    }
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
