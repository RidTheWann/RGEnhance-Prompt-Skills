// End-of-turn check: when the user asked for work and the reply hands the request back as a prompt, the agent is told
// once to carry it out. Between the message and the reply only two labels and the turn id are kept, in the plugin's own
// data folder. Without that folder, or when anything is unclear, the check stays silent.
import {createHash} from 'node:crypto';
import {mkdirSync, readFileSync, readdirSync, rmSync, statSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {mentionsPrompt, workIn} from './message.mjs';

const KEEP_MS = 30 * 24 * 60 * 60 * 1000;
const MARKER_NAME = /^[0-9a-f]{32}$/;
const MARKER = /^(work|prompt|other) ([a-z]*) ([\w-]*)$/;

const REPLY_MAX = 200_000;   // characters of a reply that are looked at
const BLOCK_MIN = 150;       // a shorter block is an example or a snippet
const SHARE_MIN = 0.35;      // of the reply that the block has to fill

// ---- The marker between a message and its reply --------------------------------------------------------------------

function markerFolder(env) {
  const base = env?.CLAUDE_PLUGIN_DATA || env?.PLUGIN_DATA;
  return base ? join(base,'turns') : null;
}

function markerFile(record, env) {
  const folder = markerFolder(env);
  if (!folder || typeof record?.session_id !== 'string' || !record.session_id) return null;
  return join(folder,createHash('sha256').update(record.session_id).digest('hex').slice(0,32));
}

function turnOf(record) {
  const id = record?.prompt_id ?? record?.turn_id;
  return typeof id === 'string' && /^[\w-]{1,100}$/.test(id) ? id : '';
}

function recall(file) {
  try {
    const [, wants, lens, turn] = MARKER.exec(readFileSync(file,'utf8')) ?? [];
    return wants ? {wants, lens:lens || null, turn} : null;
  } catch {
    return null;
  }
}

// A session that asked for prompt text keeps that label, because its follow-ups are usually about the same prompt.
// An explicit task for the enhancer is work again.
export function remember(record, message, env) {
  const file = markerFile(record,env);
  if (!file) return;
  const explicit = message.wants === 'work' && message.request !== null;
  const leave = message.skip || message.brief || message.media || message.planMode || message.wants !== 'work';
  const wants = message.wants === 'prompt' || (!explicit && recall(file)?.wants === 'prompt') ? 'prompt' : leave ? 'other' : 'work';
  // A request to improve and then run may show the prompt, so without a kind of work the strict check applies.
  const lens = message.request === 'both' ? '' : message.lens ?? '';
  mkdirSync(markerFolder(env),{recursive:true});
  writeFileSync(file,`${wants} ${lens} ${turnOf(record)}`,{mode:0o600});
}

export function forgetOld(env, now = Date.now()) {
  const folder = markerFolder(env);
  if (!folder) return;
  for (const name of readdirSync(folder)) {
    if (MARKER_NAME.test(name) && now - statSync(join(folder,name)).mtimeMs > KEEP_MS) rmSync(join(folder,name),{force:true});
  }
}

// ---- Does the reply hand the request back? -------------------------------------------------------------------------

const FENCE = /^ {0,3}(?:```|~~~)/m;
const PROSE = /^(?:|text|txt|plain|plaintext|markdown|md|prompt|xml)$/i;
const TITLE = /^\s*(?:#{1,6}\s|\*\*|__)?[^\n]{0,60}(?:prompt|brief)[^\n]{0,60}$/i;

// Text blocks of the reply: fenced prose, block quotes, or what follows a line that announces a prompt.
function proseBlocks(reply) {
  const blocks = [];
  let fence = null, quote = [], titled = -1, at = 0;
  const endQuote = () => { if (quote.length) blocks.push(quote.join('\n')); quote = []; };
  for (const line of reply.split('\n')) {
    const next = at + line.length + 1;
    const mark = /^ {0,3}(`{3,}|~{3,})\s*([\w-]*)/.exec(line);
    if (fence) {
      if (mark && !mark[2] && mark[1][0] === fence.mark[0] && mark[1].length >= fence.mark.length) {
        if (fence.prose) blocks.push(reply.slice(fence.from,at));
        fence = null;
      }
    } else if (mark) {
      endQuote();
      fence = {mark:mark[1], prose:PROSE.test(mark[2]), from:next};
      titled = -2;                                         // the fence, not the title, marks the block
    } else if (/^ {0,3}>/.test(line)) quote.push(line.replace(/^ {0,3}> ?/,''));
    else {
      endQuote();
      if (titled === -1 && line.length <= 130 && TITLE.test(line) && /^\s*(?:#|\*\*|__)|:\s*(?:\*\*|__)?\s*$/.test(line)) titled = next;
    }
    at = next;
  }
  if (fence?.prose) blocks.push(reply.slice(fence.from));
  endQuote();
  if (titled >= 0) blocks.push(reply.slice(titled));
  return blocks.map(block => block.trim());
}

const FAMILY = {build:'change', improve:'change', edit:'change', fix:'change', operate:'change',
  explain:'answer', diagnose:'answer', research:'answer', review:'answer', write:'text', ideas:'text', transform:'text', plan:'plan'};
const SPEC = /^\s*(?:[-*#]+\s*)*(?:\*\*)?(?:ketentuan|kebutuhan|perilaku|persyaratan|batasan|tujuan|konteks|detail|format|gaya|keluaran|kriteria|setelah selesai|kalau sudah selesai|jangan|pastikan|berikan|gunakan|sertakan|requirements?|constraints?|goal|context|deliverables?|output|acceptance|when (?:done|finished)|do not|don't|make sure|ensure|keep|include|return|report)(?![\w-])/i;
const NOT_DONE = /belum (?:saya |aku |ku)?(?:di|mem)?(?:buat|kerjakan|ubah|perbaiki|tulis)(?![\w-])|(?:haven't|have not|didn't|did not) (?:built|build|created?|made|make|run|started?|written|write|changed?|implement(?:ed)?)/i;
const OFFER = /(?:bilang|balas|ketik|jawab)(?: \w+){0,2} ?["'\u201c]?(?:jalankan|kerjakan|lanjut|gas|jawab|saja)|(?:kalau|jika|bila|mau|ingin)[^.\n]{0,70}(?:langsung|saya|aku)[^.\n]{0,40}(?:kerjakan|jalankan|buatkan|perbaiki|jawab|jelaskan|tuliskan|mengerjakan|menjalankan)|(?:want me to|shall i|should i|would you like me to|i can)[^.?\n]{0,40}(?:run|execute|build|carry|do (?:it|this)|proceed|start|implement)|(?:say|reply) ["'\u201c]?(?:go|run|yes)|ready to (?:paste|use|send|copy)|siap (?:di)?(?:tempel|pakai|salin|kirim)|tempel(?:kan)? (?:ke|di)/i;

const DONE = /(?<![\w-])(?:(?:sudah|udah|telah|selesai)(?: (?:saya|aku))? ?(?:ku)?(?:di|meng|mem|men|me)?(?:buat|bikin|n?ulis(?! ulang)|tulis(?! ulang)|perbaiki|ubah|n?ambah|tambah|ganti|hapus|jalan|erja|kerja|uji|tes|simpan|pasang)|i(?:'ve| have)? (?:just |now )?(?:created|added|fixed|updated|wrote|written|built|implemented|changed|replaced|removed|ran|tested)(?![\w-])|(?:created|fixed|updated|implemented|added) (?:`|(?:the|an?|in)(?![\w-])))/i;
const SENTENCE_END = /(?<=[.!?])\s+|\n+/;

// Work that is reported as done next to the block means that the block is an extra, not the whole answer.
const saysDone = text => text.split(SENTENCE_END).some(part => DONE.test(part) && !NOT_DONE.test(part) && !mentionsPrompt(part));

const hasTerms = text => text.split('\n').filter(line => SPEC.test(line)).length >= 2;
const sameWork = (asked, lens) => Boolean(lens) && FAMILY[asked] === FAMILY[lens];

export function handsBack(reply, lens) {
  if (typeof reply !== 'string') return false;
  const text = reply.slice(0,REPLY_MAX).replace(/\r\n?/g,'\n').trim();
  const blocks = proseBlocks(text);
  // Without a block, the whole reply can be the rewritten request: it opens with the instruction and lists its terms.
  if (!blocks.length) return text.length >= BLOCK_MIN && !FENCE.test(text) && sameWork(workIn(text.split('\n',1)[0]),lens) &&
    hasTerms(text) && !saysDone(text);
  const block = blocks.reduce((best, item) => item.length > best.length ? item : best);
  if (block.length < BLOCK_MIN || block.length < text.length * SHARE_MIN) return false;
  const asked = workIn(block.replace(/<\/?[\w-]+>/g,'\n'));   // a handed-back prompt reads as a request for work
  if (!asked) return false;
  const around = text.replace(block,'\n');
  if (saysDone(around)) return false;
  const names = mentionsPrompt(around), waits = NOT_DONE.test(around) || OFFER.test(around);
  return sameWork(asked,lens) ? names || waits || hasTerms(block) : names && waits;
}

// Returns true when this reply should go back to work. A continued turn is not checked again.
export function shouldContinue(record, env) {
  if (record?.stop_hook_active !== false || record.permission_mode === 'plan') return false;
  const file = markerFile(record,env);
  const marker = file && recall(file);
  if (marker?.wants !== 'work') return false;
  const turn = turnOf(record);
  if (turn && marker.turn && turn !== marker.turn) return false;
  return handsBack(record.last_assistant_message,marker.lens);
}
