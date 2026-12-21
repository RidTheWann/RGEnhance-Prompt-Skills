import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawn, spawnSync} from 'node:child_process';
import {cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, symlinkSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {tmpdir} from 'node:os';

const root = fileURLToPath(new URL('../', import.meta.url)).replace(/[\\/]$/,'');
const raw = file => readFileSync(join(root,file),'utf8');
const read = file => JSON.parse(raw(file));
const text = name => read('hooks/' + name + '.json').hookSpecificOutput.additionalContext;
const engine = join(root,'hooks/engine.mjs');
const lib = await import(pathToFileURL(join(root,'hooks/guidance.mjs')).href);
const cues = read('hooks/cues.json');
const core = text('submit'), agentCore = text('agent'), session = text('session');
const lines = (...parts) => parts.join('\n');
const EVENTS = [['SessionStart','session'],['UserPromptSubmit','submit'],['SubagentStart','agent']];
const env = extra => ({...process.env, RGENHANCE_MODE:'', ...extra});
const cli = (event, input, extra = {}) =>
  spawnSync(process.execPath,[engine,event],{input, encoding:'utf8', timeout:10000, env:env(extra)});
const submit = (prompt, extra = {}) =>
  lib.guidance('UserPromptSubmit',{hook_event_name:'UserPromptSubmit', prompt, ...extra},'full');
const ordinary = 'Refactor the payment module so retries use exponential backoff, and add tests.';

function handler(event) {
  const groups = read('hooks/hooks.json').hooks[event];
  assert.equal(groups.length,1);
  assert.deepEqual(Object.keys(groups[0]),['hooks']);
  assert.equal(groups[0].hooks.length,1);
  const [hook] = groups[0].hooks;
  assert.equal(hook.type,'command');
  assert.equal(hook.async,undefined);
  assert(hook.timeout > 0 && hook.timeout <= 5);
  return hook;
}

test('one synchronous hook per event, each able to fall back to its packaged file', () => {
  assert.deepEqual(Object.keys(read('hooks/hooks.json').hooks).sort(),
    ['SessionStart','SubagentStart','UserPromptSubmit']);
  const plugin = read('.claude-plugin/plugin.json');
  assert.equal(plugin.hooks,undefined);
  assert.deepEqual(plugin.network.hosts,[]);
  for (const [event,file] of EVENTS) {
    const hook = handler(event);
    assert(hook.command.includes('/hooks/engine.mjs" ' + event + ' ||'));
    assert(hook.command.endsWith('/hooks/' + file + '.json"'));
    assert.doesNotMatch(hook.commandWindows,/\$/);
    assert(hook.commandWindows.includes("'engine.mjs')) " + event + ' }'));
    assert(hook.commandWindows.includes("'" + file + ".json'"));
    const payload = read('hooks/' + file + '.json');
    assert.deepEqual(payload,{hookSpecificOutput:{hookEventName:event,
      additionalContext:payload.hookSpecificOutput.additionalContext}});
  }
});

test('packaged guidance stays within budget, ASCII and plain in tone', () => {
  assert.deepEqual(Object.keys(cues),['brief','submit','agent']);
  assert.deepEqual(Object.keys(cues.submit),['logs','paste','links','files']);
  assert.deepEqual(Object.keys(cues.agent),['explore','plan','review','test']);
  const all = {session, core, agentCore, brief:cues.brief, ...cues.submit, ...cues.agent};
  for (const [name,value] of Object.entries(all)) {
    assert.equal(typeof value,'string',name);
    assert(value.length > 40,name);
    assert.match(value,/^[\x20-\x7e\n]+$/,name + ' is printable ASCII');
    assert.doesNotMatch(value,/\bnever\b/i,name);
    assert.doesNotMatch(value,/\b(?:NEVER|MUST|ALWAYS|CRITICAL|IMPORTANT)\b/,name);
    assert.doesNotMatch(value,/:\/\/|\$\{|\{\{/,name);
  }
  assert(session.length <= 2600,'session ' + session.length);
  assert(lines(core,...Object.values(cues.submit)).length <= 1100,'turn');
  assert(lines(cues.brief,cues.submit.files).length <= 300,'brief');
  for (const role of Object.values(cues.agent)) assert(lines(agentCore,role).length <= 800,'agent');
  assert(core.length < 982,'per-turn core is shorter than the previous per-turn text');
});

test('an ordinary request gets exactly the packaged core, byte for byte from the CLI', () => {
  assert.equal(submit(ordinary),core);
  const result = cli('UserPromptSubmit',JSON.stringify({hook_event_name:'UserPromptSubmit', prompt:ordinary}));
  assert.equal(result.status,0,result.stderr);
  assert.equal(result.stderr,'');
  assert.equal(result.stdout,raw('hooks/submit.json'));
});

test('harness events, starred messages and slash commands get no per-turn guidance', () => {
  for (const prompt of [
    '<task-notification>\n<task-id>7</task-id>\n</task-notification>',
    '\n  <system-reminder>Context changed.</system-reminder>',
    '<local-command-stdout>done</local-command-stdout>',
    '*just push it as is',
    '/compact',
    '/enhance:prompt-enhance tighten this prompt for a support bot',
    '/model\tsonnet'
  ]) assert.equal(submit(prompt),'',JSON.stringify(prompt));
  const result = cli('UserPromptSubmit',JSON.stringify({prompt:'/compact'}));
  assert.equal(result.status,0);
  assert.equal(result.stdout,'');
});

test('paths and plain markup are ordinary messages', () => {
  assert.equal(submit('/home/x is broken'),cues.brief);
  assert.equal(submit('/home/me/app/server.js throws on startup after the last dependency update'),core);
  assert.equal(submit('<div> renders twice on mount in my component; find out why and fix it'),core);
});

test('short single-line follow-ups get the brief reminder instead of the core', () => {
  for (const prompt of ['ok','lanjut','  yes, do it  ','x'.repeat(40),'\u{1F600}'.repeat(40)])
    assert.equal(submit(prompt),cues.brief,prompt);
  for (const prompt of ['x'.repeat(41),'ok\nthen deploy']) assert.equal(submit(prompt),core,prompt);
  assert.equal(submit('see https://a.io'),lines(core,cues.submit.links));
});

test('turn cues follow what the message contains, in a fixed order', () => {
  const {logs, paste, links, files} = cues.submit;
  const js = "TypeError: Cannot read properties of undefined (reading 'map')\n" +
    '    at renderList (/app/src/list.js:14:22)\n    at main (/app/src/index.js:5:3)';
  const py = 'Traceback (most recent call last):\n  File "/app/main.py", line 3, in <module>\n' +
    '    main()\nValueError: invalid literal for int() with base 10: \'x\'';
  const luau = "ServerScriptService.Main:12: attempt to index nil with 'Parent'";
  for (const log of [js,py,luau]) assert.equal(submit(log),lines(core,logs),log);
  assert.equal(submit('Error handling is hard. How should I structure retries in my API client?'),core);
  assert.equal(submit('Meet at 10:30: we will review the API design and decide the next steps.'),core);
  assert.equal(submit('Summarize the article at https://example.com/post for my team.'),lines(core,links));
  assert.equal(submit('a'.repeat(2001)),lines(core,paste));
  assert.equal(submit('a'.repeat(2000)),core);
  assert.equal(submit(Array(41).fill('row').join('\n')),lines(core,paste));
  assert.equal(submit(Array(40).fill('row').join('\n')),core);
  assert.equal(submit('Compare these two screenshots and tell me which layout reads better.',
    {attachments:[{type:'image'}]}),lines(core,files));
  assert.equal(submit(js + '\nSee https://example.com/issue/1\n' + 'x'.repeat(2000),{attachments:[{type:'file'}]}),
    lines(core,logs,paste,links,files));
  assert.equal(submit('',{attachments:[{type:'image'}]}),lines(cues.brief,files));
  assert.equal(submit('Rename the helper.',{attachments:[]}),cues.brief);
});

test('RGENHANCE_MODE turns guidance off or down to the brief reminder', () => {
  assert.equal(lib.modeOf({}),'full');
  assert.equal(lib.modeOf({RGENHANCE_MODE:' Lite '}),'lite');
  assert.equal(lib.modeOf({RGENHANCE_MODE:'OFF'}),'off');
  assert.equal(lib.modeOf({RGENHANCE_MODE:'loud'}),'full');
  for (const [event,input] of [['SessionStart',{source:'startup'}],['UserPromptSubmit',{prompt:ordinary}],
    ['SubagentStart',{agent_type:'Explore'}]]) assert.equal(lib.guidance(event,input,'off'),'',event);
  assert.equal(lib.guidance('UserPromptSubmit',{prompt:ordinary},'lite'),cues.brief);
  assert.equal(lib.guidance('UserPromptSubmit',{prompt:'/compact'},'lite'),'');
  assert.equal(lib.guidance('SessionStart',{source:'startup'},'lite'),'');
  assert.equal(lib.guidance('SubagentStart',{agent_type:'Explore'},'lite'),agentCore);
  const off = cli('UserPromptSubmit',JSON.stringify({prompt:ordinary}),{RGENHANCE_MODE:'off'});
  assert.equal(off.status,0);
  assert.equal(off.stdout,'');
  const lite = cli('SessionStart',JSON.stringify({source:'startup'}),{RGENHANCE_MODE:'lite'});
  assert.equal(lite.stdout,'');
});

test('subagents get the assignment core plus a cue for their role', () => {
  const agent = type => lib.guidance('SubagentStart',
    {hook_event_name:'SubagentStart', agent_id:'a1', agent_type:type},'full');
  const {explore, plan, review, test:check} = cues.agent;
  assert.equal(agent('Explore'),lines(agentCore,explore));
  assert.equal(agent('web-researcher'),lines(agentCore,explore));
  assert.equal(agent('Plan'),lines(agentCore,plan));
  assert.equal(agent('superpowers:code-reviewer'),lines(agentCore,review));
  assert.equal(agent('test-runner'),lines(agentCore,check));
  assert.equal(agent('qa'),lines(agentCore,check));
  assert.equal(agent('general-purpose'),agentCore);
  assert.equal(agent(''),agentCore);
  assert.equal(lib.guidance('SubagentStart',null,'full'),agentCore);
  const result = cli('SubagentStart',JSON.stringify({agent_type:'general-purpose'}));
  assert.equal(result.stdout,raw('hooks/agent.json'));
});

test('every session start, resume, clear, compaction and fork loads the protocol', () => {
  for (const source of ['startup','resume','clear','compact','fork'])
    assert.equal(lib.guidance('SessionStart',{hook_event_name:'SessionStart', source},'full'),session,source);
  assert.equal(cli('SessionStart',JSON.stringify({source:'startup'})).stdout,raw('hooks/session.json'));
});

test('render writes one ASCII JSON line, or nothing', () => {
  assert.equal(lib.render('UserPromptSubmit',''),'');
  assert.equal(lib.render('UserPromptSubmit','caf\u00e9 "x"'),
    '{"hookSpecificOutput":{"hookEventName":"UserPromptSubmit","additionalContext":"caf\\u00e9 \\"x\\""}}\n');
});

test('no part of the hook input is ever repeated', () => {
  const marker = 'QZX-marker-7781';
  const inputs = [
    {prompt:marker}, {prompt:'Explain ' + marker + ' in detail for a new teammate on the project.'},
    {prompt:'TypeError: ' + marker + '\n    at x (/a.js:1:2)'}, {prompt:'see https://' + marker + '.io'},
    {prompt:'', attachments:[{type:'image', name:marker}]}, {prompt:'ok', agent_type:marker, source:marker}
  ];
  for (const [event] of EVENTS) for (const input of inputs) {
    const result = cli(event,JSON.stringify(input));
    assert.equal(result.status,0);
    assert(!result.stdout.includes(marker) && !result.stderr.includes(marker),event);
  }
});

test('malformed, oversized and unusual input still yields safe output', () => {
  const turn = stdout => JSON.parse(stdout).hookSpecificOutput.additionalContext;
  for (const input of ['{not json','[1,2]','',JSON.stringify({prompt:42}),JSON.stringify({})]) {
    const result = cli('UserPromptSubmit',input);
    assert.equal(result.status,0);
    assert.equal(result.stdout,raw('hooks/submit.json'),input);
  }
  const big = cli('UserPromptSubmit',JSON.stringify({prompt:'a'.repeat(4 * 1024 * 1024)}));
  assert.equal(big.status,0);
  assert.equal(turn(big.stdout),lines(core,cues.submit.paste));
  assert.equal(turn(cli('UserPromptSubmit','\uFEFF' + JSON.stringify({prompt:'ok'})).stdout),cues.brief);
  for (const args of [['Stop'],[]]) {
    const result = spawnSync(process.execPath,[engine,...args],{input:'{}', encoding:'utf8'});
    assert.equal(result.status,2);
    assert.equal(result.stdout,'');
  }
});

function openStdin(event, chunk) {
  return new Promise(resolve => {
    const started = Date.now();
    const child = spawn(process.execPath,[engine,event],{env:env({})});
    let out = '', code = null, ended = false;
    const finish = () => { if (code !== null && ended) { child.stdin.destroy(); resolve({code, out, ms:Date.now() - started}); } };
    child.stdout.setEncoding('utf8');
    child.stdout.on('data',data => out += data);
    child.stdout.on('end',() => { ended = true; finish(); });
    child.on('exit',status => { code = status; finish(); });
    child.stdin.on('error',() => {});
    child.stdin.write(chunk);
    setTimeout(() => child.kill(),8000).unref();
  });
}

test('answers even when the host leaves stdin open', async () => {
  const complete = await openStdin('UserPromptSubmit',JSON.stringify({prompt:'ok'}));
  assert.equal(complete.code,0);
  assert.equal(JSON.parse(complete.out).hookSpecificOutput.additionalContext,cues.brief);
  assert(complete.ms < 1500,'complete input answered in ' + complete.ms + ' ms');
  const partial = await openStdin('UserPromptSubmit','{"prompt":"ok"');
  assert.equal(partial.code,0);
  assert.equal(partial.out,raw('hooks/submit.json'));
  assert(partial.ms >= 1500 && partial.ms < 3000,'partial input answered in ' + partial.ms + ' ms');
});

const posix = process.platform !== 'win32';
const which = command => spawnSync('sh',['-c','command -v ' + command],{encoding:'utf8'}).stdout.trim();

test('sh runs the engine from a path with spaces, quotes and ampersands without touching the project',
  {skip:!posix}, t => {
  const dir = mkdtempSync(join(tmpdir(),'rg space '));
  t.after(()=>rmSync(dir,{recursive:true,force:true}));
  const plugin = join(dir,"user's plugin & assets");
  cpSync(join(root,'hooks'),join(plugin,'hooks'),{recursive:true});
  for (const [event,input] of [['SessionStart',{source:'startup'}],['UserPromptSubmit',{prompt:ordinary}],
    ['UserPromptSubmit',{prompt:'/compact'}],['UserPromptSubmit',{prompt:'ok'}],
    ['UserPromptSubmit',{prompt:'secret-\u03c0\n$(echo injected)\n"{}"'}],['SubagentStart',{agent_type:'Explore'}]]) {
    const stdin = JSON.stringify({hook_event_name:event, ...input});
    const shell = spawnSync('sh',['-c',handler(event).command],{
      cwd:dir, input:stdin, encoding:'utf8', timeout:5000, env:env({CLAUDE_PLUGIN_ROOT:plugin})
    });
    assert.equal(shell.status,0,shell.stderr);
    assert.equal(shell.stderr,'');
    assert.equal(shell.stdout,cli(event,stdin).stdout,event + ' ' + stdin);
  }
  assert.deepEqual(readdirSync(dir),["user's plugin & assets"]);
});

test('sh writes the packaged file unchanged when node is missing', {skip:!posix}, t => {
  const bin = mkdtempSync(join(tmpdir(),'rg-bin-'));
  t.after(()=>rmSync(bin,{recursive:true,force:true}));
  symlinkSync(which('cat'),join(bin,'cat'));
  const sh = which('sh');
  for (const [event,file] of EVENTS) {
    const result = spawnSync(sh,['-c',handler(event).command],{
      input:'{"prompt":"/compact"}', encoding:'utf8', timeout:5000, env:{PATH:bin, CLAUDE_PLUGIN_ROOT:root}
    });
    assert.equal(result.status,0,result.stderr);
    assert.equal(result.stdout,raw('hooks/' + file + '.json'));
  }
});

const ps = process.platform === 'win32' ? 'powershell.exe' : 'pwsh';
const hasPS = !spawnSync(ps,['-NoProfile','-Command','exit 0']).error;
test('the PowerShell variant runs the engine, or writes the packaged file without node', {skip:!hasPS}, t => {
  const bin = mkdtempSync(join(tmpdir(),'rg-empty-'));
  t.after(()=>rmSync(bin,{recursive:true,force:true}));
  const shell = posix ? which(ps) : ps;
  for (const [event,file] of EVENTS) {
    const inner = handler(event).commandWindows.match(/^powershell\.exe -NoProfile -NonInteractive -Command "([^"]+)"$/);
    assert(inner);
    const args = ['-NoProfile','-NonInteractive','-Command',inner[1]];
    const stdin = JSON.stringify({hook_event_name:event, prompt:'ok', agent_type:'Explore', source:'startup'});
    const withNode = spawnSync(shell,args,{input:stdin, encoding:'utf8', timeout:20000, env:env({PLUGIN_ROOT:root})});
    assert.equal(withNode.status,0,withNode.stderr);
    assert.deepEqual(JSON.parse(withNode.stdout),JSON.parse(cli(event,stdin).stdout),event);
    const without = spawnSync(shell,args,{input:stdin, encoding:'utf8', timeout:20000,
      env:{...process.env, PATH:bin, PLUGIN_ROOT:root}});
    assert.equal(without.status,0,without.stderr);
    assert.equal(without.stdout,raw('hooks/' + file + '.json'),event);
  }
});

test('the design notes quote current guidance sizes and the README documents the controls', () => {
  const roles = Object.values(cues.agent).map(cue => lines(agentCore,cue).length);
  const every = lines(core,cues.submit.logs,cues.submit.paste,cues.submit.links,cues.submit.files);
  const rows = [
    ['Session start, resume, clear, compaction or fork', session.length],
    ['Ordinary turn', core.length],
    ['Turn with all four cues', every.length],
    ['Short follow-up, or any turn in lite mode', cues.brief.length],
    ['Starred message, slash command or host event', 0],
    ['Subagent', agentCore.length],
    ['Subagent with a role cue, longest', Math.max(...roles)]
  ];
  const design = raw('docs/design.md');
  for (const [label, size] of rows) assert(design.includes('| ' + label + ' | ' + size + ' |'), label);
  const readme = raw('README.md');
  for (const word of ['RGENHANCE_MODE','`full`','`lite`','`off`','`*`']) assert(readme.includes(word), word);
});

test('image placeholders in the prompt text count as attached files', () => {
  assert.equal(submit('[Image #1]'), lines(cues.brief,cues.submit.files));
  assert.equal(submit('[Image #2] Why does this button render behind the frame on mobile?'), lines(core,cues.submit.files));
  assert.equal(submit('Image #1 is not a placeholder without brackets, so this stays an ordinary turn.'), core);
});
