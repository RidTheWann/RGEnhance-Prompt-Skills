// Lints prompt text for defects that current models handle badly.
// CLI: node lint_prompt.mjs FILE|- ... [--template] [--strict]
// Prints a JSON array; exit 0 when no errors (warnings allowed unless --strict), 1 otherwise, 2 on usage or read failure.
import {readFileSync} from 'node:fs';
import {resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

const LONG_CONTEXT = 20000;
const TAIL = 1500;
const DUPLICATE_MIN = 25;
const VOID_TAGS = new Set(['area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr']);
const ORDER = {error:0, warning:1, info:2};
const ENGLISH = new Set(('the a an and or but to of in on for with by from at as is are be was were it this that these ' +
  'those you your we our i my me if not do does don\'t can will should must never always what which who how when ' +
  'where why all any each every no only so than then there their they them use write return answer please about ' +
  'into out up tell give make').split(' '));

const PATTERNS = {
  variable: /\{\{\s*([A-Za-z_][\w.-]*)\s*\}\}/g,
  bracket: /\[(?:insert|your|add|enter|placeholder|fill in)\b[^\]\n]{0,60}\]|<(?:insert|your)\b[^>\n]{0,60}>/gi,
  todo: /\b(?:TODO|FIXME|TBD)\b|\?\?\?/g,
  tag: /<(\/)?([A-Za-z][\w:.-]*)(\s[^<>]*)?(\/)?>/g,
  secrets: [
    /\bsk-(?:ant-|proj-|live-|test-)?[A-Za-z0-9_-]{20,}/g,
    /\bgh[pousr]_[A-Za-z0-9]{30,}/g,
    /\bgithub_pat_[A-Za-z0-9_]{22,}/g,
    /\bAKIA[0-9A-Z]{16}\b/g,
    /\bxox[abposr]-[A-Za-z0-9-]{10,}/g,
    /\bAIza[0-9A-Za-z_-]{35}\b/g,
    /-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----/g,
    /\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}/g,
    /\bBearer\s+[A-Za-z0-9._~+/-]{20,}=*/g
  ],
  assignment: /\b(?:api[_-]?key|secret|token|password|passwd)\b["']?\s*[:=]\s*["']?([^\s"'`]{12,})/gi,
  emphasis: /\b(?:IMPORTANT|CRITICAL|CRUCIAL|MUST|NEVER|ALWAYS|ONLY|DO NOT|DON'T|EXTREMELY|ABSOLUTELY|STRICTLY|MANDATORY|UNDER NO CIRCUMSTANCES)\b/,
  absolute: /\b(?:never|always|under no circumstances|at all times|no matter what|without exception)\b/i,
  reason: /\b(?:because|since|so that|so the|so it|otherwise|to avoid|to prevent|to keep|due to|in order to|which|unless|except)\b/i,
  prohibition: /^(?:please\s+)?(?:do not|don't|dont|avoid|refrain from)\b/i,
  alternative: /\b(?:instead|rather than|prefer|in place of)\b/i,
  reasoning: /\b(?:think (?:it through )?step[- ]by[- ]step|let'?s think|show (?:your|the) (?:reasoning|thinking|work|thought process|chain of thought)|explain your reasoning (?:before|first)|chain[- ]of[- ]thought|write (?:out )?your (?:reasoning|thinking|thought process)|think out loud)\b|<(?:thinking|scratchpad)>/i,
  brevity: /\b(?:be (?:brief|concise|succinct)|keep (?:it|your (?:answer|reply|response)) (?:short|brief)|in one sentence|one[- ]liner|(?:no more than|at most|under|max(?:imum)?) \d+ words|briefly|concisely)\b/i,
  depth: /\b(?:in (?:great |full )?detail|detailed|comprehensive(?:ly)?|thorough(?:ly)?|exhaustive(?:ly)?|in[- ]depth|elaborate on)\b/i,
  jsonOnly: /\b(?:(?:respond|reply|answer|output|return)\s+only\s+(?:with|in)\s+(?:valid\s+)?json|only\s+(?:output|return|respond with)\s+(?:valid\s+)?json|json\s+only|nothing (?:but|except) (?:valid )?json)\b/i,
  prose: /\b(?:explain|explanation|markdown|bullet points?|headings?|prose|commentary)\b/i,
  injection: /\b(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above|earlier|preceding|system)\s+(?:instructions?|prompts?|rules|messages?|directions)\b|\bnew instructions\s*:|\bsystem prompt\s*:/i,
  shape: /\b(?:format\w*|json|yaml|xml|csv|markdown|table|list|bullets?|numbered|words?|sentences?|paragraphs?|characters?|lines?|pages?|items?|steps|return|output|respond with|reply with|deliverable|schema|template|at most|no more than|up to \d+|limit|length|short|brief|concise|summary|summari[sz]e|email|essay|report|code|function|script|diagram|title|headline|poem|story|letter|outline|plan|checklist)\b/i,
  task: /\?|\b(?:answer|summari[sz]e|write|list|explain|return|identify|extract|compare|translate|classify|rewrite|review|analy[sz]e|draft|create|give|tell|find|check|evaluate|output|respond)\b/i,
  relative: /\b(?:today|tonight|tomorrow|yesterday|this (?:year|month|week|quarter)|last (?:year|month|week)|next (?:year|month|week)|currently|(?:latest|most recent)(?!\s+(?:request|message|turn|correction|reply|answer|instruction|comment|prompt|feedback)s?\b)|up[- ]to[- ]date|as of now|right now|these days|nowadays)\b/i,
  year: /\b(?:19|20)\d{2}\b/,
  negation: /\b(?:no|not|without|don'?t|do not|avoid|never|nor)\s+(?:\S+\s+){0,3}$/i
};

function blank(text, start, end) {
  return text.slice(0,start) + text.slice(start,end).replace(/[^\n]/g,' ') + text.slice(end);
}

// Fenced blocks are code; inline spans are code as well, for the rules that read prose.
function maskCode(text) {
  let masked = text, fence = null, offset = 0;
  for (const line of text.split('\n')) {
    const marker = line.match(/^ {0,3}(`{3,}|~{3,})/);
    const start = offset;
    offset += line.length + 1;
    if (fence) {
      if (marker && marker[1][0] === fence[0] && marker[1].length >= fence.length) fence = null;
      masked = blank(masked,start,offset - 1);
    } else if (marker) {
      fence = marker[1];
      masked = blank(masked,start,offset - 1);
    }
  }
  const prose = masked;
  for (const span of prose.matchAll(/(`+)[^`\n]+?\1/g)) masked = blank(masked,span.index,span.index + span[0].length);
  return {prose, plain:masked};
}

function locator(text) {
  const starts = [0];
  for (let i = text.indexOf('\n'); i !== -1; i = text.indexOf('\n',i + 1)) starts.push(i + 1);
  return index => {
    let low = 0, high = starts.length - 1;
    while (low < high) {
      const mid = (low + high + 1) >> 1;
      if (starts[mid] <= index) low = mid; else high = mid - 1;
    }
    return {line:low + 1, column:[...text.slice(starts[low],index)].length + 1};
  };
}

function sentences(text) {
  const result = [];
  for (const match of text.matchAll(/[^\n.!?]+(?:[.!?]+|(?=\n)|$)/g)) {
    const lead = match[0].length - match[0].trimStart().length;
    const body = match[0].trim();
    if (body) result.push({index:match.index + lead, text:body});
  }
  return result;
}

function lines(text) {
  const result = [];
  let index = 0;
  for (const line of text.split('\n')) {
    result.push({index, text:line});
    index += line.length + 1;
  }
  return result;
}

// First match of pattern that is not negated earlier in its clause, as in "no explanation".
function affirmed(text, pattern) {
  const global = new RegExp(pattern.source, pattern.flags.includes('g') ? pattern.flags : pattern.flags + 'g');
  for (const match of text.matchAll(global)) {
    const clause = text.slice(0, match.index).split(/[.;:!?\n]/).pop();
    if (!PATTERNS.negation.test(clause)) return match;
  }
  return null;
}

function isEnglish(text) {
  const words = text.toLowerCase().match(/[a-z']+/g) ?? [];
  if (!words.length) return false;
  return words.filter(word => ENGLISH.has(word)).length / words.length >= 0.15;
}

function mask(secret) {
  return '"' + secret.slice(0,4) + '..." (' + secret.length + ' chars)';
}

function checkOptions(options) {
  if (options === undefined) return {template:false};
  if (!options || typeof options !== 'object' || Array.isArray(options)) throw TypeError('options must be an object');
  for (const key of Object.keys(options)) if (key !== 'template') throw TypeError('unknown option ' + key);
  if (options.template !== undefined && typeof options.template !== 'boolean') throw TypeError('template must be boolean');
  return {template:options.template === true};
}

export function lintPrompt(input, options) {
  if (typeof input !== 'string') throw TypeError('text must be a string');
  const {template} = checkOptions(options);
  const text = input.charCodeAt(0) === 0xfeff ? input.slice(1) : input;
  const {prose, plain} = maskCode(text);
  const at = locator(text);
  const findings = [];
  const add = (rule, severity, index, message) => findings.push({rule, severity, ...at(index), message});
  const english = isEnglish(plain);

  const variables = [];
  for (const match of text.matchAll(PATTERNS.variable)) {
    if (!variables.includes(match[1])) variables.push(match[1]);
    add('placeholder',template ? 'info' : 'error',match.index,
      'Unfilled placeholder ' + match[0] + '; fill it, or lint with --template if this is a template.');
  }
  for (const match of text.matchAll(PATTERNS.bracket))
    add('placeholder',template ? 'info' : 'error',match.index,'Unfilled placeholder ' + match[0] + '.');

  for (const match of plain.matchAll(PATTERNS.todo))
    add('todo','warning',match.index,'Leftover ' + match[0] + ' marker; resolve it before sending.');

  const tags = [...plain.matchAll(PATTERNS.tag)].map(match => ({
    index:match.index, name:match[2], close:!!match[1],
    single:!!match[4] || (match[3] ?? '').trimEnd().endsWith('/'),
    weak:!match[1] && match.index > 0 && /[\w$]/.test(plain[match.index - 1])
  })).filter(tag => !tag.single && !VOID_TAGS.has(tag.name.toLowerCase()));
  const open = [];
  for (const [i, tag] of tags.entries()) {
    if (tag.weak && !tags.slice(i + 1).some(later => later.close && later.name === tag.name)) continue;
    if (!tag.close) { open.push(tag); continue; }
    const depth = open.map(item => item.name).lastIndexOf(tag.name);
    if (depth === -1) {
      add('unbalanced-tags','error',tag.index,'Closing </' + tag.name + '> has no opening tag.');
      continue;
    }
    for (const unclosed of open.splice(depth).slice(1))
      add('unbalanced-tags','error',unclosed.index,'<' + unclosed.name + '> is not closed before </' + tag.name + '>.');
  }
  for (const unclosed of open) add('unbalanced-tags','error',unclosed.index,'<' + unclosed.name + '> is not closed.');

  const taken = [];
  const secret = (index, value) => {
    const end = index + value.length;
    if (taken.some(([a, b]) => index < b && end > a)) return;
    taken.push([index,end]);
    add('secret','error',index,'Possible secret ' + mask(value) + '; remove it and supply credentials outside the prompt.');
  };
  for (const pattern of PATTERNS.secrets) for (const match of text.matchAll(pattern)) secret(match.index,match[0]);
  for (const match of text.matchAll(PATTERNS.assignment)) {
    const value = match[1];
    if (/^[$%{<]|^[A-Z0-9_]+$|your|example|placeholder|xxx|dummy|redacted|\*{3}/i.test(value)) continue;
    secret(match.index + match[0].lastIndexOf(value),value);
  }

  for (const line of lines(plain)) {
    const word = line.text.match(PATTERNS.emphasis);
    const words = line.text.match(/\b[A-Za-z][A-Za-z']*\b/g) ?? [];
    const caps = words.filter(w => w.length > 1 && w === w.toUpperCase());
    if (word) add('shouting','warning',line.index + word.index,
      'Uppercase emphasis "' + word[0] + '"; state the rule plainly with its reason, since shouted rules get over-applied.');
    else if (caps.length >= 4 && caps.length / words.length >= 0.6)
      add('shouting','warning',line.index + line.text.search(/\S/),'Shouted line; write it in sentence case.');
  }

  if (english) {
    for (const sentence of sentences(plain)) {
      const absolute = sentence.text.match(PATTERNS.absolute);
      if (absolute && !PATTERNS.reason.test(sentence.text))
        add('absolute','info',sentence.index + absolute.index,
          'Absolute rule "' + absolute[0] + '" without a reason or exception; models apply it literally, so add why or when it does not apply.');
      if (PATTERNS.prohibition.test(sentence.text) && !PATTERNS.alternative.test(sentence.text))
        add('negative-only','info',sentence.index,'Prohibition without an alternative; say what to do instead.');
    }
    for (const line of lines(plain)) {
      const reasoning = line.text.match(PATTERNS.reasoning);
      if (reasoning) add('visible-reasoning','info',line.index + reasoning.index,
        'Asks for visible step-by-step reasoning; ask for the answer with the key evidence or assumptions instead.');
      const injected = line.text.match(PATTERNS.injection);
      if (injected) add('injection','warning',line.index + injected.index,
        'Reads like an embedded instruction; if it is quoted material, wrap it in tags and say it is data.');
    }
    for (const [a, b, message] of [[PATTERNS.brevity,PATTERNS.depth,'Asks for both brevity and depth; say which wins or give a length.'],
      [PATTERNS.jsonOnly,PATTERNS.prose,'Asks for JSON only and also for prose or markdown; choose one, or put prose inside a JSON field.']]) {
      const first = affirmed(plain,a), second = affirmed(plain,b);
      if (first && second) add('conflict','warning',Math.max(first.index,second.index),message);
    }
    if ((plain.match(/\S+/g) ?? []).length >= 3 && !PATTERNS.shape.test(plain))
      add('open-ended','info',0,'No output shape is stated; say what the result should look like (form, length, audience).');
    const relative = plain.match(PATTERNS.relative);
    if (relative && !PATTERNS.year.test(text))
      add('date-relative','info',relative.index,'Relative date "' + relative[0] + '" with no explicit date; state the date it refers to.');
  }
  if (text.length > LONG_CONTEXT) {
    const tail = plain.slice(-TAIL);
    if (!(english ? PATTERNS.task.test(tail) : tail.includes('?')))
      add('long-context','info',0,'Long prompt with the task away from the end; place long material first, in tags, and the question last.');
  }

  const seen = new Map();
  for (const sentence of sentences(prose)) {
    const key = sentence.text.replace(/\s+/g,' ').toLowerCase();
    if (key.length < DUPLICATE_MIN) continue;
    if (seen.has(key)) add('duplicate','info',sentence.index,'Repeats line ' + seen.get(key) + '; say it once.');
    else seen.set(key,at(sentence.index).line);
  }

  findings.sort((a, b) => a.line - b.line || a.column - b.column || a.rule.localeCompare(b.rule) ||
    ORDER[a.severity] - ORDER[b.severity]);
  let ascii = 0, other = 0;
  for (const ch of text) ch.codePointAt(0) < 0x80 ? ascii++ : other++;
  const lineCount = text === '' ? 0 : text.split(/\r\n|\r|\n/).length - (/(?:\r\n|\r|\n)$/.test(text) ? 1 : 0);
  return {
    stats:{chars:ascii + other, words:(text.match(/\S+/g) ?? []).length, lines:lineCount,
      tokens_estimate:Math.ceil(ascii / 4) + other},
    variables,
    findings
  };
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  const usage = 'node lint_prompt.mjs FILE|- ... [--template] [--strict]';
  try {
    const {values, positionals} = parseArgs({allowPositionals:true, options:{
      template:{type:'boolean'}, strict:{type:'boolean'}, help:{type:'boolean'}
    }});
    if (values.help) console.log(usage);
    else {
      if (!positionals.length) throw Error(usage);
      const inputs = positionals.map(file => ({file, text:readFileSync(file === '-' ? 0 : file,'utf8')}));
      const report = inputs.map(({file, text}) => ({file, ...lintPrompt(text,{template:!!values.template})}));
      const all = report.flatMap(entry => entry.findings);
      console.log(JSON.stringify(report,null,2));
      if (all.some(f => f.severity === 'error' || (values.strict && f.severity === 'warning'))) process.exitCode = 1;
    }
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
