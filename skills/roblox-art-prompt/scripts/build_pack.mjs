import { readFileSync } from 'node:fs';
import { parseArgs } from 'node:util';
import { pathToFileURL } from 'node:url';

const surfaces = {
  thumbnail: ['16:9', 'opaque', 'Stage one gameplay moment with a clear focal point, separated foreground, action and distance.'],
  'game-icon': ['1:1', 'opaque', 'Center a bold hero silhouette with strong value separation and simple depth at small sizes.'],
  cutout: ['1:1', 'alpha', 'Center one complete isolated element. Keep all contours, highlights and effects inside a clear margin.'],
  ui: ['auto', 'alpha', 'Keep the content area quiet, with clean scalable edges and corner details inside the bounds.'],
  badge: ['1:1', 'alpha', 'Compose a compact achievement emblem. Keep identifying details inside a circular safe area.'],
  pass: ['1:1', 'opaque', 'Emphasize one benefit symbol. Keep identifying details inside a circular safe area.'],
  'pixel-item': ['1:1', 'alpha', 'Draw a complete isolated sprite on a uniform pixel grid with hard edges, few colors and no smoothing.'],
  tile: ['1:1', 'opaque', 'Use an orthographic view, even light and seamless repeats on both axes. Match opposite edges.'],
};
const backgrounds = {
  alpha: 'Use true alpha outside the artwork, without a matte, checkerboard or scenery.',
  opaque: 'Paint the entire canvas edge to edge with an opaque background.',
};

const roles = ['style', 'content', 'layout', 'palette'];
// Double quotes in common scripts; apostrophes and single quotes are left alone.
const quoted = /"([^"]+)"|\u201c([^\u201d]+)\u201d|\u201e([^\u201c\u201d]+)[\u201c\u201d]|\u00ab([^\u00bb]+)\u00bb|\u300c([^\u300d]+)\u300d|\u300e([^\u300f]+)\u300f/g;

function series(items) {
  return items.length === 1 ? items[0] : items.slice(0, -1).join(', ') + ' and ' + items[items.length - 1];
}

function fields(obj, where, required, optional = []) {
  if (!obj || typeof obj !== 'object' || Array.isArray(obj)) throw Error(where + ' must be an object');
  for (const key of required) if (!Object.hasOwn(obj, key)) throw Error(where + ' missing ' + key);
  for (const key of Object.keys(obj)) {
    if (![...required, ...optional].includes(key)) throw Error(where + ' unknown field ' + key);
  }
}

function word(value, where) {
  if (typeof value !== 'string' || !value.trim()) throw Error(where + ' must be a non-empty string');
  return value.trim();
}

function sentence(value, where) {
  const text = word(value, where).replace(/\.+$/, '');
  if (!text) throw Error(where + ' must contain words');
  return text;
}

function avoidance(list, id) {
  const where = id + '.avoid';
  if (!Array.isArray(list) || list.length < 1 || list.length > 12) throw Error(where + ' must list 1 to 12 items');
  const items = list.map((item, i) => sentence(item, where + '[' + i + ']'));
  if (new Set(items.map(item => item.toLowerCase())).size !== items.length) throw Error(where + ' has a duplicate item');
  return 'Avoid ' + series(items) + '.';
}

function referencing(list, id) {
  const where = id + '.refs';
  if (!Array.isArray(list) || !list.length) throw Error(where + ' must be a non-empty array');
  const used = new Set();
  return list.map((ref, i) => {
    const at = where + '[' + i + ']';
    fields(ref, at, ['role', 'note']);
    const role = word(ref.role, at + '.role');
    if (!roles.includes(role) || used.has(role)) throw Error(at + ' invalid or duplicate role ' + role);
    used.add(role);
    return 'Use the attached ' + role + ' reference only for ' + sentence(ref.note, at + '.note') + '.';
  });
}

function lettering(spec, id) {
  const where = id + '.text';
  fields(spec, where, ['mode'], ['copy', 'position', 'font', 'reserve']);
  if (spec.mode === 'none') {
    fields(spec, where, ['mode']);
    return 'Exclude lettering, digits, signatures and watermarks, no text';
  }
  if (spec.mode === 'live') {
    fields(spec, where, ['mode', 'reserve']);
    return 'Leave ' + word(spec.reserve, where + '.reserve') +
      ' blank for a live UI overlay. Exclude printed glyphs and watermarks, no text';
  }
  if (spec.mode !== 'baked') throw Error(where + '.mode must be none, live or baked');
  word(spec.copy, where + '.copy'); // Validate without changing intentional whitespace.
  const pos = word(spec.position, where + '.position');
  const font = spec.font === undefined
    ? 'legible project lettering with high contrast against the local background'
    : word(spec.font, where + '.font');
  const reserve = spec.reserve === undefined ? '' :
    'Leave ' + word(spec.reserve, where + '.reserve') + ' blank for a live UI overlay. ';
  return reserve + 'Render only ' + JSON.stringify(spec.copy) + ' at ' + pos +
    '. Typography: ' + font + '. No other lettering or watermarks.';
}

export function buildPack(data) {
  fields(data, 'pack', ['style', 'assets']);
  const { style } = data;
  fields(style, 'style', ['name', 'version', 'brief']);
  word(style.name, 'style.name');
  if (!Number.isSafeInteger(style.version) || style.version < 1)
    throw Error('style.version must be a positive integer');
  const brief = word(style.brief, 'style.brief');
  if (!Array.isArray(data.assets) || !data.assets.length) throw Error('assets must be a non-empty array');
  const seen = new Set();
  const assets = data.assets.map((item, index) => {
    const where = 'assets[' + index + ']';
    fields(item, where, ['id', 'route', 'subject'], ['ratio', 'background', 'text', 'avoid', 'refs']);
    const id = word(item.id, where + '.id');
    if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(id) || seen.has(id)) throw Error(where + ' invalid or duplicate id ' + id);
    seen.add(id);
    const route = word(item.route, id + '.route');
    if (!Object.hasOwn(surfaces, route)) throw Error(id + ' unknown route ' + route);
    const [shape, bg, direction] = surfaces[route];
    const ratio = item.ratio === undefined ? shape : word(item.ratio, id + '.ratio');
    if (!/^[1-9][0-9]*:[1-9][0-9]*$/.test(ratio)) throw Error(id + ' requires a positive W:H ratio');
    const background = item.background === undefined ? bg : word(item.background, id + '.background');
    if (!Object.hasOwn(backgrounds, background) || (route === 'tile' && background !== 'opaque'))
      throw Error(id + ' invalid background ' + background);
    const subject = word(item.subject, id + '.subject');
    const label = route === 'ui' ? 'UI' : route.replace('-', ' ');
    const parts = [subject.replace(/\.+$/, '') + '.', ratio + ' Roblox ' + label + '.'];
    if (item.refs !== undefined) parts.push(...referencing(item.refs, id));
    parts.push(direction);
    if (background === 'alpha') {
      parts.push('Keep every edge inside a continuous transparent margin, with highlights confined to the silhouette.');
      if (route === 'ui') parts.push('Match the visible widget itself to ' + ratio + ', with equal fractional padding on each axis.');
    }
    parts.push(brief.replace(/\.+$/, '') + '.', backgrounds[background]);
    if (item.avoid !== undefined) parts.push(avoidance(item.avoid, id));
    const text = item.text === undefined ? {mode:'none'} : item.text;
    parts.push(lettering(text, id));
    const words = [...subject.matchAll(quoted)].map(m => m.slice(1).find(Boolean).trim()).filter(Boolean);
    const warnings = text.mode !== 'baked' && words.length ? ['Subject quotes ' + series(words.map(w => JSON.stringify(w))) +
      ' while text mode is ' + text.mode + ': image models tend to draw quoted words. ' +
      'Use baked text to show them, or describe them without quotes.'] : [];
    return { id, route, ratio, background, prompt: parts.join(' '), ...(warnings.length ? {warnings} : {}) };
  });
  return { style, assets };
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  try {
    const { values, positionals } = parseArgs({allowPositionals:true, options:{plain:{type:'boolean'}}});
    if (positionals.length !== 1) throw Error('Usage: node build_pack.mjs BRIEF.json [--plain]');
    const result = buildPack(JSON.parse(readFileSync(positionals[0], 'utf8').replace(/^\uFEFF/, '')));
    console.log(values.plain ? result.assets.map(a => a.prompt).join('\n\n') : JSON.stringify(result, null, 2));
    if (values.plain) for (const a of result.assets) for (const w of a.warnings ?? []) console.error(a.id + ': ' + w);
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
