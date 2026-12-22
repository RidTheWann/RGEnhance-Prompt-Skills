#!/usr/bin/env node
// RGEnhance hook entry point: node engine.mjs SessionStart|UserPromptSubmit|SubagentStart|Stop
// Reads the hook input from stdin, writes at most one JSON line and exits 0. When composing fails,
// it writes the packaged file for the event, which is also what the shell fallback prints without node.
import {FILES, guidance, handback, isHandback, modeOf, packaged, render} from './guidance.mjs';
import {forgetOld, remember, shouldContinue} from './guard.mjs';
import {readMessage} from './message.mjs';

const STDIN_CAP = 4 * 1024 * 1024;
const STDIN_WAIT_MS = 2000;

function parse(text) {
  try {
    const value = JSON.parse(text.charCodeAt(0) === 0xfeff ? text.slice(1) : text);
    return value && typeof value === 'object' && !Array.isArray(value) ? value : null;
  } catch {
    return null;
  }
}

// Resolves at end of input, as soon as a complete JSON object has arrived, or after STDIN_WAIT_MS,
// so a host that leaves stdin open still gets an answer.
function readInput(stream) {
  return new Promise(resolve => {
    const chunks = [];
    let size = 0, oversized = false, done = false;
    const finish = () => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      resolve({input: oversized ? null : parse(Buffer.concat(chunks).toString('utf8')), oversized});
    };
    const timer = setTimeout(finish,STDIN_WAIT_MS);
    stream.on('data',chunk => {
      if (oversized) return;
      size += chunk.length;
      if (size > STDIN_CAP) {
        oversized = true;
        chunks.length = 0;
        return;
      }
      chunks.push(chunk);
      let last = chunk.length - 1;
      while (last >= 0 && (chunk[last] === 0x20 || chunk[last] === 0x0a || chunk[last] === 0x0d || chunk[last] === 0x09)) last--;
      if (last >= 0 && chunk[last] === 0x7d && parse(Buffer.concat(chunks).toString('utf8'))) finish();
    });
    stream.on('end',finish);
    stream.on('error',finish);
  });
}

// Keeps the marker for the end-of-turn check. Guidance does not depend on it, so a failure only switches the check off.
function note(event, input) {
  try {
    if (event === 'SessionStart') forgetOld(process.env);
    if (event === 'UserPromptSubmit' && !isHandback(input)) remember(input,readMessage(input),process.env);
  } catch {}
}

const event = process.argv[2];
if (event !== 'Stop' && !Object.hasOwn(FILES,event)) process.exit(1);   // 2 would block the message
const mode = modeOf(process.env);
let output = '';
try {
  const {input, oversized} = await readInput(process.stdin);
  if (event !== 'Stop') output = render(event,guidance(event,input,mode,oversized));
  else if (mode !== 'off' && shouldContinue(input,process.env)) output = handback();
  if (mode !== 'off') note(event,input);
} catch {
  try {
    if (event !== 'Stop' && mode !== 'off') output = packaged(event);
  } catch {
    process.exit(1);
  }
}
process.stdout.on('error',() => process.exit(0));
if (output) process.stdout.write(output,() => process.exit(0));
else process.exit(0);
