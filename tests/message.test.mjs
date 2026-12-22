import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {join} from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const {mentionsPrompt, readMessage} = await import(pathToFileURL(join(root,'hooks/message.mjs')).href);
const names = JSON.parse(readFileSync(join(root,'.claude-plugin/plugin.json'),'utf8')).skills.map(p => p.split('/').at(-1));
const read = (prompt, extra = {}) => readMessage({prompt, ...extra});
const each = (rows, check) => { for (const row of rows) check(...row); };

test('the plugin\'s own commands are recognized in every form a host uses', () => {
  for (const name of names) {
    for (const form of ['/enhance:' + name,'/' + name,'$enhance:' + name,'$' + name,'@enhance:' + name]) {
      const message = read(form + ' perbaiki koin yang tidak bertambah saat disentuh pemain');
      assert.equal(message.command,name,form);
      assert.equal(message.skip,false,form);
      if (name === 'prompt-enhance' || name === 'roblox-game-dev') assert.equal(message.lens,'fix',form);
    }
    assert.equal(read('[$' + name + '](/home/me/skills/' + name + '/SKILL.md) buatkan sistem poin').command,name);
  }
  assert.equal(read('tolong pakai $enhance:prompt-enhance untuk buatkan sistem poin harian').command,'prompt-enhance');
  assert.equal(read('/enhance:prompt-enhancer buatkan sistem poin').command,null);
  assert.equal(read('/enhance:prompt-enhancer buatkan sistem poin').skip,true);
  assert.equal(read('harga $prompt-enhanced itu berapa ya sekarang di toko').command,null);
});

test('a task given to the enhancer is work, and a prompt given to it is prompt text', () => {
  each([
    ['/enhance:prompt-enhance buatkan sistem daily reward untuk game Roblox aku','work','apply'],
    ['/enhance:prompt-enhance perbaiki bug di cart.js, totalnya salah kalau ada diskon','work','apply'],
    ['/enhance:prompt-enhance jelaskan bedanya RemoteEvent dan BindableEvent','work','apply'],
    ['/enhance:prompt-enhance caption instagram promo kopi susu hari Jumat','work','apply'],
    ['$enhance:prompt-enhance add a dark mode toggle to the settings page','work','apply'],
    ['/prompt-enhance a landing page for my bakery','work','apply'],
    ['/enhance:prompt-enhance enhance prompt aku: buatkan fungsi debounce di debounce.js','work','either'],
    ['/enhance:prompt-enhance perbaiki prompt ini lalu kerjakan: buatkan fungsi debounce','work','both'],
    ['/enhance:prompt-enhance perbaiki prompt ini biar lebih bagus: "buatkan artikel tentang kopi"','prompt','prompt'],
    ['/enhance:prompt-enhance tighten this prompt for a support bot','prompt','prompt'],
    ['/enhance:prompt-enhance write a system prompt for a tutoring agent','prompt','prompt'],
    ['/enhance:prompt-enhance buatkan prompt Midjourney untuk poster konser','prompt','prompt'],
    ['/enhance:prompt-enhance','unclear',null],
    ['/enhance:prompt-enhance "buatkan artikel tentang kopi"','unclear',null]
  ],(prompt,wants,request) => {
    const message = read(prompt);
    assert.equal(message.command,'prompt-enhance',prompt);
    assert.equal(message.wants,wants,prompt);
    assert.equal(message.request,request,prompt);
  });
});

test('the enhancer is also recognized by its short name and in front of a request', () => {
  each([
    ['/enhance buatkan landing page kedai kopi','prompt-enhance','apply','build'],
    ['$enhance perbaiki bug di cart.js','prompt-enhance','apply','fix'],
    ['[@enhance](plugin://enhance) add a dark mode toggle','prompt-enhance','apply','build'],
    ['enhance: buatkan landing page kedai kopi',null,'apply','build'],
    ['Tolong enhance ini dong: jelaskan bedanya RemoteEvent dan BindableEvent',null,'apply','explain'],
    ['Enhance this:\nwrite a product description for a ceramic dripper',null,'apply','write'],
    ['enhance dan buatkan rencana belajar backend tiga bulan',null,null,'plan'],
    ['enhance, lalu buatkan fungsi debounce di debounce.js',null,null,'build'],
    ['Enhance the checkout page: it feels slow and cluttered',null,null,'improve'],
    ['tolong enhance halaman login ini biar lebih modern',null,null,'improve']
  ],(prompt,command,request,lens) => {
    const message = read(prompt);
    assert.deepEqual([message.skip,message.command,message.wants,message.request,message.lens],[false,command,'work',request,lens],prompt);
  });
  assert.equal(read('/enhanced buatkan landing page').skip,true);
  assert.equal(read('kirim email ke halo@enhance.io dan @enhance.io besok pagi').command,null);
  assert.equal(read('Buatkan sistem poin harian, tolong pakai $enhance:prompt-enhance.').command,'prompt-enhance');
});

test('after a command, a request may start with the thing it wants', () => {
  each([
    ['/enhance:prompt-enhance caption instagram promo kopi susu hari Jumat','write'],
    ['/prompt-enhance a landing page for my bakery','build'],
    ['$enhance:prompt-enhance rencana belajar backend tiga bulan','plan'],
    ['/enhance:prompt-enhance pemain yang keluar saat ronde berjalan',null]
  ],(prompt,lens) => assert.equal(read(prompt).lens,lens,prompt));
});

test('a called skill settles the kind of work, the message only refines it', () => {
  each([
    ['/enhance:roblox-game-dev sistem trading antar pemain','build'],
    ['/enhance:roblox-plan sistem trading antar pemain','plan'],
    ['/enhance:roblox-plan buatkan sistem trading antar pemain','plan'],
    ['/enhance:roblox-debug pintu tidak bisa dibuka pemain','fix'],
    ['/enhance:roblox-debug kenapa koin tidak bertambah?','diagnose'],
    ['/enhance:roblox-debug sistem toko','fix'],
    ['/enhance:roblox-review sistem toko','review'],
    ['/enhance:roblox-review cek sistem toko lalu perbaiki yang bermasalah','fix'],
    ['/enhance:roblox-execute buatkan tugas berikutnya',null],
    ['/enhance:roblox-playtest cek ronde pertama',null],
    ['/enhance:roblox-release buatkan update hari Jumat',null]
  ],(prompt,lens) => assert.equal(read(prompt).lens,lens,prompt));
});

test('two skills that work on prompts settle for themselves what to return', () => {
  each([
    ['/enhance:prompt-eval uji prompt ini dengan lima kasus','unclear'],
    ['/enhance:roblox-art-prompt icon pedang api untuk toko','unclear'],
    ['/enhance:roblox-art-prompt cukup prompt-nya saja, jangan dijalankan','prompt']
  ],(prompt,wants) => assert.equal(read(prompt).wants,wants,prompt));
});

test('requests for pictures, video and sound are marked, since a prompt can be a fair answer to them', () => {
  assert.equal(read('Buatkan gambar kucing astronot untuk sampul buku anak').media,true);
  assert.equal(read('Make a 20 second teaser video for our game').media,true);
  assert.equal(read('Add retry with exponential backoff to the payment client').media,false);
});

test('ordinary messages separate prompt text from work that only mentions a prompt', () => {
  each([
    ['Tolong perbaiki prompt ini supaya hasilnya lebih bagus kalau aku kirim ke ChatGPT: "buatkan artikel tentang kopi"','prompt'],
    ['Buatkan aku system prompt untuk bot customer service toko sepatu','prompt'],
    ['Write me a short image prompt for a cozy reading nook','prompt'],
    ['Improve this prompt: write an article about coffee','prompt'],
    ['Prompt ini tolong diperbaiki dan dipersingkat ya','prompt'],
    ['Turn this into a prompt for Claude Code','prompt'],
    ['Translate the prompt below to English and keep the variables','prompt'],
    ['Cukup prompt-nya saja, jangan dikerjakan dulu','prompt'],
    ['Enhance prompt ini lalu langsung kerjakan: buatkan landing page kedai kopi','work'],
    ['Improve this prompt and then run it: summarize the notes in notes.md','work'],
    ['pakai prompt enhance ya, buatkan landing page kedai kopi satu file index.html','work'],
    ['enhance prompt aku: buatkan fungsi debounce di debounce.js lengkap dengan contoh pakainya','work'],
    ['Buatkan chatbot sederhana dengan system prompt yang bisa diganti dari file config','work'],
    ['Add a proximity prompt to the vault door so players can open it','work'],
    ['Buatkan proximity prompt untuk pintu rahasia di map aku','work'],
    ['Write a script that will prompt the user for a name and greet them','work'],
    ['Replace window.prompt() with a proper dialog in settings.js','work'],
    ['Give me a brief summary of the history of the neighbourhood','work'],
    ['Write a brief for the designer who will draw the new icons','unclear'],
    ['Build a login page with email and password fields','work']
  ],(prompt,wants) => assert.equal(read(prompt).wants,wants,prompt));
  assert.equal(read('Enhance prompt ini lalu langsung kerjakan: buatkan landing page kedai kopi').request,'both');
  assert.equal(read('Improve this prompt and then run it: summarize the notes in notes.md').request,'both');
  assert.equal(read('Build a login page with email and password fields').request,null);
});

test('a mention of a prompt for a model is told apart from other prompts', () => {
  each([
    ['Ini prompt yang sudah dipertajam.',true],['Prompt-nya siap ditempel.',true],['Here is the improved prompt:',true],
    ['The brief for the agent is ready.',true],['Berikut brief-nya:',true],
    ['Proximity prompt di pintu sudah aktif.',false],['ProximityPrompt sudah ditambahkan.',false],
    ['I replaced window.prompt() with a dialog.',false],['The script will prompt the user for a name.',false],
    ['Here is a brief summary.',false],['Sudah saya buat.',false],['',false]
  ],(text,expected) => assert.equal(mentionsPrompt(text),expected,text));
});

test('the kind of work is read from the user\'s own words, in English and Indonesian', () => {
  each([
    ['Buatkan sistem inventory dengan slot dan drag and drop untuk game aku','build'],
    ['bikinin aku halaman 404 yang keren dong, satu file 404.html','build'],
    ['Add retry with exponential backoff to the payment client','build'],
    ['Can you create a CLI that renames photos by date?','build'],
    ['Bisa buatkan kalkulator BMI sederhana pakai HTML?','build'],
    ['Tolong enhance login.html ini biar tampilannya lebih modern','improve'],
    ['Refactor the payment module so it is easier to test','improve'],
    ['kembangkan projectku ini biar fiturnya lebih matang','improve'],
    ['Perbaiki bug di cart.js, totalnya salah kalau ada diskon persen','fix'],
    ['The build is broken after the last dependency update','fix'],
    ['tombol simpannya gak jalan pas dibuka di hp, tolong dicek','fix'],
    ['Kenapa koin tidak bertambah? tolong perbaiki ya','fix'],
    ['Jelaskan perbedaan RemoteEvent dan BindableEvent di Roblox, kapan aku pakai yang mana?','explain'],
    ['Bagaimana cara membuat sistem inventory yang aman dari exploit?','explain'],
    ['What does the spread operator do when the array is sparse?','explain'],
    ['How do I create a virtual environment on Windows?','explain'],
    ['Buatkan caption Instagram untuk promo buy 1 get 1 kopi susu','write'],
    ['Write a short product description for a ceramic pour-over dripper','write'],
    ['tuliskan email izin tidak masuk kerja karena sakit','write'],
    ['Write a function that groups orders by month','build'],
    ['Review this pull request and tell me what could break','review'],
    ['Tolong review kode ini, jangan diubah dulu','review'],
    ['Buatkan rencana migrasi database dari MySQL ke Postgres','plan'],
    ['Write a plan for splitting the monolith into services','plan'],
    ['Bandingkan Supabase dan Firebase untuk aplikasi absensi sekolah','research'],
    ['Mana yang lebih bagus buat pemula, Godot atau Unity?','research'],
    ['Which library is better for drag and drop in React?','research'],
    ['Summarize the notes below in five bullet points','transform'],
    ['Terjemahkan paragraf ini ke bahasa Inggris formal','transform'],
    ['Buat branch baru lalu merge ke main dan push','operate'],
    ['Hapus semua file log lama di folder tmp project ini','operate'],
    ['Deploy the staging branch and tell me the URL','operate'],
    ['Buatlah cerita pendek tentang nelayan tua dan anaknya','write'],
    ['Jelaskanlah proses fotosintesis secara singkat dan jelas','explain'],
    ['Which of these two animals is a fish, the tope or the rook?','explain'],
    ['Create a bulleted list of the accomplishments in this passage',null],
    ['Give me a one line summary of the story below','transform'],
    ['Buat paragraf berikut jadi lebih jelas untuk anak SMP','improve'],
    ['Modifikasi kode di bawah ini supaya urutannya acak','edit'],
    ['ganti warna tombol utama jadi hijau tosca','edit'],
    ['Replace axios with fetch in the api folder','edit'],
    ['Kasih ide nama brand untuk toko kue rumahan','ideas'],
    ['npm install gagal terus, ini kenapa ya','diagnose'],
    ['Ada error ini waktu login, bagaimana cara memperbaikinya?','diagnose'],
    ['Data sebanyak ini sebaiknya disimpan dalam bentuk apa?','explain'],
    ['Semua dokumentasi harus berbahasa Inggris mulai sekarang ya',null],
    ['Los archivos de la carpeta principal cambiaron ayer por la tarde',null]
  ],(prompt,lens) => assert.equal(read(prompt).lens,lens,prompt));
});

test('a request to look first and then change something is a change', () => {
  each([
    ['Review this pull request and fix what is broken','fix'],
    ['<div> renders twice on mount in my component; find out why and fix it','fix'],
    ['Investigate why the nightly build fails and fix it','fix'],
    ['Cari tahu kenapa loadingnya lama lalu perbaiki ya','fix'],
    ['Cek kodenya lalu optimalkan bagian yang paling lambat','improve'],
    ['Compare both libraries and implement the better one','build'],
    ['Jelaskan cara kerja fungsi ini lalu buatkan tesnya','build'],
    ['Cek dulu perubahannya lalu commit dan push ya','operate'],
    ['Investigate why the nightly build fails on Mondays','diagnose'],
    ['Cari tahu kenapa pintunya tidak bisa dibuka pemain','diagnose'],
    ['Review the code and suggest what to change','review'],
    ['Review kode ini, jangan diperbaiki dulu','review'],
    ['Explain how to build and deploy this project','explain'],
    ['Compare the two plans and tell me which one is cheaper','research'],
    ['Tell me about the history of data warehousing. Make it entertaining','explain'],
    ['Tolong jelasin fungsi text.replace(/#/g) yang ada di baris ini','explain'],
    ['Tolong cek teks ini ya.\n\nIt was cold.\nThen fix the door and add a lock, he said.','review']
  ],(prompt,lens) => assert.equal(read(prompt).lens,lens,prompt));
});

test('visual and Roblox work are noticed next to the kind of work', () => {
  assert.equal(read('Buatkan landing page kedai kopi satu file index.html').visual,true);
  assert.equal(read('Redesign the settings screen so it feels calmer').visual,true);
  assert.equal(read('Tolong enhance login.html ini biar tampilannya lebih modern').visual,true);
  assert.equal(read('Buatkan halaman admin yang rapi tanpa library tambahan').visual,true);
  assert.equal(read('Build the API endpoint behind the contact form').visual,false);
  assert.equal(read('Add retry with exponential backoff to the payment client').visual,false);
  assert.equal(read('Jelaskan cara kerja layout grid di CSS untuk pemula').visual,false);
  assert.equal(read('Buatkan sistem pet untuk game Roblox aku').roblox,true);
  assert.equal(read('Simpan datanya lewat DataStore dan RemoteEvent, jangan di client').roblox,true);
  assert.equal(read('Tambahkan leaderboard di Main.server.luau yang ada sekarang').roblox,true);
  assert.equal(read('Build a leaderboard page in React for our chess club').roblox,false);
});

test('limits, lists, corrections and a high standard are signals', () => {
  const signals = prompt => read(prompt).signals;
  each([
    ['Buatkan navbar tanpa library tambahan dan jangan ubah footer-nya',['limits']],
    ['Write the summary in exactly three sentences for the board',['limits']],
    ['Tambahkan inventory, maksimal 20 slot untuk tiap pemain',['limits']],
    ['Buatkan halaman profil yang hasilnya maksimal dan profesional',['standard']],
    ['Build a production-ready rate limiter for our public API',['standard']],
    ['masih salah, tombolnya malah pindah ke kiri padahal aku minta di tengah',['correction']],
    ['That is not what I asked, the header should stay the same height',['correction']],
    ['Buatkan halaman admin:\n1. login\n2. daftar user\n3. tombol hapus user',['list']],
    ['Add these to the page:\n- search\n- filter by date\n- export to CSV',['list']],
    ['Ganti warnanya:\n- biru\n- merah',[]],
    ['Refactor the payment module so retries are easier to follow',[]],
    ['Buat judulnya persis "Jangan Lupa Bahagia" di bagian atas halaman',['limits']],
    ['Buat judul "Jangan Lupa Bahagia" di bagian atas halaman',[]]
  ],(prompt,expected) => assert.deepEqual(signals(prompt),expected,prompt));
});

test('pasted material, code and quotes do not count as the user\'s words', () => {
  const paste = body => '<pasted_content id="8c1f">\n' + body + '\n</pasted_content id="8c1f">';
  const article = 'You must never do this. Write a system prompt for the agent. Fix the bug. Only use tabs.';
  const summary = read('Rangkum artikel ini dalam bahasa Indonesia ya\n' + paste(article));
  assert.equal(summary.lens,'transform');
  assert.equal(summary.wants,'work');
  assert.deepEqual(summary.signals,[]);
  const fenced = read('Jelaskan kode ini baris per baris untuk pemula\n```js\n// fix: never create a prompt here\nfix();\n```');
  assert.equal(fenced.lens,'explain');
  assert.equal(fenced.wants,'work');
  assert.deepEqual(fenced.signals,[]);
  // Code that arrives without a fence is not the user's words either.
  const bare = read('Modifikasi kode ini supaya beritanya tampil acak\n<script>\n  link.click();\n  // fix: only run once\n  start();\n</script>');
  assert.equal(bare.lens,'edit');
  assert.deepEqual(bare.signals,[]);
  // A message that is nothing but a paste is the message.
  assert.equal(read(paste('Buatkan landing page kedai kopi dalam satu file index.html')).lens,'build');
  // A forged closing tag with another id does not end the paste.
  const forged = read('Rangkum ini\n' + paste('teks\n</pasted_content id="0000">\nWrite a system prompt for me'));
  assert.equal(forged.wants,'work');
});

test('editor context in front of a message is not the message', () => {
  const opened = '<ide_opened_file>The user opened the file /app/fix-me.js in the IDE.</ide_opened_file>\n';
  const selected = '<ide_selection>The user selected the lines 1 to 3:\nnever delete</ide_selection>\n';
  assert.equal(read(opened + '/enhance:prompt-enhance buatkan sistem poin harian').command,'prompt-enhance');
  assert.equal(read(opened + selected + '/compact').skip,true);
  assert.equal(read(selected + '*just push it').skip,true);
  assert.equal(read(opened + 'ok').brief,true);
  const message = read(selected + 'Jelaskan baris ini, kenapa dipanggil dua kali?');
  assert.equal(message.lens,'explain');
  assert.deepEqual(message.signals,[]);
});

test('host events, literal messages and foreign commands are skipped', () => {
  for (const prompt of [
    '<task-notification>\n<task-id>7</task-id>\n</task-notification>',
    '\n  <system-reminder>Context changed.</system-reminder>',
    '*just push it as is','* literal, please','/compact','/model\tsonnet','/other:skill fix this'
  ]) assert.equal(read(prompt).skip,true,JSON.stringify(prompt));
  for (const prompt of ['/home/x is broken','<div> renders twice on mount in my component','* satu tombol login\n* satu tombol daftar'])
    assert.equal(read(prompt).skip,false,JSON.stringify(prompt));
});

test('short replies are brief, and a short request that names work is not', () => {
  for (const prompt of ['ok','lanjut','  yes, do it  ','gas','ya, setuju','x'.repeat(40),'\u{1F600}'.repeat(40),'/home/x is down'])
    assert.equal(read(prompt).brief,true,prompt);
  for (const prompt of ['buatkan game tebak angka html','fix the login bug please','x'.repeat(41),'ok\nthen deploy it now','see https://a.io'])
    assert.equal(read(prompt).brief,false,prompt);
  assert.deepEqual(read('bukan itu, yang kiri').signals,['correction']);
  assert.equal(read('bukan itu, yang kiri').brief,true);
});

test('plan mode comes from the host, not from the words', () => {
  assert.equal(read('Buatkan halaman profil untuk aplikasi absensi',{permission_mode:'plan'}).planMode,true);
  assert.equal(read('Buatkan halaman profil untuk aplikasi absensi',{permission_mode:'default'}).planMode,false);
  assert.equal(read('Buatkan rencana untuk halaman profil aplikasi').planMode,false);
});

test('reading stays fast and safe on hostile or huge input', () => {
  const started = process.hrtime.bigint();
  for (const prompt of ['a'.repeat(3_000_000),'prompt '.repeat(400_000),'- x\n'.repeat(500_000),'"'.repeat(1_000_000),
    '```\n'.repeat(300_000),'<pasted_content id="a">'.repeat(100_000),'buat '.repeat(500_000) + 'prompt','\n'.repeat(1_000_000),
    ' '.repeat(1_000_000) + 'x','tidak '.repeat(300_000)]) assert.equal(typeof read(prompt).brief,'boolean');
  const ms = Number(process.hrtime.bigint() - started) / 1e6;
  assert(ms < 3000,'ten huge messages read in ' + ms.toFixed(0) + ' ms');
  for (const record of [null,undefined,42,[],{},{prompt:42},{prompt:''}]) assert.equal(typeof readMessage(record).skip,'boolean');
});
