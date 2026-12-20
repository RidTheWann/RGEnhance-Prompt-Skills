// Read the default image of a PNG. No conversion or output image is written.
import { readFileSync, statSync } from 'node:fs';
import { basename } from 'node:path';
import { pathToFileURL } from 'node:url';
import { inflateSync, crc32 } from 'node:zlib';

const maxBytes = 128 * 1024 * 1024;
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

export function audit(bytes) {
  const {header, palette, transparency, compressed} = parse(bytes);
  const width = header.readUInt32BE(), height = header.readUInt32BE(4);
  const depth = header[8], type = header[9];
  if (!width || !height || width * height > 32 * 1024 * 1024) throw Error('Invalid dimensions or pixel limit exceeded');
  if (!formats.get(type)?.includes(depth) || header[10] || header[11] || header[12] > 1)
    throw Error('Invalid PNG encoding');
  const bits = [1, 0, 3, 1, 2, 0, 4][type] * depth;
  const stride = Math.ceil(bits / 8);
  const alpha = alphaReader(type, depth, stride, palette, transparency);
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
      }
      previous = row;
    }
  }
  if (pos !== raw.length) throw Error('Unexpected PNG scanline data');
  return {
    canvas:[width, height], canvas_aspect:width / height,
    transparent_fraction:transparent / (width * height),
    any_alpha:any.result(), half_alpha:half.result(),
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
