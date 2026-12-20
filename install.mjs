// Offline installation. Resolve the bundle relative to this script, never to the caller.
import { cpSync, lstatSync, readFileSync, readdirSync, realpathSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { homedir } from 'node:os';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const base = fileURLToPath(new URL('.', import.meta.url));
const clients = { codex: '.agents', claude: '.claude' };
const manifest = JSON.parse(readFileSync(join(base, '.claude-plugin/plugin.json'), 'utf8'));
const names = manifest.skills.map(path => {
  if (!/^\.\/skills\/(?:prompt-[a-z0-9-]+|roblox-[a-z0-9-]+)$/.test(path)) throw Error('Invalid skill path');
  return path.slice('./skills/'.length);
});

function directory(path) {
  const stat = lstatSync(path, { throwIfNoEntry: false });
  if (!stat) return false;
  if (!stat.isDirectory() || stat.isSymbolicLink()) throw Error('Expected a real directory at ' + path);
  return true;
}

function listFiles(root, dir = '') {
  const files = [];
  for (const entry of readdirSync(join(root, dir), { withFileTypes: true })) {
    const rel = join(dir, entry.name);
    if (entry.isSymbolicLink()) throw Error('Unexpected link at ' + join(root, rel));
    if (entry.isFile()) files.push(rel);
    else if (entry.isDirectory()) {
      if (entry.name !== '__pycache__') files.push(...listFiles(root, rel));
    } else throw Error('Unsupported entry ' + rel);
  }
  return files.sort();
}

export function install(root, client = 'both', skill, check = false) {
  root = realpathSync(root);
  directory(root);
  if (client !== 'both' && !Object.hasOwn(clients, client)) throw Error('Unknown client');
  if (skill !== undefined && !names.includes(skill)) throw Error('Unknown skill');
  const pending = [];
  let matches = true;
  for (const name of skill ? [skill] : names) {
    const source = join(base, 'skills', name);
    directory(join(base, 'skills'));
    directory(source);
    const files = listFiles(source);
    if (!files.includes('SKILL.md')) throw Error('Missing SKILL.md in ' + source);
    for (const [id, folder] of Object.entries(clients)) {
      if (client !== 'both' && client !== id) continue;
      const parent = join(root, folder, 'skills');
      const dest = join(parent, name);
      directory(join(root, folder));
      directory(parent);
      if (directory(dest)) {
        const current = listFiles(dest);
        const identical = current.length === files.length && files.every((file, i) =>
          file === current[i] && readFileSync(join(source, file)).equals(readFileSync(join(dest, file))));
        if (!identical && !check) throw Error('Back up or move the existing skill first: ' + dest);
        if (!identical) matches = false;
        console.log((identical ? 'Already installed: ' : 'Different: ') + dest);
      } else if (check) {
        matches = false;
        console.log('Missing: ' + dest);
      } else pending.push({source, dest});
    }
  }
  for (const {source, dest} of pending) {
    cpSync(source, dest, { recursive: true, force: false, errorOnExist: true,
      filter: path => !path.endsWith('__pycache__') });
    console.log('Installed: ' + dest);
  }
  return matches;
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href === import.meta.url) {
  try {
    const { values, positionals } = parseArgs({allowPositionals: true, options: {
      project: {type:'string'}, user: {type:'boolean'}, skill: {type:'string'}, check: {type:'boolean'}, help: {type:'boolean'}
    }});
    if (values.help) {
      console.log('node install.mjs [both|codex|claude] [--project DIR | --user] [--skill NAME] [--check]');
      console.log(names.join('\n'));
    } else {
      if (positionals.length > 1 || (values.user && values.project !== undefined) || values.project === '')
        throw Error('Invalid arguments. Use --help.');
      if (!install(values.project ?? homedir(), positionals[0], values.skill, values.check)) process.exitCode = 1;
    }
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
