// Composes RGEnhance hook guidance from the packaged text next to this file.
// The hook input is only classified here: no part of it is copied into the result.
import {readFileSync} from 'node:fs';
import {readMessage} from './message.mjs';

export const FILES = Object.freeze({
  SessionStart: 'session.json',
  UserPromptSubmit: 'submit.json',
  SubagentStart: 'agent.json'
});

const PASTE_CHARS = 2000;
const PASTE_LINES = 40;
const LOG_LINE_MAX = 2000;

const ROLES = [
  ['explore', /explor|search|scout|investigat/i],
  ['plan', /(?<![a-z])plan|architect/i],
  ['review', /review|audit|critic|inspect/i],
  ['test', /(?<![a-z])(?:py|unit|e2e)?test|\bqa\b|verif/i]
];

// Kinds of work that change or judge a place, which is where the short Roblox note helps.
const HANDS_ON = new Set(['build','improve','edit','fix','review']);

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

function hasLogs(prompt) {
  for (const line of prompt.split(/\r\n|\r|\n/)) {
    if (line.length <= LOG_LINE_MAX && LOG_LINES.some(pattern => pattern.test(line))) return true;
  }
  return false;
}

function materialIn(prompt, files) {
  const found = [];
  if (hasLogs(prompt)) found.push('logs');
  const text = prompt.trim();
  if (text.length > PASTE_CHARS || lineCount(text) > PASTE_LINES) found.push('paste');
  if (/\bhttps?:\/\/\S/i.test(prompt)) found.push('links');
  if (files) found.push('files');
  return found;
}

const join = (...parts) => parts.filter(Boolean).join('\n');

// One turn: the core, what the user wants back, the way to do this kind of work, then what the message states or holds.
function turnGuidance(record, full) {
  const {submit, cues} = texts();
  const {brief, request, plan_mode:planMode, lens, subject, signals, material} = cues;
  const message = readMessage(record);
  if (message.skip || isHandback(record)) return '';
  const wanted = join(request[message.request],message.planMode && planMode);
  if (!full) return join(brief,wanted);
  // Hosts may list attachments in the input or leave an [Image #N] placeholder in the prompt text.
  const files = (Array.isArray(record.attachments) && record.attachments.length > 0) || /\[Image #\d+\]/.test(record.prompt);
  if (message.brief)
    return join(brief,wanted,message.signals.includes('correction') && signals.correction,files && material.files);
  const roblox = message.roblox && HANDS_ON.has(message.lens) && !message.command?.startsWith('roblox-');
  return join(submit,wanted,lens[message.lens],message.visual && subject.visual,roblox && subject.roblox,
    ...message.signals.map(name => signals[name]),...materialIn(record.prompt,files).map(name => material[name]));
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
    return join(submit,oversized && cues.material.paste);
  }
  return turnGuidance(record,full);
}

// The end-of-turn answer. A host may hand its reason back as a new prompt, which then needs no guidance of its own.
export const handback = () => JSON.stringify({decision:'block', reason:texts().cues.handback}) + '\n';
export const isHandback = record => typeof record?.prompt === 'string' && record.prompt.trim() === texts().cues.handback;

export function render(event, context) {
  if (!context) return '';
  const json = JSON.stringify({hookSpecificOutput:{hookEventName:event, additionalContext:context}});
  return json.replace(/[\u007f-\uffff]/g,ch => '\\u' + ch.charCodeAt(0).toString(16).padStart(4,'0')) + '\n';
}
