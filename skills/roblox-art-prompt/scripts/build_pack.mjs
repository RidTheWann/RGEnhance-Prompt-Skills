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
    fields(item, where, ['id', 'route', 'subject'], ['ratio', 'background', 'text']);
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
    const parts = [subject.replace(/\.+$/, '') + '.', ratio + ' Roblox ' + label + '.', direction];
    if (background === 'alpha') {
      parts.push('Keep every edge inside a continuous transparent margin, with highlights confined to the silhouette.');
      if (route === 'ui') parts.push('Match the visible widget itself to ' + ratio + ', with equal fractional padding on each axis.');
    }
    parts.push(brief.replace(/\.+$/, '') + '.', backgrounds[background],
      lettering(item.text === undefined ? {mode:'none'} : item.text, id));
    return { id, route, ratio, background, prompt: parts.join(' ') };
  });
  return { style, assets };
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  try {
    const { values, positionals } = parseArgs({allowPositionals:true, options:{plain:{type:'boolean'}}});
    if (positionals.length !== 1) throw Error('Usage: node build_pack.mjs BRIEF.json [--plain]');
    const result = buildPack(JSON.parse(readFileSync(positionals[0], 'utf8').replace(/^\uFEFF/, '')));
    console.log(values.plain ? result.assets.map(a => a.prompt).join('\n\n') : JSON.stringify(result, null, 2));
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
