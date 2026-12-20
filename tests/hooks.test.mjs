import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {cpSync, mkdtempSync, readFileSync, readdirSync, rmSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {tmpdir} from 'node:os';

const root = fileURLToPath(new URL('../', import.meta.url));
const read = file => JSON.parse(readFileSync(join(root,file),'utf8'));
const events = new Map([['UserPromptSubmit','submit'],['SubagentStart','agent']]);

function command(event) {
  const groups = read('hooks/hooks.json').hooks[event];
  assert.equal(groups.length,1);
  assert.deepEqual(Object.keys(groups[0]),['hooks']);
  assert.equal(groups[0].hooks.length,1);
  const [handler] = groups[0].hooks;
  assert.equal(handler.type,'command');
  assert.equal(handler.async,undefined);
  assert(handler.timeout > 0 && handler.timeout <= 5);
  return handler;
}

test('one synchronous hook per submission and agent, with default plugin discovery', () => {
  assert.deepEqual(Object.keys(read('hooks/hooks.json').hooks).sort(),[...events.keys()].sort());
  const plugin = read('.claude-plugin/plugin.json');
  assert.equal(plugin.hooks,undefined);
  assert.deepEqual(plugin.network.hosts,[]);
  for (const [event,file] of events) {
    const hook = command(event);
    assert(hook.command.includes('/hooks/' + file + '.json'));
    assert(hook.commandWindows.includes(file + '.json'));
    const payload = read('hooks/' + file + '.json');
    assert.deepEqual(Object.keys(payload),['hookSpecificOutput']);
    assert.deepEqual(Object.keys(payload.hookSpecificOutput).sort(),['additionalContext','hookEventName']);
    const {hookEventName, additionalContext} = payload.hookSpecificOutput;
    assert.equal(hookEventName,event);
    assert(additionalContext.length > 100 && additionalContext.length <= 1100);
    assert(!/\bhttps?:|\$\{|\{\{/.test(additionalContext));
  }
});

const ps = process.platform === 'win32' ? 'powershell.exe' : 'pwsh';
const hasPS = !spawnSync(ps,['-NoProfile','-Command','exit 0']).error;
for (const host of ['sh','powershell']) {
  const windows = host === 'powershell';
  const skip = windows ? !hasPS : process.platform === 'win32';
  test(host + ' returns only the packaged context for every input without touching the project', {skip}, t => {
    const dir = mkdtempSync(join(tmpdir(),'rg space '));
    t.after(()=>rmSync(dir,{recursive:true,force:true}));
    const plugin = join(dir,"user's plugin & assets");
    cpSync(join(root,'hooks'),join(plugin,'hooks'),{recursive:true});
    for (const [event,file] of events) {
      const handler = command(event);
      const expected = read('hooks/' + file + '.json');
      const win = handler.commandWindows.match(/^powershell\.exe -NoProfile -NonInteractive -Command "([^"]+)"$/);
      assert(win);
      const args = windows ? ['-NoProfile','-NonInteractive','-Command',win[1]] : ['-c',handler.command];
      for (const prompt of ['','secret-π\n$(echo injected)\n"{}"','一'.repeat(10000)]) {
        const result = spawnSync(windows ? ps : 'sh',args,{
          cwd:dir, input:JSON.stringify({hook_event_name:event,prompt,agent_type:prompt}),
          encoding:'utf8', timeout:5000,
          env:{...process.env,CLAUDE_PLUGIN_ROOT:plugin,PLUGIN_ROOT:plugin}
        });
        assert.equal(result.status,0,result.stderr);
        assert.equal(result.stderr,'');
        assert.deepEqual(JSON.parse(result.stdout),expected);
      }
    }
    assert.deepEqual(readdirSync(dir),["user's plugin & assets"]);
  });
}
