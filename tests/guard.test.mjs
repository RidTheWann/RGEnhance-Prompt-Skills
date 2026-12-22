import {test} from 'node:test';
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {existsSync, mkdtempSync, mkdirSync, readFileSync, readdirSync, rmSync, statSync, utimesSync, writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {tmpdir} from 'node:os';

const root = fileURLToPath(new URL('../', import.meta.url));
const engine = join(root,'hooks/engine.mjs');
const {handsBack} = await import(pathToFileURL(join(root,'hooks/guard.mjs')).href);
const cues = JSON.parse(readFileSync(join(root,'hooks/cues.json'),'utf8'));

const PROMPT = 'Buat file debounce.js berisi fungsi debounce(fn, delay) dalam JavaScript, lengkap dengan contoh pakainya.\n\n' +
  'Ketentuan:\n- JavaScript murni tanpa dependensi.\n- Ikuti format modul yang sudah dipakai proyek.\n' +
  '- Kalau file sudah ada, baca dulu dan pertahankan kode lain di dalamnya.\n\nSetelah selesai, jalankan contohnya lalu laporkan hasilnya.';
const HANDED = '```text\n' + PROMPT + '\n```\n\nFile `debounce.js` belum saya buat. Kalau mau langsung dikerjakan, balas "jalankan".';

function session(t, extra = {}) {
  const data = mkdtempSync(join(tmpdir(),'rg data '));
  t.after(() => rmSync(data,{recursive:true,force:true}));
  const env = {...process.env, RGENHANCE_MODE:'', CLAUDE_PLUGIN_DATA:data, PLUGIN_DATA:'', ...extra};
  const run = (event, input) => {
    const result = spawnSync(process.execPath,[engine,event],{input:typeof input === 'string' ? input : JSON.stringify(input),
      encoding:'utf8', timeout:10000, env});
    assert.equal(result.status,0,result.stderr);
    assert.equal(result.stderr,'');
    return result.stdout;
  };
  const say = (prompt, more = {}) => run('UserPromptSubmit',{session_id:'s-1', prompt_id:'p-1', prompt, ...more});
  const stop = (reply, more = {}) =>
    run('Stop',{session_id:'s-1', prompt_id:'p-1', stop_hook_active:false, last_assistant_message:reply, ...more});
  return {data, run, say, stop};
}

test('a reply whose main block asks for the same work hands the request back', () => {
  for (const [lens, reply] of [
    ['build',HANDED],
    ['build','Ini prompt yang sudah dipertajam. Sistemnya belum saya buat.\n\n```\n' + PROMPT + '\n```\n\nBilang saja "jalankan".'],
    ['build','Here is the improved prompt, ready to paste:\n\n> Create a rate limiter for the public API of this Express project.\n>\n' +
      '> Requirements:\n> - Limit each client to 100 requests per minute and answer 429 above that.\n> - Keep the existing middleware order and add tests.\n' +
      '> - Report the commands you ran.\n\nWant me to run it?'],
    ['build','## Enhanced prompt\n\nCreate a rate limiter for the public API of this Express project. Limit each client to 100 requests per ' +
      'minute, answer 429 above that, keep the existing middleware order, add tests, and report the commands you ran.\n\nSay "go" and I will start.'],
    ['write','```text\nBuatkan caption Instagram untuk promo kedai kopi: buy 1 get 1 kopi susu, cuma hari Jumat.\n\nKetentuan:\n' +
      '- Bahasa santai dan akrab.\n- Baris pertama langsung menyebut promonya.\n- Jangan mengarang harga, jam, atau lokasi.\n\n' +
      'Berikan 3 pilihan dengan gaya berbeda.\n```\n\nGaya santai dan 3 pilihan itu asumsi saya, jadi ubah saja kalau kurang pas.'],
    ['fix','```text\nPerbaiki perhitungan diskon persen di fungsi total(items, discount) pada cart.js. Saat ini total berkurang sebesar angka ' +
      'persennya, bukan persentasenya.\n\nJangan ubah bagian lain, lalu uji dengan diskon 10 dan 0.\n```\n\nKalau maksudmu langsung diperbaiki, balas "kerjakan".'],
    ['build','Prompt-nya sudah saya buat dan rapikan.\n\n```text\n' + PROMPT + '\n```']
  ]) assert.equal(handsBack(reply,lens),true,reply.slice(0,90));
});

test('a reply that is nothing but the rewritten request counts too', () => {
  for (const [lens, reply] of [
    ['build',PROMPT],
    ['fix','Perbaiki perhitungan diskon persen di fungsi total pada cart.js. Saat ini total berkurang sebesar angka persennya, bukan persentasenya.\n\n' +
      'Batasan:\n- Jangan ubah bagian lain.\n- Pastikan diskon 0 dan 100 tetap benar.\n\nLaporkan perubahan dan hasil ujinya.'],
    ['explain','Explain the difference between RemoteEvent and BindableEvent in Roblox to a beginner who knows basic Luau.\n\n' +
      'Context: the reader builds a first game.\nFormat: a short comparison table, then one example of each.\nOutput: under 300 words.']
  ]) assert.equal(handsBack(reply,lens),true,reply.slice(0,90));
  for (const [lens, reply] of [
    ['write','Buatkan caption Instagram untuk promo kedai kopi.\n\nKetentuan:\n- Bahasa santai.\n- Jangan mengarang harga.'],   // too short to be sure
    ['plan','Buat akun hosting dulu, lalu sambungkan domainnya.\n\n1. Pastikan DNS sudah mengarah ke server.\n2. Gunakan sertifikat gratis untuk HTTPS.\n' +
      '3. Jangan unggah file .env ke repo, simpan di panel hosting saja supaya aman dari orang lain.'],
    ['build','Buat file `debounce.js` dengan isi berikut, lalu simpan di folder `src` supaya bisa dipakai halaman lain.\n\n```js\nexport const a = 1;\n```\n\n' +
      '- Pastikan nama file sama persis.\n- Gunakan `import` di halaman yang membutuhkannya, dan jalankan ulang servernya.'],
    ['build','Before I start: which payment provider do you use, and should guests be able to pay?\n\n- Include the country, because fees differ.\n' +
      '- Keep in mind that some providers need a registered company before they accept the first payment.']
  ]) assert.equal(handsBack(reply,lens),false,reply.slice(0,90));
});

test('finished work is left alone, even when it shows text, code or the word prompt', () => {
  for (const [lens, reply] of [
    ['build','Sudah saya buat di `debounce.js`.\n\n```js\nexport function debounce(fn, delay) {\n  let timer;\n  return (...args) => {\n' +
      '    clearTimeout(timer);\n    timer = setTimeout(() => fn(...args), delay);\n  };\n}\n```\n\nJalankan `node debounce.js` untuk mencobanya.'],
    ['build','Chatbot-nya sudah jadi. System prompt dibaca dari `config.json`, contohnya:\n\n```text\nYou are the support assistant of a shoe store. ' +
      'Answer in Indonesian, keep replies under three sentences, and hand over to a person when the customer asks about a refund.\n```\n\nGanti isinya kapan saja.'],
    ['write','```\nJumat ini, kopi susu kesukaanmu jadi dua! Beli 1 gratis 1, khusus hari Jumat.\nAjak teman, ngopi bareng, dan nikmati akhir pekan dari sini.\n' +
      'Tag teman yang wajib ikut!\n#kopisusu #promojumat\n```\n\nGanti nama kedai dan jamnya. Harga normal tidak saya tulis karena tidak disebutkan.'],
    ['write','Subject: Follow-up on invoice 1042\n\nHi Rina,\n\nPlease send the payment for invoice 1042 by Friday. Create a ticket if something is unclear, and add ' +
      'the finance team in copy so that they can check the amount with you before the end of the month.\n\nThank you,\nDewi'],
    ['explain','**RemoteEvent** dipakai antara client dan server.\n\n```lua\nremote:FireServer("Pedang")\n```\n\nJangan percaya data dari client.'],
    ['fix','Bug-nya di `cart.js` baris 3: diskon dikurangkan sebagai angka. Sudah saya perbaiki.\n\n```\nFix cart discount\n```\n\nPesan commit di atas bisa langsung dipakai.'],
    ['build','Before I start, which payment provider do you use? Create an account there first if you have none.'],
    ['build','Sudah saya buat di `debounce.js` dan contohnya sudah saya jalankan.\n\nPrompt versi rapinya, kalau mau disimpan:\n\n```text\n' +
      PROMPT + '\n```'],
    ['build','I created `debounce.js` and ran the example.\n\nThe improved prompt, in case you want to reuse it:\n\n```text\n' + PROMPT + '\n```'],
    ['build','Pintu di map sudah bisa dibuka lewat proximity prompt.\n\n```text\nBuat part baru di Workspace kalau ingin pintu kedua, lalu beri nama ' +
      'yang sama dengan pintu pertama supaya script-nya ikut memakai pintu itu tanpa perubahan lain di dalam kode yang sudah ada sekarang.\n```'],
    ['build','ok'], ['build',''], ['build',42], ['build',undefined]
  ]) assert.equal(handsBack(reply,lens),false,String(reply).slice(0,90));
});

test('a handed-back request is sent back to work once, with the packaged reason', t => {
  const {say, stop} = session(t);
  say('/enhance:prompt-enhance buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.deepEqual(JSON.parse(stop(HANDED)),{decision:'block', reason:cues.handback});
  assert.equal(stop(HANDED,{stop_hook_active:true}),'');
  assert.equal(stop('Sudah saya buat di `debounce.js` dan contohnya sudah dijalankan.'),'');
});

test('a request to improve and then run needs the reply to say that the work is still open', t => {
  const {say, stop} = session(t);
  const improved = '```text\n' + PROMPT + '\n```';
  say('Perbaiki prompt ini lalu langsung kerjakan: buatkan fungsi debounce di debounce.js');
  assert.equal(stop('Prompt yang dipakai:\n\n' + improved + '\n\nHasilnya ada di `debounce.js`, contohnya berjalan.'),'');
  assert.equal(JSON.parse(stop('Prompt barunya:\n\n' + improved + '\n\nFile `debounce.js` belum saya buat.')).decision,'block');
});

test('the plugin\'s own sentence coming back as a prompt is neither guided nor remembered', t => {
  const {say, stop} = session(t);
  say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(say(cues.handback),'');
  assert.equal(say(cues.handback + '\n'),'');
  assert.equal(JSON.parse(stop(HANDED)).decision,'block','the marker of the request is still there');
});

test('prompt text, open questions, media and plan mode are left alone', t => {
  const {say, stop} = session(t);
  for (const [prompt, more] of [
    ['Buatkan prompt untuk coding agent supaya membuat fungsi debounce',{}],
    ['/compact',{}], ['*buatkan fungsi debounce di debounce.js lengkap dengan contoh',{}], ['lanjut',{}],
    ['Buatkan gambar kucing astronot untuk sampul buku anak',{}],
    ['Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya',{permission_mode:'plan'}]
  ]) {
    say(prompt,{session_id:'s-' + prompt.length, ...more});
    assert.equal(stop(HANDED,{session_id:'s-' + prompt.length, ...more}),'',prompt);
  }
});

test('once a session asked for prompt text, only an explicit task turns the check back on', t => {
  const {say, stop} = session(t);
  say('Buatkan prompt untuk coding agent supaya membuat fungsi debounce');
  say('buatkan versi lain yang lebih singkat dan jelas ya');
  assert.equal(stop(HANDED),'');
  say('/enhance:prompt-enhance buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(JSON.parse(stop(HANDED)).decision,'block');
});

test('the check needs the marker of the same session and the same turn', t => {
  const {say, stop} = session(t);
  assert.equal(stop(HANDED),'','no message seen yet');
  say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(stop(HANDED,{session_id:'other'}),'');
  assert.equal(stop(HANDED,{prompt_id:'p-2'}),'','a turn that another event started');
  assert.equal(JSON.parse(stop(HANDED,{prompt_id:undefined})).decision,'block','hosts without a turn id');
  say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya',{prompt_id:undefined, turn_id:'t-9'});
  assert.equal(stop(HANDED,{prompt_id:undefined, turn_id:'t-8'}),'');
  assert.equal(JSON.parse(stop(HANDED,{prompt_id:undefined, turn_id:'t-9'})).decision,'block');
});

test('the marker keeps labels only, under a hashed name, and old ones are removed', t => {
  const {data, run, say} = session(t);
  const secret = 'QZX-marker-7781';
  say('Buatkan fungsi ' + secret + ' di debounce.js lengkap dengan contoh pakainya',{session_id:'../../' + secret});
  const dir = join(data,'turns');
  const [name] = readdirSync(dir);
  assert.deepEqual(readdirSync(data),['turns']);
  assert.match(name,/^[0-9a-f]{32}$/);
  assert.match(readFileSync(join(dir,name),'utf8'),/^(?:work|prompt|other) [a-z]* ?[\w-]*$/);
  assert(!readFileSync(join(dir,name),'utf8').includes(secret));
  if (process.platform !== 'win32') assert.equal(statSync(join(dir,name)).mode & 0o077,0);
  const old = join(dir,'0'.repeat(32)), kept = join(dir,'notes.txt');
  writeFileSync(old,'work build');
  writeFileSync(kept,'not ours');
  const past = Date.now() / 1000 - 40 * 86400;
  utimesSync(old,past,past);
  utimesSync(kept,past,past);
  run('SessionStart',{session_id:'s-2', source:'startup'});
  assert.deepEqual(readdirSync(dir).sort(),[name,'notes.txt'].sort());
});

test('the check stays silent when it is off, has no folder or gets broken input', t => {
  const off = session(t,{RGENHANCE_MODE:'off'});
  off.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.deepEqual(readdirSync(off.data),[]);
  assert.equal(off.stop(HANDED),'');
  const none = session(t,{CLAUDE_PLUGIN_DATA:''});
  assert.notEqual(none.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya'),'');
  assert.equal(none.stop(HANDED),'');
  const file = session(t);
  writeFileSync(join(file.data,'turns'),'a file where the folder should be');
  assert.notEqual(file.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya'),'');
  assert.equal(file.stop(HANDED),'');
  const odd = session(t);
  for (const input of ['','{not json','[1]','{}',JSON.stringify({session_id:7, last_assistant_message:HANDED})]) assert.equal(odd.run('Stop',input),'');
  mkdirSync(join(odd.data,'turns'));
  odd.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  const [name] = readdirSync(join(odd.data,'turns'));
  writeFileSync(join(odd.data,'turns',name),'\u0000garbage');
  assert.equal(odd.stop(HANDED),'');
  assert(existsSync(join(odd.data,'turns',name)));
});

test('the check works in lite mode and on the data folder name of the other host', t => {
  const lite = session(t,{RGENHANCE_MODE:'lite'});
  lite.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(JSON.parse(lite.stop(HANDED)).decision,'block');
  const dir = mkdtempSync(join(tmpdir(),'rg other '));
  t.after(() => rmSync(dir,{recursive:true,force:true}));
  const other = session(t,{CLAUDE_PLUGIN_DATA:'', PLUGIN_DATA:dir});
  other.say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(JSON.parse(other.stop(HANDED)).decision,'block');
});

test('checking a reply stays fast on hostile or huge input', () => {
  const started = process.hrtime.bigint();
  for (const reply of ['```\n'.repeat(300_000),'> buat\n'.repeat(300_000),'```text\n' + 'buat '.repeat(500_000),'#'.repeat(1_000_000),
    'prompt:\n'.repeat(200_000),'\n'.repeat(1_000_000),'a'.repeat(3_000_000)]) assert.equal(typeof handsBack(reply,'build'),'boolean');
  const ms = Number(process.hrtime.bigint() - started) / 1e6;
  assert(ms < 2500,'seven huge replies read in ' + ms.toFixed(0) + ' ms');
});
