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
  for (const [lens, reply, text] of [
    ['build',HANDED],
    ['build','Ini prompt yang sudah dipertajam. Sistemnya belum saya buat.\n\n```\n' + PROMPT + '\n```\n\nBilang saja "jalankan".'],
    ['build','Here is the improved prompt, ready to paste:\n\n> Create a rate limiter for the public API of this Express project.\n>\n' +
      '> Requirements:\n> - Limit each client to 100 requests per minute and answer 429 above that.\n> - Keep the existing middleware order and add tests.\n' +
      '> - Report the commands you ran.\n\nWant me to run it?'],
    ['build','## Enhanced prompt\n\nCreate a rate limiter for the public API of this Express project. Limit each client to 100 requests per ' +
      'minute, answer 429 above that, keep the existing middleware order, add tests, and report the commands you ran.\n\nSay "go" and I will start.'],
    ['write','```text\nBuatkan caption Instagram untuk promo kedai kopi: buy 1 get 1 kopi susu, cuma hari Jumat.\n\nKetentuan:\n' +
      '- Bahasa santai dan akrab.\n- Baris pertama langsung menyebut promonya.\n- Jangan mengarang harga, jam, atau lokasi.\n\n' +
      'Berikan 3 pilihan dengan gaya berbeda.\n```\n\nGaya santai dan 3 pilihan itu asumsi saya, jadi ubah saja kalau kurang pas.','caption'],
    ['write','Ini prompt yang sudah dipertajam. Artikelnya belum saya tulis.\n\n```\nWrite an article about choosing coffee beans for beginners, about 800 ' +
      'words, in a relaxed tone, with two local examples and one table that compares roast levels.\n```\n\nBilang saja "jalankan".','artikel'],
    ['fix','```text\nPerbaiki perhitungan diskon persen di fungsi total(items, discount) pada cart.js. Saat ini total berkurang sebesar angka ' +
      'persennya, bukan persentasenya.\n\nJangan ubah bagian lain, lalu uji dengan diskon 10 dan 0.\n```\n\nKalau maksudmu langsung diperbaiki, balas "kerjakan".'],
    ['build','Prompt-nya sudah saya buat dan rapikan.\n\n```text\n' + PROMPT + '\n```'],
    ['build','```text\n' + PROMPT + '\n```']
  ]) assert.equal(handsBack(reply,lens,text),true,reply.slice(0,90));
});

test('a finished text may ask somebody else for something', () => {
  for (const [lens, text, reply] of [
    ['write','email','Subjek: Permintaan artikel tentang kopi\n\n> Halo Dina,\n>\n> Tolong buatkan artikel tentang cara memilih biji kopi untuk pemula.\n>\n' +
      '> Ketentuan:\n> - Panjang 800 kata.\n> - Gaya santai dan mudah dipahami.\n> - Sertakan dua contoh biji lokal.\n>\n> Terima kasih,\n> [nama]\n\n' +
      'Siap dikirim. Kalau mau, saya bisa buatkan versi yang lebih formal.'],
    ['write','post','```\nWrite blog posts for a specialty coffee brand\n\nRequirements:\n- Two samples of long-form writing\n- Native-level English\n' +
      '- Deliverables: four posts a month\n\nSend your samples to the address below and include your rate.\n```\n\nThe rate is open; fill it in before posting.'],
    ['write','caption','**Caption:**\n\n> Tulis puisimu dan menangkan hadiahnya!\n>\n> Ketentuan:\n> - Tema: Sekolahku\n> - Format: maksimal 20 baris\n' +
      '> - Kirim ke DM OSIS sebelum 30 November\n>\n> Ayo ikut dan tag temanmu yang jago nulis!\n\nTanggal dan tema bisa kamu ganti.'],
    ['write','teks','```\nHalo tim,\n\nTolong siapkan laporan mingguan dan bawa ke rapat Senin pukul 09.00.\n\nFormat laporan:\n- Capaian minggu ini\n' +
      '- Kendala\n- Rencana minggu depan\n\nPastikan datanya sudah diperbarui sebelum Minggu malam.\n```'],
    ['write',null,'```\nTulis esai argumentatif tentang dampak media sosial bagi remaja.\n\nKetentuan:\n- Panjang 500 sampai 700 kata.\n' +
      '- Format: judul, pendahuluan, isi, penutup.\n\nKumpulkan hari Jumat sebelum pukul 15.00.\n```'],
    ['build',null,'Isi AGENTS.md-nya:\n\n```markdown\n# Panduan untuk agent\n\n- Jalankan `npm test` sebelum commit.\n- Pastikan lint bersih.\n' +
      '- Gunakan nama branch yang jelas.\n- Jangan mengubah file di folder dist secara manual, karena isinya dibuat ulang setiap build.\n```'],
    ['build',null,'Isinya:\n\n```markdown\n# Contributing\n\nThanks for helping out.\n\n- Add tests for new code.\n- Make sure the linter is clean.\n' +
      '- Do not push to main.\n- Include a short description in the pull request.\n- Keep commits small and focused.\n```'],
    ['transform',null,'```\nPlease write the weekly report.\n\nRequirements: at most one page, with the figures of the current week and the open points of ' +
      'last week.\nFormat: PDF.\nMake sure the figures are correct before you send it to the whole team.\n```'],
    ['transform',null,'```\nHi team,\n\nPlease prepare the weekly report and bring it to the meeting on Monday at 9.\n\nFormat:\n- Results of this week\n' +
      '- Obstacles\n- Plan for next week\n\nMake sure the figures are updated before Sunday night.\n```\n\nReady to send.'],
    ['transform',null,'```\nSort the laundry by color before washing.\n\n- Do not use bleach on dark fabric.\n- Keep the water below 30 degrees.\n' +
      '- Make sure the drum is not more than two thirds full.\n- Return the detergent to the shelf when you are done.\n```'],
    ['improve','permintaan','> Halo tim IT,\n>\n> Mohon buatkan akun email baru untuk tiga karyawan.\n>\n> Detail:\n> - Aksesnya sama dengan staf lain.\n' +
      '> - Pastikan bisa dipakai besok pagi.\n> - Sertakan petunjuk masuk pertama kali.\n>\n> Terima kasih.\n\nSiap dikirim.'],
    ['ideas',null,'Yang paling pas untuk kelasmu:\n\n> Tulis surat untuk dirimu sepuluh tahun lagi.\n>\n> Ketentuan:\n> - Panjang satu halaman.\n' +
      '> - Gunakan sudut pandang orang pertama.\n> - Sertakan satu harapan dan satu kekhawatiran.\n\nIde lain: wawancara nenek, ulasan jajanan sekolah.']
  ]) assert.equal(handsBack(reply,lens,text),false,reply.slice(0,90));
});

test('a prompt that is shown as an example is part of the answer', () => {
  for (const [lens, reply] of [
    ['explain','Mulai dari latihan percakapan harian. Contoh prompt yang bisa kamu pakai:\n\n```text\nJelaskan satu tata bahasa per sesi dengan contoh ' +
      'sehari-hari.\n\nKetentuan:\n- Gunakan bahasa Indonesia untuk penjelasan.\n- Berikan lima soal latihan.\n- Jangan memberi jawaban sebelum aku ' +
      'mencoba.\n```\n\nTinggal tempel ke ChatGPT.'],
    ['explain','Give the model a role, the limits and the hand-over. An example of such a prompt:\n\n```text\nExplain our return policy to the customer in ' +
      'plain words.\n\n- Keep replies under three sentences.\n- Do not promise refunds.\n- Include the link to the return form when it helps.\n```\n\nReady to paste.']
  ]) assert.equal(handsBack(reply,lens),false,reply.slice(0,90));
});

test('work that is called finished in other words is left alone', () => {
  for (const reply of ['Chatbot-nya sudah jadi.','Halamannya sudah selesai.','Fiturnya sudah aktif.'])
    assert.equal(handsBack(reply + '\n\nPrompt versi rapinya, kalau mau disimpan:\n\n```text\n' + PROMPT + '\n```','build'),false,reply);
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
    ['/enhance:prompt-enhance Kamu adalah asisten customer service toko sepatu. Jawab pertanyaan pelanggan dengan ramah.',{}],
    ['Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya',{permission_mode:'plan'}]
  ]) {
    say(prompt,{session_id:'s-' + prompt.length, ...more});
    assert.equal(stop(HANDED,{session_id:'s-' + prompt.length, ...more}),'',prompt);
  }
});

test('a question about prompts may be answered with one', t => {
  const {say, stop} = session(t);
  const answer = 'Ini prompt yang paling pas untuk itu, siap ditempel:\n\n```text\nJelaskan satu tata bahasa per sesi dengan contoh sehari-hari.\n\n' +
    'Ketentuan:\n- Gunakan bahasa Indonesia untuk penjelasan.\n- Berikan lima soal latihan.\n- Jangan memberi jawaban sebelum aku mencoba.\n```';
  assert.equal(handsBack(answer,'explain'),true,'the same reply to another question is a handed-back request');
  for (const prompt of ['Prompt apa yang bagus untuk latihan percakapan bahasa Inggris?','Jelaskan bedanya zero-shot dan few-shot prompt',
    'Gimana cara bikin prompt yang bagus untuk belajar bahasa?']) {
    say(prompt);
    assert.equal(stop(answer),'',prompt);
  }
  const other = {session_id:'other'};
  say('Buatkan chatbot sederhana dengan system prompt yang bisa diganti dari file config',other);
  assert.equal(JSON.parse(stop(HANDED,other)).decision,'block','building something that uses a prompt is work like any other');
});

test('a text is compared with the kind of text that was asked for', t => {
  const {data, say, stop} = session(t);
  const caption = '```text\nBuatkan caption Instagram untuk promo kedai kopi: buy 1 get 1 kopi susu, cuma hari Jumat.\n\nKetentuan:\n- Bahasa santai dan ' +
    'akrab.\n- Baris pertama langsung menyebut promonya.\n- Jangan mengarang harga, jam, atau lokasi.\n```\n\nGaya santai itu asumsi saya.';
  say('Buatkan caption instagram promo kopi susu buy 1 get 1 hari Jumat');
  const dir = join(data,'turns');
  assert.equal(readFileSync(join(dir,readdirSync(dir)[0]),'utf8'),'work write/caption p-1');
  assert.equal(JSON.parse(stop(caption)).decision,'block');
  say('Tulis email ke admin media sosial, minta dibuatkan caption promo kopi susu');
  assert.equal(stop(caption),'');
});

test('once a session asked for prompt text, only an explicit task turns the check back on', t => {
  const {say, stop} = session(t);
  say('Buatkan prompt untuk coding agent supaya membuat fungsi debounce');
  say('buatkan versi lain yang lebih singkat dan jelas ya');
  assert.equal(stop(HANDED),'');
  say('/enhance:prompt-enhance buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya');
  assert.equal(JSON.parse(stop(HANDED)).decision,'block');
});

test('follow-ups in a conversation about the text of a prompt are left alone', t => {
  const {say, stop} = session(t);
  const follow = 'buatkan versi lain yang lebih singkat dan jelas ya', task = 'Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya';
  for (const [at, opening] of ['/enhance:prompt-enhance Kamu adalah asisten customer service toko sepatu.','enhance: you are the narrator of a horror podcast',
    '/enhance:prompt-enhance "buatkan artikel tentang kopi"','/enhance:roblox-art-prompt icon pedang api untuk toko','/enhance:prompt-eval',
    'Write a brief for the designer who will draw the new icons','tambahkan contoh output di prompt-nya','Gimana cara bikin prompt yang bagus untuk belajar bahasa?'].entries()) {
    const id = {session_id:'about-' + at};
    say(opening,id);
    say(follow,id);
    assert.equal(stop(HANDED,id),'',opening);
  }
  for (const [at, opening] of ['/enhance:prompt-enhance','```\nTypeError: total is not a function\n```','Buatkan chatbot dengan system prompt yang bisa diganti dari config',
    'Buatkan caption promo kopi untuk hari Jumat'].entries()) {
    const id = {session_id:'work-' + at};
    say(opening,id);
    say(task,id);
    assert.equal(JSON.parse(stop(HANDED,id)).decision,'block',opening);
  }
});

test('after a prompt came back, turning it down brings the check back, however short the message is', t => {
  const {say, stop} = session(t);
  const again = '```text\n' + PROMPT + '\n```';                       // counts only for a request to build something
  for (const [at, complaint] of ['kok malah dikasih prompt? kerjakan dong','aku gak minta prompt, aku minta hasilnya',
    'Why did you give me a prompt instead of doing it?'].entries()) {
    const id = {session_id:'complaint-' + at};
    say('Buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya',id);
    say(complaint,id);
    assert.equal(JSON.parse(stop(again,id)).decision,'block','the open request is still about building: ' + complaint);
    assert.equal(stop('Maaf, sekarang sudah saya buat di `debounce.js` dan contohnya sudah dijalankan.',id),'');
  }
  const mixed = {session_id:'mixed'};
  say('Buatkan prompt untuk coding agent supaya membuat fungsi debounce',mixed);
  say('jangan kasih prompt, langsung kerjakan',mixed);
  assert.equal(stop(again,mixed),'','nothing says yet what kind of work is open');
  assert.equal(JSON.parse(stop('Ini prompt barunya.\n\n' + again + '\n\nFile `debounce.js` belum saya buat.',mixed)).decision,'block');
});

test('a prompt for a picture is a fair answer, in a follow-up as well', t => {
  const {say, stop} = session(t);
  const picture = 'Ini prompt untuk versi keduanya, siap ditempel:\n\n```text\nBuat ilustrasi sampul buku anak: kucing astronot duduk di permukaan bulan, ' +
    'bumi terlihat di kejauhan, gaya cat air yang lembut.\n\nFormat: potret 3:4.\nJangan sertakan teks atau logo.\n```';
  say('Buatkan gambar kucing astronot untuk sampul buku anak');
  say('buatkan satu lagi tapi suasananya di permukaan bulan ya');
  assert.equal(stop(picture),'');
  assert.equal(handsBack(picture.replace('ilustrasi sampul','halaman promosi'),'build'),true,'the same reply about a page');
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
  assert.match(readFileSync(join(dir,name),'utf8'),/^(?:work|prompt|other) [a-z]*(?:\/[a-z-]+)? [\w-]*$/);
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
