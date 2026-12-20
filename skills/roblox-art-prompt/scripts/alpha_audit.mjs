// Read the default image of a PNG. No conversion or output image is written.
import { readFileSync, statSync } from 'node:fs';
import { basename } from 'node:path';
import { pathToFileURL } from 'node:url';
import { inflateSync, crc32 } from 'node:zlib';

const maxBytes = 128 * 1024 * 1024;
const colorCap = 65536;
const adam7 = [[0,0,8,8], [4,0,8,8], [0,4,4,8], [2,0,4,4], [0,2,2,4], [1,0,2,2], [0,1,1,2]];
const formats = new Map([
  [0, [1, 2, 4, 8, 16]], [2, [8, 16]], [3, [1, 2, 4, 8]], [4, [8, 16]], [6, [8, 16]],
]);

function parse(bytes) {
  if (bytes.subarray(0, 8).toString('hex') !== '89504e470d0a1a0a') throw Error('Invalid PNG signature');
  let header, palette, transparency;
  const parts = [];
  for (let pos = 8; pos + 12 <= bytes.length;) {
    const len = bytes.readUInt32BE(pos);
    const type = bytes.toString('latin1', pos + 4, pos + 8);
    const end = pos + 8 + len;
    if (end + 4 > bytes.length || crc32(bytes.subarray(pos + 4, end)) !== bytes.readUInt32BE(end))
      throw Error('Truncated or damaged PNG chunk');
    const data = bytes.subarray(pos + 8, end);
    pos = end + 4;
    if (!header) {
      if (type !== 'IHDR' || len !== 13) throw Error('Missing PNG header');
      header = data;
    } else if (type === 'PLTE') palette = data;
    else if (type === 'tRNS') transparency = data;
    else if (type === 'IDAT') parts.push(data);
    else if (type === 'IEND' && len === 0 && parts.length) {
      return {header, palette, transparency, compressed:Buffer.concat(parts)};
    } else if (/^[A-Z]/.test(type)) throw Error('Unexpected critical PNG chunk');
  }
  throw Error('Incomplete PNG');
}

function unfilter(row, previous, stride, filter) {
  if (filter > 4) throw Error('Invalid PNG scanline filter');
  if (!filter) return;
  for (let i = 0; i < row.length; i++) {
    const left = i >= stride ? row[i - stride] : 0;
    const up = previous[i];
    if (filter === 1) row[i] += left;
    if (filter === 2) row[i] += up;
    if (filter === 3) row[i] += (left + up) >> 1;
    if (filter === 4) {
      const corner = i >= stride ? previous[i - stride] : 0;
      const a = Math.abs(up - corner);
      const b = Math.abs(left - corner);
      const c = Math.abs(left + up - 2 * corner);
      row[i] += a <= b && a <= c ? left : b <= c ? up : corner;
    }
  }
}

function alphaReader(type, depth, stride, palette, trns) {
  if (type === 4 || type === 6) {
    const offset = stride - depth / 8;
    return (row, i) => row[i * stride + offset];
  }
  if (type === 3 || depth < 8) {
    const mask = (1 << depth) - 1;
    if (type === 3 && (!palette || palette.length % 3 || palette.length > (mask + 1) * 3))
      throw Error('Invalid PNG palette');
    const key = type === 0 && trns ? trns.readUInt16BE() : -1;
    return (row, i) => {
      const bit = i * depth;
      const index = (row[bit >> 3] >> (8 - depth - bit % 8)) & mask;
      if (type === 0) return index === key ? 0 : 255;
      if (index * 3 >= palette.length) throw Error('Palette index out of range');
      return trns?.[index] ?? 255;
    };
  }
  if (!trns) return () => 255;
  const channels = type === 0 ? 1 : 3;
  if (trns.length !== channels * 2) throw Error('Invalid PNG color key');
  return (row, i) => {
    for (let j = 0; j < channels; j++) {
      const pos = i * stride + j * depth / 8;
      if ((depth === 8 ? row[pos] : row.readUInt16BE(pos)) !== trns.readUInt16BE(j * 2)) return 255;
    }
    return 0;
  };
}

// Write 8-bit RGB for pixel i of a row; 16-bit samples keep their high byte.
function colorReader(type, depth, stride, palette) {
  if (type === 3 || depth < 8) {
    const mask = (1 << depth) - 1;
    return (row, i, out, at) => {
      const bit = i * depth;
      const value = (row[bit >> 3] >> (8 - depth - bit % 8)) & mask;
      if (type === 3) palette.copy(out, at, value * 3, value * 3 + 3);
      else out.fill(value * 255 / mask, at, at + 3);
    };
  }
  if (type === 0 || type === 4) return (row, i, out, at) => out.fill(row[i * stride], at, at + 3);
  const step = depth / 8;
  return (row, i, out, at) => {
    const pos = i * stride;
    out[at] = row[pos];
    out[at + 1] = row[pos + step];
    out[at + 2] = row[pos + 2 * step];
  };
}

// Longest run of positions first..last where each one matches the one before it.
function longestRun(first, last, same) {
  let best = null;
  for (let start = first, k = first + 1; k <= last + 1; k++) {
    if (k <= last && same(k)) continue;
    if (k - 1 > start && (!best || k - 1 - start > best[1] - best[0])) best = [start, k - 1];
    start = k;
  }
  return best;
}

// Surface checks over decoded RGBA: alpha quality, edge halos, the circle a badge is cropped to,
// tile seams and the stretchable runs a 9-slice center can use.
function surface(px, width, height, tolerance) {
  const levels = new Set(), colors = new Set();
  const square = width === height, radius = width / 2;
  let partial = 0, capped = false, opaque = true;
  let edge = 0, light = 0, dark = 0, solid = 0, outside = 0;
  let left = width, top = height, right = -1, bottom = -1;
  for (let y = 0, i = 0; y < height; y++) {
    for (let x = 0; x < width; x++, i++) {
      const at = i * 4, a = px[at + 3];
      levels.add(a);
      if (a < 255) opaque = false;
      if (!a) continue;
      left = Math.min(left, x);
      top = Math.min(top, y);
      right = Math.max(right, x);
      bottom = Math.max(bottom, y);
      if (a < 255) partial++;
      const key = px.readUInt32BE(at);
      if (colors.size < colorCap) colors.add(key);
      else if (!colors.has(key)) capped = true;
      if (a >= 128) {
        solid++;
        if (square && (x + 0.5 - radius) ** 2 + (y + 0.5 - radius) ** 2 > radius ** 2) outside++;
      }
      if ((x && !px[at - 1]) || (x + 1 < width && !px[at + 7])
        || (y && !px[at - width * 4 + 3]) || (y + 1 < height && !px[at + width * 4 + 3])) {
        edge++;
        if (Math.min(px[at], px[at + 1], px[at + 2]) >= 224) light++;
        else if (Math.max(px[at], px[at + 1], px[at + 2]) <= 32) dark++;
      }
    }
  }
  const step = (i, j) => (Math.abs(px[i * 4] - px[j * 4]) + Math.abs(px[i * 4 + 1] - px[j * 4 + 1])
    + Math.abs(px[i * 4 + 2] - px[j * 4 + 2])) / 3;
  const wrap = (lines, length, index) => {
    if (!opaque || length < 2) return null;
    let seam = 0, inner = 0;
    for (let line = 0; line < lines; line++) {
      seam += step(index(line, length - 1), index(line, 0));
      for (let k = 1; k < length; k++) inner += step(index(line, k - 1), index(line, k));
    }
    return {edge:seam / lines, interior:inner / (lines * (length - 1))};
  };
  const same = (i, j) => {
    if (!px[i * 4 + 3] && !px[j * 4 + 3]) return true;
    for (let c = 0; c < 4; c++) if (Math.abs(px[i * 4 + c] - px[j * 4 + c]) > tolerance) return false;
    return true;
  };
  const column = x => {
    for (let y = 0; y < height; y++) if (!same(y * width + x - 1, y * width + x)) return false;
    return true;
  };
  const row = y => {
    for (let x = 0; x < width; x++) if (!same((y - 1) * width + x, y * width + x)) return false;
    return true;
  };
  return {
    partial_alpha_fraction:partial / (width * height), alpha_levels:levels.size,
    colors:colors.size, colors_capped:capped,
    fringe:edge ? {pixels:edge, light_fraction:light / edge, dark_fraction:dark / edge} : null,
    circle_overflow:square && solid ? outside / solid : null,
    wrap_x:wrap(height, width, (y, x) => y * width + x),
    wrap_y:wrap(width, height, (x, y) => y * width + x),
    slice:right < 0 ? {x:null, y:null} : {x:longestRun(left, right, column), y:longestRun(top, bottom, row)},
  };
}

function bounds(width, height) {
  let left = width, top = height, right = -1, bottom = -1;
  return {
    add(x, y) {
      left = Math.min(left, x);
      top = Math.min(top, y);
      right = Math.max(right, x);
      bottom = Math.max(bottom, y);
    },
    result() {
      return right < 0 ? null : {
        insets_ltrb:[left, top, width - right - 1, height - bottom - 1],
        aspect:(right - left + 1) / (bottom - top + 1),
      };
    },
  };
}

export function audit(bytes, options = {}) {
  if (!options || typeof options !== 'object' || Array.isArray(options)) throw Error('Options must be an object');
  for (const key of Object.keys(options))
    if (key !== 'maxCheckPixels' && key !== 'tolerance') throw Error('Unknown option ' + key);
  const {maxCheckPixels = 16777216, tolerance = 2} = options;
  if (!Number.isSafeInteger(maxCheckPixels) || maxCheckPixels < 0) throw Error('maxCheckPixels must be a nonnegative integer');
  if (!Number.isInteger(tolerance) || tolerance < 0 || tolerance > 255) throw Error('tolerance must be an integer from 0 to 255');
  const {header, palette, transparency, compressed} = parse(bytes);
  const width = header.readUInt32BE(), height = header.readUInt32BE(4);
  const depth = header[8], type = header[9];
  if (!width || !height || width * height > 32 * 1024 * 1024) throw Error('Invalid dimensions or pixel limit exceeded');
  if (!formats.get(type)?.includes(depth) || header[10] || header[11] || header[12] > 1)
    throw Error('Invalid PNG encoding');
  const bits = [1, 0, 3, 1, 2, 0, 4][type] * depth;
  const stride = Math.ceil(bits / 8);
  const alpha = alphaReader(type, depth, stride, palette, transparency);
  const color = colorReader(type, depth, stride, palette);
  const px = width * height <= maxCheckPixels ? Buffer.alloc(width * height * 4) : null;
  const passes = header[12] ? adam7 : [[0,0,1,1]];
  const raw = inflateSync(compressed, {maxOutputLength:maxBytes});
  const any = bounds(width, height), half = bounds(width, height);
  let pos = 0, transparent = 0;
  for (const [x0,y0,dx,dy] of passes) {
    if (width <= x0 || height <= y0) continue;
    const columns = Math.ceil((width - x0) / dx);
    const length = Math.ceil(columns * bits / 8);
    let previous = Buffer.alloc(length);
    for (let y = y0; y < height; y += dy) {
      if (pos + 1 + length > raw.length) throw Error('Truncated PNG row');
      const filter = raw[pos++];
      const row = raw.subarray(pos, pos + length);
      pos += length;
      unfilter(row, previous, stride, filter);
      for (let i = 0; i < columns; i++) {
        const value = alpha(row, i);
        if (value === 0) transparent++;
        else any.add(x0 + i * dx, y);
        if (value >= 128) half.add(x0 + i * dx, y);
        if (px) {
          const at = (y * width + x0 + i * dx) * 4;
          color(row, i, px, at);
          px[at + 3] = value;
        }
      }
      previous = row;
    }
  }
  if (pos !== raw.length) throw Error('Unexpected PNG scanline data');
  return {
    canvas:[width, height], canvas_aspect:width / height,
    transparent_fraction:transparent / (width * height),
    any_alpha:any.result(), half_alpha:half.result(),
    checks:px ? surface(px, width, height, tolerance) : null,
  };
}

if (process.argv[1] && pathToFileURL(process.argv[1]).href === import.meta.url) {
  try {
    const files = process.argv.slice(2);
    if (!files.length) throw Error('Usage: node alpha_audit.mjs FILE.png [...]');
    const results = files.map(file => {
      const info = statSync(file);
      if (!info.isFile() || info.size > maxBytes) throw Error('Expected a PNG file up to 128 MiB');
      return {name:basename(file), ...audit(readFileSync(file))};
    });
    console.log(JSON.stringify(results, null, 2));
  } catch (err) {
    console.error(err.message);
    process.exitCode = 2;
  }
}
