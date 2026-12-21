// Composes RGEnhance hook guidance from the packaged text next to this file.
// The hook input is only classified: no part of it is copied into the result, stored or sent anywhere.
import {readFileSync} from 'node:fs';

export const FILES = Object.freeze({
  SessionStart: 'session.json',
  UserPromptSubmit: 'submit.json',
  SubagentStart: 'agent.json'
});

const BRIEF_MAX = 40;    // code points on a single line
const PASTE_CHARS = 2000;
const PASTE_LINES = 40;
const LOG_LINE_MAX = 2000;

const SKIP = [
  /^<[a-z][a-z0-9]*(?:-[a-z0-9]+)+(?=[\s>/])/,  // harness events such as <task-notification>
  /^\*/,                                         // the user asked for this message to be taken literally
  /^\/[A-Za-z][\w:.-]*(?:\s|$)/                  // slash commands carry their own instructions
];

const ROLES = [
  ['explore', /explor|search|scout|research|investigat/i],
  ['plan', /plan|architect/i],
  ['review', /review|audit|critic|inspect/i],
  ['test', /test|\bqa\b|verif/i]
];

const LOG_LINES = [
  /^\s+at\s.*(?::\d+(?::\d+)?\)?|:line \d+)\s*$/,                        // stack frames: JS, JVM, .NET
  /^Traceback \(most recent call last\):/,                                // Python
  /^\s*File "[^"]*", line \d+/,
  /(?:^|\s)[A-Za-z_][\w$]*(?:\.[\w$]+)+:\d+: \S/,                         // Luau, Roblox, C compilers
  /^\s*(?:Script '[^']*', Line \d+|Stack Begin\b)/,                       // Roblox output stack
  /^\s*(?:[\w$]+\.)*[A-Z]?[\w$]*(?:Error|Exception)(?: \[[\w.-]+\])?: \S/,  // TypeError: ..., java.io.X: ...
  /^\s*(?:Uncaught|Unhandled)\b.*\b(?:Error|Exception|Rejection)/,
  /^(?:thread '.*' panicked at|panic: |goroutine \d+ \[)/,                // Rust, Go
  /^\s*error(?:\[E\d+\])?: \S|^\s*--> \S+:\d+:\d+/,
  /^\S+\.\w+(?::\d+:\d+|\(\d+,\d+\)):? (?:- )?(?:error|warning)\b/i,       // tsc, gcc, clang
  /\[(?:ERROR|FATAL)\]|\b(?:ERROR|FATAL):|^npm ERR! |\b(?:Segmentation fault|core dumped)\b/
];

let cached;
function texts() {
  if (cached) return cached;
  const load = name => JSON.parse(readFileSync(new URL(name,import.meta.url),'utf8'));
  const context = name => {
    const value = load(name).hookSpecificOutput.additionalContext;
    if (typeof value !== 'string' || !value) throw new TypeError(name + ' has no additionalContext');
    return value;
  };
  return cached = {
    session: context(FILES.SessionStart),
    submit: context(FILES.UserPromptSubmit),
    agent: context(FILES.SubagentStart),
    cues: load('cues.json')
  };
}

export function packaged(event) {
  return readFileSync(new URL(FILES[event],import.meta.url),'utf8');
}

export function modeOf(env) {
  const value = String(env?.RGENHANCE_MODE ?? '').trim().toLowerCase();
  return value === 'off' || value === 'lite' ? value : 'full';
}

function lineCount(text) {
  let count = 1;
  for (let at = text.indexOf('\n'); at !== -1; at = text.indexOf('\n',at + 1)) count++;
  return count;
}

function isBrief(prompt) {
  const text = prompt.trim();
  return text.length <= BRIEF_MAX * 2 && !/[\r\n]/.test(text) && [...text].length <= BRIEF_MAX &&
    !text.includes('://');
}

function hasLogs(prompt) {
  for (const line of prompt.split(/\r\n|\r|\n/)) {
    if (line.length <= LOG_LINE_MAX && LOG_LINES.some(pattern => pattern.test(line))) return true;
  }
  return false;
}

function turnCues(prompt, files) {
  const found = [];
  if (hasLogs(prompt)) found.push('logs');
  const text = prompt.trim();
  if (text.length > PASTE_CHARS || lineCount(text) > PASTE_LINES) found.push('paste');
  if (/\bhttps?:\/\/\S/i.test(prompt)) found.push('links');
  if (files) found.push('files');
  return found;
}

export function guidance(event, input, mode, oversized = false) {
  if (!Object.hasOwn(FILES,event) || mode === 'off') return '';
  const full = mode !== 'lite';
  const {session, submit, agent, cues} = texts();
  const record = input && typeof input === 'object' && !Array.isArray(input) ? input : null;
  if (event === 'SessionStart') return full ? session : '';
  if (event === 'SubagentStart') {
    if (!full) return agent;
    const type = typeof record?.agent_type === 'string' ? record.agent_type : '';
    const role = ROLES.find(([, pattern]) => pattern.test(type));
    return role ? agent + '\n' + cues.agent[role[0]] : agent;
  }
  if (typeof record?.prompt !== 'string') {
    if (!full) return cues.brief;
    return oversized ? submit + '\n' + cues.submit.paste : submit;
  }
  const prompt = record.prompt;
  if (SKIP.some(pattern => pattern.test(prompt.trimStart()))) return '';
  if (!full) return cues.brief;
  // Hosts may list attachments in the input or leave an [Image #N] placeholder in the prompt text.
  const files = (Array.isArray(record.attachments) && record.attachments.length > 0) || /\[Image #\d+\]/.test(prompt);
  if (isBrief(prompt)) return files ? cues.brief + '\n' + cues.submit.files : cues.brief;
  return [submit, ...turnCues(prompt,files).map(cue => cues.submit[cue])].join('\n');
}

export function render(event, context) {
  if (!context) return '';
  const json = JSON.stringify({hookSpecificOutput:{hookEventName:event, additionalContext:context}});
  return json.replace(/[\u007f-\uffff]/g,ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4,'0')) + '\n';
}
