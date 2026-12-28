// Labels one user message for the hook: does it ask for work or for prompt text, what kind of work is it, and which
// limits does it state. Only the words the user wrote count, so editor context, pasted material, code and quotes are
// set aside first. The result holds labels only, no part of the message. A wrong label costs more than a missing one,
// so an unfamiliar phrasing or language simply gets fewer labels.

const SKILLS = ['prompt-enhance','prompt-eval','roblox-art-prompt','roblox-debug','roblox-execute','roblox-game-dev',
  'roblox-plan','roblox-playtest','roblox-release','roblox-review','roblox-vfx'];

const BRIEF_MAX = 40;      // code points on a single line
const LONG = 2400;         // past this, only the opening and the end of the user's own words are read
const EDGE = 1200;
const BLOCKS_MAX = 200;

// ---- What to leave alone -------------------------------------------------------------------------------------------

const HOST_EVENT = /^<(?:[a-z][a-z0-9]*(?:-[a-z0-9]+)+|wake)(?=[\s>/])/;   // such as <task-notification>
const FOREIGN_COMMAND = /^\/[A-Za-z][\w:.-]*(?:\s|$)/;                      // brings its own instructions
const NAMES = SKILLS.join('|');
const OWN = `(?:(?:enhance:)?(${NAMES})|enhance)`;                              // the bare plugin name means prompt-enhance
const OWN_COMMAND = new RegExp(`^/${OWN}(?=\\s|$)`);
const OWN_MENTION = new RegExp(`(?<![^\\s(])(?:\\[[$@]${OWN}\\]\\([^)\\n]*\\)|[$@]${OWN}(?![\\w:-]|\\.\\w))`);

// A leading * asks for the message to be taken literally; ** is bold text and several * lines are a list.
const isLiteral = text => text.startsWith('*') && !/^\*\*\S/.test(text) && !/^\*\s.*\n\s*\*\s/.test(text);

// ---- The user's own words ------------------------------------------------------------------------------------------

// Splits off editor context and pasted blocks. A pasted block ends only at the closing tag with its own id.
function splitBlocks(text) {
  const open = /<(ide_[a-z_]+)>|<pasted_content id="([^"\n]{1,64})">/g;
  let own = '', pasted = '', at = 0;
  for (let count = 0, tag; count < BLOCKS_MAX && (tag = open.exec(text)); count++) {
    const from = tag.index + tag[0].length;
    const close = tag[1] ? `</${tag[1]}>` : `</pasted_content id="${tag[2]}">`;
    const end = text.indexOf(close,from);
    own += text.slice(at,tag.index) + '\n';
    if (tag[2]) pasted += text.slice(from,end === -1 ? text.length : end) + '\n';
    at = end === -1 ? text.length : end + close.length;
    open.lastIndex = at;
  }
  return {own:own + text.slice(at), pasted};
}

const CODE_LINE = /[;{}]\s*$|=>|<\/\w+>\s*$|^\s*(?:<[^>]+>\s*$|\/\/|\/\*|--|#include\b|(?:const|let|var|local)\s[^=]+=|(?:async\s+)?function\b[^(]*\(|(?:def|class)\s.*:\s*$|from\s+\S+\s+import\b|import\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*$|.*\sfrom\s+['"])|[\w.[\]'"]+\s*[-+*/|]?=\s*\S|[\w.:]+\([^)]*\)\s*$)/;

// Drops fenced code and block quotes, and code that arrives without a fence once several lines look like it.
function withoutCode(text) {
  const lines = text.split('\n');
  if (lines.length > 2) {
    const loose = lines.filter(line => line.length < 1000 && CODE_LINE.test(line)).length;
    if (loose >= 3 && loose < lines.length) text = lines.filter(line => !CODE_LINE.test(line.slice(0,1000))).join('\n');
  }
  if (!/^ {0,3}(?:```|~~~|>)/m.test(text)) return text;
  let fence = '';
  return text.split('\n').filter(line => {
    const mark = /^ {0,3}(```|~~~)/.exec(line)?.[1];
    if (mark && (!fence || fence === mark)) {
      if (fence || line.indexOf(mark) === line.lastIndexOf(mark)) fence = fence ? '' : mark;
      return false;
    }
    return !fence && !/^ {0,3}>/.test(line);
  }).join('\n');
}

const QUOTED = /"[^"]*"|\u201c[^\u201c\u201d]*\u201d|\u00ab[^\u00ab\u00bb]*\u00bb|`[^`\n]*`|(?<![^\s(:])'[^'\n]{2,300}'(?![^\s).,;:!?])/g;
const edges = text => text.length > LONG ? text.slice(0,EDGE) + '\n' + text.slice(-EDGE) : text;
const plain = text => edges(text.trim()).toLowerCase().replace(/\u2019/g,"'").replace(/[^\S\n]+/g,' ');

// ---- Word lists, English and Indonesian ----------------------------------------------------------------------------

const word = (...parts) => `(?<![\\w-])(?:${parts.join('|')})(?![\\w-])`;
const NOT = 'tidak|tdk|gak|gk|ga|nggak|ngga|enggak|kagak|kaga|belum|blm|tak';

// Where an instruction can start: a new clause, or right after words such as "please" and "tolong".
const START = '(?<=^|\\n|[!?:;,(] ?|\\. |(?:^|\\n) ?(?:[-*\\u2022]|\\d+[.)]) |(?<![\\w-])(?:' + [
  "please|pls|plz|kindly|can you|could you|would you|will you|can we|could we|help me|help us|help|let's|lets|now",
  "(?:want|need|have|trying|try|i'd like|would like|help me|help us)(?: you| us)? to|(?:i|we) wanna",
  'then|and|also|just|first|next|maybe|you should|we should|go ahead and',
  'tolong|tlg|mohon|minta|coba|bisa|boleh|dapat|mau|pengen|pengin|pingin|ingin|harap|yuk|ayo|mari|lalu|terus|trus',
  'kemudian|dan|sekalian|langsung|bantu|bantuin|(?:bantu|bantuin|ajarin) (?:aku|saya|gue|gw|kami|kita)|sekarang|jadi|juga'
].join('|') + ') )';
const starting = list => `(?=(?:${list})(?:lah)?(?![\\w-]))${START}(?:${list})(?:lah)?(?![\\w-])`;

// Each entry: the kind of work, words that show it anywhere, words that show it only where an instruction starts.
const VERBS = [
  ['make',
    'buat(?:kan|in|kn)|bikin(?:in|kan)|ciptakan|tambah(?:kan|in)|tambahi|implementasi(?:kan|in)|integrasi(?:kan|in)|rancang(?:kan|in)|desain(?:kan|in)|(?:i|we) (?:need|want)(?= (?:a|an|some)\\b)|butuh(?= (?!(?:di|ber|me)))|(?:mau|pengen|pengin|ingin) punya',
    'buat|membuat|bikin|membangun|bangun|tambah|rancang|merancang|desain|design|build|create|make(?= (?!sure\\b))|add|implement|develop|generate|scaffold|set up|setup|code|program|craft|prototype|integrate|produce|lengkapi'],
  ['write','tulis(?:kan|in)|karang(?:kan|in)','write|draft|compose|tulis|menulis|susun(?:kan|in)?|karang'],
  ['improve',
    'optimal(?:kan|in)|optimasi(?:kan|in)|tingkat(?:kan|in)|kembang(?:kan|in)|sempurna(?:kan|in)|percantik|perbagus|bagus(?:in|kan)|perindah|percepat|perkuat|perhalus|rapi(?:kan|in|hkan)|sederhana(?:kan|in)|matangkan|haluskan',
    'enhance|improve|refactor|optimi[sz]e|polish|poles|upgrade|redesign|revamp|moderni[sz]e|restyle|streamline|simplify|clean up|tidy up|tidy|speed up|level up'],
  ['edit',
    'modif(?:y|ikasi)(?:kan)?|ganti(?:kan|in)|geser(?:kan|in)|pindah(?:kan|in)|hapus(?:kan|in)|hilang(?:kan|in)|(?:non)?aktifkan|matikan|nyalakan|naikkan|turunkan|perbesar|perkecil|sesuaikan|sisipkan',
    'ganti|ubah|geser|hapus|edit(?! (?:buttons?|mode|pages?|forms?|links?|icons?|screens?|history|tombol)(?![\\w-]))|change|replace|swap|set|update|move|rename|remove|delete|drop|enable|disable|turn (?:on|off)|increase|decrease|adjust|insert'],
  ['fix','perbaiki|betul(?:kan|in)|bener(?:in|kan)|benahi','fix|fixin|repair|debug|troubleshoot|resolve|patch|atasi'],
  ['explain','jelas(?:kan|in)|terangkan|ajar(?:i|in|kan)|uraikan|sebut(?:kan|in)|(?:kasih|beri) (?:tahu|tau)',
    'explain|teach me|walk me through|describe|tell me (?:about|how|why|what|when)|help me understand|jawab|hitung|tentukan|calculate|list|mention'],
  ['review','(?:kasih|beri(?:kan)?|give me|give) (?:feedback|masukan|kritik|penilaian)|menurut(?:mu| kamu)|what do you think',
    'review|reviu|audit|critique|kritik|kritisi|tinjau|periksa|inspect|proofread|evaluasi|evaluate|nilai|cek|cekin|check|koreksi'],
  ['plan','rencana(?:kan|in)|jadwal(?:kan|in)','plan'],
  ['research',
    'banding(?:kan|in)|cari(?:kan|in)? (?:tahu|tau|info|informasi|data|referensi|rekomendasi|alternatif|sumber|berita|tren)|mana(?: \\w+){0,3} (?:lebih|paling)',
    'compare|research|riset|teliti|rekomendasi|rekomendasi(?:kan|in)|recommend|find me|find out|look up|look into|search for|analisis|analisa|analy[sz]e|selidiki|investigate'],
  ['ideas','brainstorm|(?:kasih|beri(?:kan)?|minta|cari(?:kan|in)?|ada|butuh|give me|got any|any|need)(?: (?:aku|saya|me|some|beberapa|\\d+))* (?:ide|ideas?|inspirasi|nama|names?)','suggest|sarankan'],
  ['transform',
    'rangkum(?:kan|in)?|ringkas(?:kan|in)?|terjemah(?:kan|in)|konversi(?:kan)?|ekstrak|parafrase(?:kan)?|tulis ulang|urutkan|kelompokkan|(?:ubah|ganti) (?:teks|kalimat|paragraf|tulisan)(?: \\w+)? (?:jadi|menjadi|ke)',
    'summari[sz]e|sum up|tl;?dr|translate|convert|reformat|extract|paraphrase|rephrase|rewrite|transcribe|sort|format(?!(?: \\w+)? ?:)|classify'],
  ['operate','jalan(?:kan|in)|hentikan|deploy(?:kan|in)',
    'commit|push|merge|rebase|revert|rollback|cherry-pick|checkout|clone|deploy|publish|release|rilis|install|uninstall|run|execute|eksekusi|restart|stop|start|launch|upload|unggah|download|unduh|kirim(?:kan|in)?|send|backup|migrate|sync'],
  ['give','berikan','give me|give us|provide|show me|kasih|beri']
].map(([kind, anywhere, atStart]) => [kind, new RegExp(`(?<![\\w-])(?:${anywhere})(?:lah)?(?![\\w-])|${starting(atStart)}`)]);

const QUESTION = new RegExp(`(?<=^|\\n|[.!?,;:] ?)(?:${[
  "(?:what|why|how|when|where|who|which|what's|how's|who's)(?! (?:about|if)(?![\\w-]))",
  "(?:is|are|was|were|do|does|did|has|have|should|isn't|aren't|doesn't|don't)(?= [^.!?\\n]*\\?)",
  '(?:apa(?! kabar)|(?:apa|ada|benar|mungkin)kah(?! (?:kamu |anda )?(?:bisa|dapat|boleh|mau))|apaan|kenapa|knp|mengapa|ngapain|(?:bagaimana|gimana|bgmn|gmn)(?! (?:kalau|kalo|klo|jika))|kapan|siapa|di ?mana|berapa|haruskah|bolehkah|(?:cara|tips)(?= \\w))'
].join('|')})(?![\\w-])`);
const SUGGESTION = /^(?:(?:gimana|bagaimana|gmn|bgmn) (?:kalau|kalo|klo|jika)|(?:what|how) (?:if|about))(?![\w-])/;
const WHY = /(?<![\w-])(?:why|kenapa|knp|mengapa|kok|(?:how (?:to|do i|can i|should i)|(?:bagaimana|gimana)(?: cara(?:nya)?)?|cara) (?:memperbaiki|mengatasi|perbaiki|benerin|atasi|fix|solve|resolve)(?:nya)?)(?![\w-])/;
const VERSUS = /(?<![\w-])(?:vs\.?|versus|mana yang|(?:lebih|paling) (?:bagus|baik|cocok|enak|worth it|murah|cepat|aman)|(?:should|haruskah) [^?\n]{2,80} (?:or|atau) |(?<!how [^\n?]{0,60})(?:better|best|recommended)(?= [^\n]*\?))/;
const SYMPTOM = new RegExp(word(
  '(?:error|eror)(?! (?:handling|message|messages|page|pages|state|states|code|codes|boundary|log|logs|rate|budget))',
  'bugs?|buggy|ngebug|crash(?:es|ed|ing)?|rusak|broken|breaks|fail(?:s|ed|ing)|gagal|macet|nge-?(?:lag|hang|crash)|freez(?:e|es|ing)|stuck',
  'ngaco|salah(?! satu)|hilang|patah-patah|undefined|nan|attempt to|exception|traceback|not found',
  `(?:${NOT}) (?:\\w+ )?(?:bisa|mau|jalan|fungsi|berfungsi|muncul|gerak|bergerak|kerja|bekerja|berjalan|nambah|bertambah|tersimpan|kesimpan|nyala|respon|merespons?|terbaca|kebaca|ketemu|masuk|keluar|berubah|terupdate|kebuka|terbuka|sesuai|sinkron|work|connect|nyambung|kelihatan|terlihat|tampil|kedetect|terdeteksi|terkirim|kekirim|load)`,
  "(?:doesn't|does not|isn't|is not|won't|can't|cannot|not) (?:work|working|load|loading|open|opening|save|saving|show|showing|start|starting|respond|responding|render|rendering|update|updating|run|running)"
));

// ---- What a make, write or edit verb is applied to -----------------------------------------------------------------

const FILLER = /^(?:me|us|a|an|the|some|my|our|one|two|three|few|new|short|simple|quick|good|nice|small|aku|saya|gue|gw|kami|kita|dong|ya|sebuah|satu|suatu|beberapa|contoh|draf|draft|semua|tolong|all|old|\d+)$/;
const LINKS = 'with|using|that|which|who|where|when|for|to|in|on|from|about|of|so|and|as|by|dengan|pakai|pake|yang|untuk|buat|utk|dari|tentang|soal|di|ke|biar|agar|supaya|dan|saat|pas|kalau|sesuai|berdasarkan|via|lewat';
const LINK = new RegExp(`^(?:${LINKS})$`);
const PROGRAM = 'function|functions|script|scripts|skrip|code|kode|component|class|module|tests?|query|regex|program|app|apps|aplikasi|api|endpoint|hook|plugin|cli|tool|tools|parser|page|pages|halaman|website|web|site|situs|form|formulir|sistem|system|bot|chatbot|editor|generator|builder|checker|fungsi|fitur|feature|menu|tombol|button|tabel|table|database|field|kolom|textarea|widget|dashboard|server|game';
// Indonesian puts the head noun first ("rencana migrasi database"), English puts it last ("database migration plan").
const NOUNS = [
  ['write','artikel|esai|cerita|cerpen|dongeng|puisi|sajak|pantun|surat|pidato|naskah|sinopsis|makalah|deskripsi|ucapan|kata-kata|semboyan|motto|lelucon|laporan|judul|konten|dokumentasi|teks|paragraf|kalimat|lagu|lirik|iklan|ulasan|pesan|permintaan|balasan|jawaban|pengumuman|soal|instruksi|aturan|kebijakan|kontrak|perjanjian|tiket|tugas',
    'caption|email|e-mail|article|essay|story|stories|poem|letter|cv|resume|speech|eulogy|copy|copywriting|tagline|slogan|description|post|postingan|thread|tweet|newsletter|bio|undangan|proposal|report|headline|content|faq|readme|documentation|docs|text|paragraphs?|sentences?|jokes?|quotes?|song|lyrics|message|memo|reply|answer|announcement|instructions?|rules|policy|contract|agreement|issue|ticket|checklist|sop'],
  ['plan','rencana|strategi|kerangka|jadwal|kurikulum','plan|roadmap|strategy|outline|timeline|schedule|itinerary|curriculum'],
  ['operate','rilis|direktori','branch|commit|tag|release|backup|folder|folders|directory|repo|repository|pr'],
  ['transform','ringkasan|rangkuman|kesimpulan|intisari|abstrak|terjemahan|transkrip','summary|abstract|conclusion|translation|transcript'],
  ['research','perbandingan|analisis|analisa|riset|rekomendasi','comparison|analysis|research|recommendations?'],
  ['explain','penjelasan|panduan','explanation|tutorial|guide'],
  ['ideas','ide|inspirasi|konsep|nama','ideas?|concepts?|names?'],
  ['','daftar','lists?']
].map(([kind, first, either]) => [kind, new RegExp(`^(?:${first})$`), new RegExp(`^(?:${either})$`)]);
const IS_PROGRAM = new RegExp(`^(?:${PROGRAM})$`);
const STORED = /^(?:files?|folders?|direktori|directory|branch|branches|repo|repository|containers?|backups?|logs?|cache|packages?|paket|dependency|dependencies|dependensi|database|databases|db)$/;
const BETTER = /^(?:(?!yang |that |which )[^\s.,;:!?]+ ){0,6}?(?:lebih|makin|semakin|more|less|better|faster|cleaner|easier|smaller|simpler|clearer|nicer|calmer|smoother)(?![\w-])(?! (?:one|of|option|version)(?![\w-]))/;
const DEFINITE = /^(?:it|this|these|those|that|the|my|our|its|supaya|agar|biar|jadi)(?![\w-])|^(?:[^\s.,;:!?]+ ){0,1}(?:[a-z]+nya|ini|itu)(?![\w-])/;

function objectOf(rest) {
  const found = [];
  for (const token of rest.split(/[.,;:!?()\n]/,1)[0].trim().split(' ').slice(0,12)) {
    if (!found.length && FILLER.test(token)) continue;
    if (!token || LINK.test(token) || found.length === 6) break;
    found.push(token.replace(/(?<=[a-z]{3})-?nya$/,''));
  }
  return found;
}

// The noun decides between building, writing, planning and so on: "buatkan caption", "write a function".
function byObject(rest, fallback) {
  const words = objectOf(rest);
  const [head = '', next = ''] = words, last = words.at(-1) ?? '';
  if (/^(?:skrip|script)$/.test(head) && /^(?:video|youtube|tiktok|podcast|film|drama|iklan)$/.test(next)) return 'write';
  for (const [kind, first] of NOUNS) if (first.test(head)) return kind || null;
  if (words.some(token => IS_PROGRAM.test(token))) return 'build';
  for (const [kind, , either] of NOUNS) if (either.test(head) || either.test(last)) return kind || null;
  return fallback === 'build' && /(?<![\w-])\d+ (?:kata|words?)(?![\w-])/.test(rest) ? 'write' : fallback;
}

const TURNS_INTO = /^(?:make|buat|bikin)(?:lah)?$/;    // "make the button red" changes it, "build the login page" does not
const BECOMES = /^[^.,;:!?\n]*(?<![\w-])(?:jadi|menjadi)(?![\w-])/;
const THE_THING = /^(?:(?:aja|saja|langsung) )?(?:[a-z-]+ )?[a-z]+nya(?: (?:aja|saja|langsung|sekarang|dong|ya|dulu|juga))* ?(?:$|[.,;:!?\n])/;   // "bikin websitenya" makes it

function kindOf(verb, matched, rest, text) {
  if (verb === 'make') {
    if (BETTER.test(rest)) return 'improve';
    if (DEFINITE.test(rest) && !THE_THING.test(rest) && (TURNS_INTO.test(matched) || BECOMES.test(rest))) return 'edit';
    return byObject(rest,'build');
  }
  if (verb === 'write') return byObject(rest,'write');
  if (verb === 'give') return byObject(rest,null);
  if (verb === 'edit') return objectOf(rest).slice(0,4).some(token => STORED.test(token)) ? 'operate' : 'edit';
  if (verb === 'fix') return BETTER.test(rest.replace(/ (?:biar|supaya|agar|so)(?= )/g,'')) && !SYMPTOM.test(text) ? 'improve' : 'fix';
  return verb;
}

// "Review it and fix what is broken" asks for the fix. "Explain how to build and deploy it" asks for no deployment.
const LOOKING = new Set(['review','research','explain','ideas','plan']);
const CHANGING = new Set(['build','improve','edit','fix','operate']);
const THEN = /(?:(?<![\w-])(?:lalu|terus|trus|kemudian|habis itu|setelah itu|then|after that|tolong|please|pls|sekalian)|[.;!?\n])[ ,]*(?:langsung |just )?$/;
const AND = /(?:(?<![\w-])(?:and|dan)|,) $/;
const PHRASE = /(?<![\w-])(?:to|how|cara|untuk)(?![\w-])/;

function workAfterLooking(steps, text) {
  const [{kind, end}, ...later] = steps;
  const looks = kind === 'review' || kind === 'research';
  // Further away it is usually pasted text, and "make it short" after a question is about the answer.
  const changes = later.filter(step => CHANGING.has(step.kind) && (looks || step.kind === 'build' || step.verb !== 'make') &&
    step.at - end < 200 && !/\n ?\n/.test(text.slice(end,step.at)));
  const asked = changes.find(({at}) => THEN.test(text.slice(0,at)) ||
    (looks && AND.test(text.slice(0,at)) && !PHRASE.test(text.slice(end,at))));
  if (asked) return asked.kind;
  return kind === 'review' && changes.length ? null : kind;   // a review leaves the work alone, so it has to be clear
}

const NEGATED = new RegExp(`(?<![\\w-])(?:jangan|tanpa|without|no need to|don't|do not|(?:${NOT}) (?:usah|perlu)) (?:di)?[\\w-]+`,'g');

const NO_OBJECT = /^ ?(?:[,:&+]|(?:dan|lalu|terus|kemudian|and|then)(?![\w-]))/;

function lensOf(words) {
  const text = words.replace(NEGATED,' ').trim();
  if (!text) return null;
  const steps = [];
  for (const [verb, pattern] of VERBS) {
    const hit = pattern.exec(text);
    if (!hit) continue;
    const at = hit.index, end = at + hit[0].length;
    steps.push({verb, at, end, kind:kindOf(verb,hit[0],text.slice(end).trim(),text)});
  }
  steps.sort((a,b) => a.at - b.at);
  // "Enhance and build ..." names no object of its own, so the work is what follows.
  if (steps[1] && steps[0].verb === 'improve' && NO_OBJECT.test(text.slice(steps[0].end))) steps.shift();
  const [first] = steps;
  let kind = first?.kind ?? null;
  const symptom = SYMPTOM.test(text);
  const question = QUESTION.exec(text);
  if (question && question.index <= (first?.at ?? Infinity)) {
    if (steps.some(step => step.verb === 'fix')) return 'fix';
    if (symptom && WHY.test(text)) return 'diagnose';
    if (VERSUS.test(text)) return 'research';
    const later = first && /(?:tolong|please|pls) $/.test(text.slice(0,first.at));
    return later && kind && kind !== 'review' ? kind : 'explain';
  }
  if (LOOKING.has(kind)) kind = workAfterLooking(steps,text) ?? (symptom ? kind : null);
  if (kind === 'research' && symptom && WHY.test(text)) return 'diagnose';
  if (kind && !(symptom && kind === 'review')) return kind;
  if (first && !kind) return null;
  const asks = text.includes('?');
  if (symptom) return !kind && (asks || WHY.test(text)) ? 'diagnose' : 'fix';
  if (VERSUS.test(text) && asks) return 'research';
  return asks && !SUGGESTION.test(text) ? 'explain' : null;
}

const isText = token => NOUNS[0].slice(1).some(pattern => pattern.test(token));
const PATTERNS = Object.fromEntries(VERBS);
const ON_TEXT = {write:['make','write','give'], improve:['improve','make','fix'], edit:['edit','make'], fix:['fix'], transform:['transform']};

// Which text a request is about: "caption" in "buatkan caption promo", "email" in "perbaiki email ini". The answer is a
// word from the list above, or null.
function textOf(words, lens) {
  const text = words.replace(NEGATED,' ').trim();
  const [verb] = (ON_TEXT[lens] ?? []).map(name => PATTERNS[name].exec(text)).filter(Boolean).sort((a,b) => a.index - b.index);
  if (!verb && lens !== 'write') return null;
  const object = objectOf(verb ? text.slice(verb.index + verb[0].length).trim() : text);
  return lens !== 'write' && object.some(token => IS_PROGRAM.test(token)) ? null : object.find(isText) ?? null;
}

// ---- Work, or the text of a prompt? --------------------------------------------------------------------------------

// Things called a prompt that are not text for a model, and this plugin's own name.
const OTHER_PROMPT = /proximity[ _-]?prompts?|(?:command|shell|bash|terminal|password|install|permission|login|confirm(?:ation)?|cookie|browser|update|sudo|save|rating)[ -]prompts?|(?:will|should|must|would|can|could|may|then|that|which|it|to) prompts?(?= (?:the|a|an|for|me|us|them|you|users?|players?|before|when|if)(?![\w-]))|prompts?(?= (?:the )?(?:users?|players?|customers?|visitors?)(?![\w-]))|prompt ?\(|\.prompt(?![\w-])|prompt[ -]?(?:enhance[rd]?|eval(?:uator)?|skills?)(?![\w-])|rgenhance/g;
const PROMPT = "prompts?(?:[- ]?nya|ku)?(?![\\w-])(?! (?:fields?|input|box|bar|area|kolom|templates?|library|list|id|tokens?|cach(?:e|ing)|injection|engineering|settings?|form|favorit|manager|history|builder|generator|optimizer|tool|app|page|editor|gallery|marketplace|database|columns?|tables?|textarea|variables?|strings?|length|size|param(?:eter)?s?|arguments?|components?|state|values?|data|api|endpoint|handler|function|logic|pipeline|logs?|picker|dialog|window|modal|popup|bubble|panel|counter|count)(?![\\w-]))";
const EDITS = 'improve|enhance|refine|rewrite|rephrase|polish|tighten|shorten|trim|fix|optimi[sz]e|edit|review|critique|check|debug|translate|convert|adapt|simplify|expand|evaluate|lint|perbaiki|perbagus|bagus(?:in|kan)|bener(?:in|kan)|betul(?:in|kan)|tingkatkan|optimal(?:kan|in)|sempurnakan|poles|rapi(?:kan|in)|persingkat|perpendek|pertajam|perjelas|perkuat|ubah|revisi|cek|periksa|terjemah(?:kan|in)|sederhana(?:kan|in)|upgrade|koreksi|evaluasi|nilai';
const AUTHORS = EDITS + '|asked for|write|create|make(?! sure)|generate|draft|craft|design|build|compose|prepare|suggest|give|show|send|need|want|buat(?:kan|in)?|membuat|bikin(?:in|kan)?|tulis(?:kan|in)?|menulis|susun(?:kan|in)?|rancang(?:kan)?|ciptakan|kasih|beri(?:kan)?|minta|mau|butuh|jadikan|kembangkan';
const GAP = `(?:(?!(?:${LINKS}|${PROGRAM})(?![\\w-]))[^\\s.,;:!?]+ ){0,5}?(?:(?:system|sistem|bot|chatbot) )?`;
const PROMPT_TEXT = [
  new RegExp(`${word(AUTHORS)} ${GAP}${PROMPT}`),
  new RegExp(`${word('cukup|hanya|cuma|only|just')} (?:(?:give|kasih|the|me|aku|saya|my) ){0,3}${PROMPT}`),
  new RegExp(`(?<![\\w-])prompts?(?:[- ]?nya)? (?:saja|aja|doang|only)(?![\\w-])`),
  new RegExp(`${word('turn|convert|make|rewrite|ubah|jadikan|jadiin')} [^.\\n]{0,80}?${word('into|to|as|jadi|menjadi|sebagai')} ${GAP}${PROMPT}`),
  new RegExp(`(?<=^|\\n|[.!?,] ?)(?:(?:my|this|the|our|ini|berikut) )?(?:(?:system|sistem|image|gambar|video|bot|chatbot) )?${PROMPT}[^\\n]{0,140}?(?<![\\w-])(?:di)?(?:${EDITS})(?![\\w-])`)
].map(pattern => new RegExp(pattern,'g'));
// The same words in a complaint or a puzzled question ask for nothing: "kok cuma prompt?", "that is just the prompt".
const PUZZLED = new RegExp(word("why|if|that's|thats|that is|this is|it's|kok|kenapa|knp|mengapa|ngapain|malah|kan|emang(?:nya)?|memang|masa|masak|mana|padahal|kalo|kalau|klo|jika|apakah|sampai|atau|(?:ini|itu)(?= (?:cuma|hanya) prompt| prompt (?:doang|saja|aja))"));
const DENIED = new RegExp(word(`not|\\w+n't|dont|didnt|doesnt|isnt|wasnt|bukan(?:nya)?|jangan(?! lupa)|${NOT}`));
const asksForPrompt = text => PROMPT_TEXT.some(pattern => [...text.matchAll(pattern)].some(({0:found, index}) => {
  const before = text.slice(0,index).split(/[.!?;:,\n]/).at(-1);
  return !PUZZLED.test(before + found) && !DENIED.test(before.split(' ').slice(-3).join(' ') + found);
}));
// A change inside a prompt. Its text is the likely result, but it may as well sit in a file of the project.
const IN_PROMPT = [
  new RegExp(`${word('change|adjust|complete|update|replace|ganti(?:kan|in)?|sesuaikan|lengkapi')} ${GAP}${PROMPT}`),
  new RegExp(`${word('add|insert|put|include|remove|delete|drop|replace|change|swap|tambah(?:kan|in)?|sisipkan|masuk(?:kan|in)|hapus(?:kan|in)?|hilang(?:kan|in)|buang|ganti(?:kan|in)?')} [^.\\n]{0,80}?${word('(?<!next )to|in|into|from|of|di|ke|dari|pada|dalam')} (?:(?:the|my|this|that|our) )?(?:(?:system|sistem) )?${PROMPT}`)
];
// A prompt that a program stores, sends or shows is data: "the prompt is not saved", "show the prompt in the sidebar".
const AUXILIARY = `is|are|was|were|gets?|being|be|been|has|isn't|aren't|wasn't|doesn't|does|not|always|sometimes|masih|selalu|kadang|jadi|${NOT}`;
const HAPPENS = 'loaded|saved|sent|stored|passed|cached|logged|rendered|displayed|shown|hidden|empty|null|undefined|missing|lost|deleted|submitted|truncated|cut off|tersimpan|kesimpan|disimpan|terkirim|kekirim|dikirim|kosong|hilang|muncul|tampil|dimuat|termuat|terhapus|terpotong|kepotong';
const PLACES = 'api|server|backend|database|db|client|browser|console|logs?|panel|page|sidebar|header|footer|modal|dialog|window|ui|screen|table|tabel|column|kolom|halaman|layar|cache|queue|localstorage|terminal|clipboard|lowercase|uppercase';
const AS_DATA = new RegExp([
  `(?<!(?<![\\w-])(?:an?|another|(?:buat|bikin|tulis|susun|rancang|kasih|beri)[a-z]*) )(?<![\\w-])prompts?(?:-?nya)?(?= (?:(?:that|which|yang) )?(?:(?:${AUXILIARY}) ){1,3}(?:${HAPPENS})(?![\\w-]))`,
  `(?<![\\w-])prompts?(?:-?nya)?(?= (?:to|in|on|above|below|inside|into|next to|beside|under|di|ke|dari) (?:(?:the|a|our|my) )?(?:[a-z-]+ ){0,2}?(?:${PLACES})(?![\\w-]|\\.\\w)| (?:jadi|menjadi|ke) huruf (?:kecil|besar))`,
  `(?<![\\w-])(?:panjang|jumlah|ukuran) prompts?(?:-?nya)?(?![\\w-])`
].join('|'),'g');
// "How do I write a good prompt" asks for an answer, not for a prompt.
const ABOUT_PROMPTS = new RegExp(`${word('how (?:to|do i|do you|can i|should i|would you)|should i|cara(?:nya)?|tips|haruskah (?:aku|saya)')} ${word(AUTHORS)} ${GAP}${PROMPT}`,'g');
// "Not a prompt, the page itself" and "why do I get a prompt back" turn prompt text down: the work is wanted.
const HANDS = 'g[ai]ve|giv(?:e|ing)|get(?:ting)?|got|sen[dt](?:ing)?|return(?:ed|ing)?|hand(?:ed|ing)?|repl(?:y|ied|ying)|respond(?:ed|ing)?|answer(?:ed|ing)?|writ(?:e|ing)|wrote|mak(?:e|ing)|made|(?:di|nga|nge)?kasih|ngasih|(?:di|mem)?beri(?:kan)?|(?:di|nge|mem)?balik(?:in|kan)|(?:di)?kembalikan|mengembalikan|(?:di)?balas|(?:di)?buat(?:kan|in)?|(?:di)?bikin(?:in|kan)?|(?:di)?tulis(?:kan|in)?|nulis|(?:di)?kirim(?:kan|in)?|dapat|dapet';
const LITTLE = '(?:(?:me|us|a|an|the|any|another|more|my|back|to|for|with|just|only|again|improved|better|enhanced|rewritten|aku|saya|gue|gw|ke|lagi|dulu|cuma|hanya|dengan|berupa|sebuah) ){0,4}';
const DONT = `(?:jangan(?:lah)?|(?:${NOT})(?: (?:usah|perlu|mau|pengen|pengin|ingin))?|don't|do not|didn't|did not|stop|quit)`;
const NO_PROMPT = [
  `${DONT} (?:(?:cuma|hanya|just|only|keep|malah|pernah|langsung) )?(?:${HANDS}|want|need|ask(?:ed)?|show(?:ing)?|mau|pengen|pengin|minta|butuh|perlu|tampil(?:kan|in)) ${LITTLE}${PROMPT}`,
  `(?:jangan|(?:${NOT}) (?:usah|perlu)) ${LITTLE}${PROMPT}`,
  `${DONT} (?:(?:turn|convert|make|rewrite|rephrase|change|ubah|rubah|ganti|tulis ulang) [^.,;:!?\\n]{1,60}? (?:into|to|as|jadi|menjadi|sebagai)|(?:jadikan|jadiin)(?: [^\\s.,;:!?]+){0,4}?) ${LITTLE}${PROMPT}`,
  `(?:bukan(?:nya)?|not|instead of|rather than|daripada|ketimbang) (?:(?:${HANDS}) )?${LITTLE}${PROMPT}`
];
const PEOPLE = 'you|i|we|it|kamu|lu|lo|anda|aku|saya|dia|agent|agen|agentnya|agennya';
const CAME = 'got|gave|returned|sent|dapat|dapet|dikasih|diberi(?:kan)?|dibalas|dikembalikan|dibalikin|ngasih|balikin|mengembalikan';
const ENDS = '$|[.,;:!?)\\n]|(?:please|just|and|but|instead|rather|back|again|dan|tapi|tetapi|langsung|lagi|doang|aja|saja|dulu|ya|dong|sih|juga)(?![\\w-])';
const MINE = '(?:to (?:me|us)|ke (?:aku|saya|gue|gw|kami|user)|padahal|bukan(?:nya)?)(?![\\w-])';
const DECLINED = new RegExp(`(?<![\\w-])(?:${[
  `(?:${NO_PROMPT.join('|')})(?= ?(?:${ENDS}|${MINE}|(?:for|about|i (?:asked|want|need)|untuk|buat|tentang|yang (?:aku|saya|gue|gw|kami) (?:mau|minta|butuh|maksud|cari))(?![\\w-])))`,
  `(?:without|tanpa|(?<=(?:^|[.,;:!?(\\n]|(?<![\\w-])(?:with|have|and|but|please)) ?)no)(?: (?:use|need) for)? ${LITTLE}${PROMPT}(?= ?(?:${ENDS}))`,
  // "Kok malah dikasih prompt?", "I asked for a page and got a prompt": the rest of that clause belongs to the complaint.
  `(?:(?:why|kenapa|knp|kok|mengapa|malah) (?:(?:did|do|does|are|am|have|${PEOPLE}|keep|still|just|only|malah|cuma|hanya|masih|selalu|terus|yang) ){0,4}(?:${HANDS})` +
    `|(?:just|only|cuma|hanya|and|but|dan|tapi|lalu|terus|trus|eh|ternyata) (?:(?:${PEOPLE}|just|only|cuma|hanya|malah) ){0,3}(?:${CAME})) ${LITTLE}${PROMPT}(?= ?(?:${ENDS}|${MINE}))[^.,;:!?\\n]*\\??`,
  `(?:${PEOPLE}) (?:(?:just|only|cuma|hanya|malah) )?(?:${HANDS}) ${LITTLE}${PROMPT}(?=[.,;! ]+(?:(?:but|tapi|padahal) )?(?:i (?:want(?:ed)?|asked for|expected|need(?:ed)?)|(?:aku|saya|gue|gw) (?:mau(?:nya)?|minta(?:nya)?|butuh(?:nya)?)) (?!(?:the |a |my )?prompt))`,
  `(?:that's|that is|this is|it's|itu|ini) (?:(?:just|only|still|cuma|hanya|masih|malah) )?(?:a |another )?${PROMPT} ?,? ?(?:not|bukan) (?:the |my )?(?:result|finished|answer|actual|work|hasil(?:nya)?|jawaban(?:nya)?)(?![\\w-])`
].join('|')})`,'g');
// "Not too long a prompt" and "leave the prompt as it is" are limits, so nothing in them asks for prompt text.
const LEFT_ALONE = new RegExp(`(?<![\\w-])(?:${NO_PROMPT.join('|')}|(?:${DONT}|without|tanpa) (?:di|meng|mem|me)?(?:${EDITS}|editing|changing|change|touch(?:ing)?|sentuh|menyentuh|ganti|hapus|remove|delete) ${LITTLE}${PROMPT})`,'g');
const ON_PROGRAM = new RegExp(word(PROGRAM));
const RUN = 'kerjakan|kerjain|jalankan|jalanin|eksekusi|laksanakan|run|execute|implement|carry (?:it )?out|do it|do the';
const RUN_TOO = new RegExp(`(?:${word('lalu|terus|trus|kemudian|dan|and then|then|and')}|,) ?(?:langsung |just )?(?:${RUN})(?![\\w-])|langsung (?:di)?(?:${RUN}|buatkan|bikinin)(?![\\w-])`);
const RUN_NOT = new RegExp(`(?<![\\w-])(?:jangan|tanpa|(?:${NOT}) (?:usah|perlu)|don't|do not|without) (?:langsung )?(?:di)?(?:${RUN}|running|executing)(?![\\w-])`);
// "Enhance my prompt: <task>" names the request itself a prompt, unlike "improve this prompt: <text>" and "review my prompt".
const LIFTS = 'improve|enhance|refine|polish|fix|optimi[sz]e|upgrade|perbaiki|perbagus|bagus(?:in|kan)|bener(?:in|kan)|betul(?:in|kan)|tingkatkan|optimal(?:kan|in)|sempurnakan|poles|rapi(?:kan|in)|pertajam|perjelas|perkuat';
const OWN_PROMPT = new RegExp(`${START}(?:(?:enhance|upgrade)(?: (?:my|this|the))? prompts?(?:ku|nya)?(?: (?:aku|saya|gue|gw|ini|berikut|di ?bawah(?: ini)?|below))?|(?:${LIFTS}) (?:my prompt|prompt(?:ku| (?:aku|saya|gue|gw))))(?: (?:ya|dong|please|dulu))? ?[:,.\\n-]+ ?(?=[^\\s])`);
const SAYS_PROMPT = /(?<![\w-])(?:prompts?(?:-?nya|ku)?(?![\w-])|brief(?:-?nya(?![\w-])|(?= ?[.,:!?\n]|$| (?:for|to|about|on|is|below|above|untuk|buat|tentang|yang|ini|itu)(?![\w-]))))/;
// "Enhance this: <task>" runs the enhancer on a request, with or without the word prompt.
const ENHANCE_THAT = /^(?:(?:tolong|please|pls|coba|bisa) )?enhance(?: (?:ini|this|that|it|berikut|below|di ?bawah(?: ini)?|(?:permintaan|request)(?: (?:ini|aku|saya))?))?(?: (?:ya|dong|dulu))? ?[:\n]+ ?(?=[^\s])/;
const OTHER_READER = /(?<![\w-])(?:untuk|buat|ke|for|to|di|in) (?:chat ?gpt|gpt|openai|gemini|claude|codex|copilot|cursor|grok|llama|deepseek|mistral|midjourney|dall-?e|stable diffusion|flux|sora|veo|kling|runway|suno|udio|leonardo|an? (?:llm|agent|model|bot)|ai lain)(?![\w-])/;
const BRIEFS = new RegExp(`${word(AUTHORS)} ${GAP}(?:brief(?= ?[.,!?:\\n]|$| (?:for|to|about|on|untuk|buat|tentang|agar|supaya)(?![\\w-]))|(?:instruksi|instructions?) (?:for|to|untuk|buat) (?:an? |the |my )?(?:ai|agents?|llm|model|bot|chat ?gpt|claude|codex|gemini)(?![\\w-]))`);

function wantedFrom(words) {
  if (!words) return {wants:'unclear', request:null, task:''};
  const text = words.replace(OTHER_PROMPT,' ').replace(/ {2,}/g,' ');
  if (!/(?<![\w-])prompt/.test(text)) {
    const that = ENHANCE_THAT.exec(text);
    if (that) return {wants:'work', request:'apply', task:text.slice(that[0].length)};
    const about = BRIEFS.test(text);
    return {wants:about ? 'unclear' : 'work', request:null, task:text, about};
  }
  const other = OTHER_READER.test(text);
  const open = other ? text : text.replace(DECLINED,' ').trim(), declined = open !== text;
  if (!declined && RUN_NOT.test(text)) return {wants:'prompt', request:'prompt', task:''};
  const direct = open.replace(LEFT_ALONE,' ').replace(ABOUT_PROMPTS,' ').replace(AS_DATA,' ');
  const asked = asksForPrompt(direct);
  let own = other ? null : OWN_PROMPT.exec(open);
  // "Improve my prompt, it is still too long" names no task of its own.
  if (own && !/[:\n]/.test(own[0]) && !VERBS.some(([, pattern]) => pattern.test(open.slice(own.index + own[0].length)))) own = null;
  const run = asked && !(declined && own) && RUN_TOO.exec(open);
  if (run) {
    const task = open.slice(run.index + run[0].length).replace(/^[^:\n]{0,40}[:\n]/,'').trim();
    return {wants:'work', request:declined ? 'declined' : 'both', task:task || open};
  }
  if (own) return {wants:'work', request:declined ? 'declined' : 'either', task:open.slice(own.index + own[0].length)};
  if (asked) return {wants:'prompt', request:'prompt', task:''};
  if (declined) return {wants:'work', request:'declined', task:open};
  const limited = open.replace(LEFT_ALONE,' ') !== open && !ON_PROGRAM.test(direct);
  return {wants:limited || IN_PROMPT.some(pattern => pattern.test(direct)) ? 'unclear' : 'work', request:null, task:text, about:true};
}

// A prompt that something else will run looks different from a task: it sets a role and stops there, or serves users who
// are not in this conversation, or leaves blanks to fill in.
const ROLE = /^(?:(?:you are|you're|act as|pretend to be) (?:an?|the|my) (?!best(?![\w-]))|(?:kamu|anda) (?:adalah|(?:berperan|bertindak) sebagai) |(?:berperan|bertindak)(?:lah)? sebagai |jadilah )/;
const SERVES = /(?<![\w-])(?:users?|pengguna|(?:pertanyaan|permintaan|keluhan|pesan) (?:dari )?(?:pelanggan|pembeli|customer)|customers?(?:'s?)? (?:questions?|messages?|requests?|complaints?))(?![\w-])/;
const BLANK = /\{\{ ?[a-z][^{}\n]{0,60}\}\}|\[(?!image #)[a-z][^[\]\n]{1,60}\](?!\()/;
const FILLED_IN = new Set([null,'write','transform','ideas','plan','research']);   // elsewhere brackets are usually code

function isForLater(task) {
  const kind = lensOf(task);
  if (ROLE.test(task)) return !kind || (!CHANGING.has(kind) && SERVES.test(task));
  return BLANK.test(task) && FILLED_IN.has(kind);
}

// Does a text speak of a prompt for a model? Proximity prompts and command prompts are something else.
export const mentionsPrompt = text => SAYS_PROMPT.test(text.toLowerCase().replace(OTHER_PROMPT,' '));

// ---- Signals and subject -------------------------------------------------------------------------------------------

const UNITS = 'words?|characters?|lines?|sentences?|kata|karakter|baris|kalimat|paragraf|slot';
const SIGNALS = [
  ['correction', new RegExp(word(
    `masih (?:salah|error|sama|gagal|rusak|kurang|muncul|${NOT})|bukan (?:itu|gitu|begitu|yang itu|kayak gitu|seperti itu)|(?:salah|error|gagal|rusak) lagi`,
    'padahal (?:aku|saya|gue|gw|udah|sudah|tadi|kemarin)|kok malah|malah (?:jadi|pindah|hilang|error|di\\w+)|kan (?:aku|saya|gue|gw) (?:bilang|minta)|kamu (?:lupa|salah|melewatkan)',
    `(?:${NOT}) sesuai|(?:se)?harusnya`,
    "not what i (?:asked|wanted|meant)|that(?:'s| is) (?:wrong|not)|still (?:wrong|broken|not|fails?|failing|doesn't|does not|the same)|i (?:said|meant|told you)|you (?:missed|forgot|ignored|broke)"))],
  ['limits', new RegExp(word(
    "without|only|exactly|at (?:most|least)|no (?:more|less) than|(?:up to|under|max(?:imum)?(?: of)?|min(?:imum)?(?: of)?) \\d+|must|don't|do not|except|avoid",
    'tanpa|jangan|hanya|cuma|persis|harus|wajib|kecuali|(?:maks(?:imal|imum)?|minimal|min|di ?bawah|paling (?:banyak|sedikit|lama)) \\d+|cukup (?:satu|dua|tiga|\\d+|pakai|pake)',
    `(?:${NOT}) boleh|(?:single|one|satu|1) file|\\d+ (?:${UNITS})`))],
  ['standard', new RegExp(word(
    'maksimal(?! \\d)|profesional|professional|production[- ](?:ready|grade|quality)|siap (?:produksi|rilis)|terbaik|sempurna|berkualitas|kualitas (?:tinggi|terbaik|premium)',
    'high[- ]quality|top[- ]notch|world[- ]class|best possible|flawless|polished|premium|advanced?|canggih|kelas dunia|next[- ]gen|ultra|se(?:bagus|detail|keren|baik) mungkin|as (?:good|detailed|thorough) as possible'))]
];
const MAKING = new Set([null,'build','improve','edit','fix','write','plan','ideas']);   // where a high standard applies
const ITEM = /^\s*(?:[-*+\u2022]|\d{1,2}[.)])\s+\S/;

function signalsOf(words) {
  const found = SIGNALS.filter(([, pattern]) => pattern.test(words)).map(([name]) => name);
  const items = words.split('\n').filter(line => ITEM.test(line)).length;
  if (items >= 3) found.splice(found.includes('correction') ? 1 : 0,0,'list');
  return found;
}

const VISUAL = new RegExp(word(
  'websites?|web|situs|landing|pages?|halaman|homepage|beranda|ui|gui|hud|layout|tampilan(?:nya)?|dashboard(?:nya)?|navbar|sidebar|header|footer|hero|buttons?|tombol|modal|popup|cards?|forms?|formulir|screens?|layar|menu|theme|tema|poster|banner|logo|icons?|ikon|slides?|presentasi|deck|infografis|infographic|undangan|portfolio|portofolio|thumbnail|mockup|aplikasi|app') +
  '|\\.(?:html|css|scss|jsx|tsx|vue|svelte|svg)(?![\\w-])|(?<![\\w-])(?:html|css|svg|tailwind|canvas)(?![\\w-])');
const HEADLESS = new RegExp(word('api|cli|backend|endpoint|server|discord|telegram|cron|worker|library|sdk'));
const ROBLOX = /(?<![\w-])(?:roblox|rbx\w*|luau|remoteevents?|remotefunctions?|bindableevents?|datastore(?:service)?|serverscriptservice|replicatedstorage|startergui|humanoid(?:rootpart)?|leaderstats|proximity ?prompt|robux|obby)(?![\w-])|\.(?:luau|rbxmx?|rbxlx?)(?![\w-])/;

// Without a tool that makes pictures, video or sound, a prompt for one is a fair answer.
const MEDIA = new RegExp(word(
  'gambar(?:kan)?|images?|pictures?|foto|photos?|ilustrasi|illustrations?|logo|icons?|ikon|poster|banner|thumbnail|wallpaper|avatar|sprites?|textures?|tekstur|art|artwork|render|video|film|clip|klip|animasi|animations?|musik|music|lagu|songs?|beat|suara|voice|audio|sound|sfx|narasi|podcast|model 3d|3d models?'));

// ---- One message ---------------------------------------------------------------------------------------------------

function isShort(text) {
  return text.length <= BRIEF_MAX * 2 && !/[\r\n]/.test(text) && [...text].length <= BRIEF_MAX && !text.includes('://');
}

// A called skill settles the kind of work, first entry by default; null leaves it to the skill's own instructions.
// The skills that are not listed take any request.
const SKILL_WORK = {
  'roblox-debug':['fix','diagnose'], 'roblox-plan':['plan'], 'roblox-review':['review','fix','improve','edit'],
  'roblox-execute':[null], 'roblox-playtest':[null], 'roblox-release':[null], 'roblox-art-prompt':[null], 'prompt-eval':[null]
};

// The work a text asks for: its kind, which text it is about if any, and whether a picture, video or sound is to be made.
export function workIn(text) {
  const {task} = wantedFrom(plain(withoutCode(text).replace(QUOTED,' ')));
  const lens = lensOf(task), make = PATTERNS.make.exec(task);
  const thing = make ? objectOf(task.slice(make.index + make[0].length).trim()) : [];
  return {lens, text:textOf(task,lens), media:[thing[0],thing.at(-1)].some(token => token && MEDIA.test(token))};
}

export function readMessage(record) {
  const prompt = typeof record?.prompt === 'string' ? record.prompt : '';
  const planMode = record?.permission_mode === 'plan';
  const {own, pasted} = splitBlocks(prompt.replace(/\r\n?/g,'\n'));
  let text = own.trim();
  const labels = {skip:false, brief:false, command:null, wants:'work', request:null, about:false, lens:null, text:null,
    visual:false, roblox:false, media:false, signals:[], planMode};
  const command = OWN_COMMAND.exec(text) ?? OWN_MENTION.exec(text);
  if (!command && (HOST_EVENT.test(text) || isLiteral(text) || FOREIGN_COMMAND.test(text))) return {...labels, skip:true};
  if (command) {
    labels.command = command[1] ?? command[2] ?? 'prompt-enhance';
    text = (text.slice(0,command.index) + ' ' + text.slice(command.index + command[0].length)).trim();
  }
  const typed = withoutCode(text || pasted);            // a message that is nothing but a paste is the message
  const words = plain(typed.replace(QUOTED,' '));
  let {wants, request, task, about = false} = wantedFrom(words);
  if (!request && labels.command === 'prompt-enhance' && wants === 'work') request = 'apply';
  if ((request === 'apply' || request === 'either') && isForLater(task)) [wants, request] = ['unclear','shown'];
  Object.assign(labels,{wants, request, about:request === 'shown' || (about && !request) || Boolean(command && text && wants === 'unclear')});
  if (wants === 'work') labels.lens = lensOf(task) ?? (command ? byObject(task,null) : null);
  labels.text = textOf(task,labels.lens);
  const known = SKILL_WORK[labels.command];
  if (known && !known.includes(labels.lens)) [labels.lens, labels.text] = [known[0], null];
  // These two skills work on prompts by nature and settle for themselves what to return.
  if (labels.command === 'prompt-eval' || (labels.command === 'roblox-art-prompt' && wants !== 'prompt'))
    [labels.wants, labels.request, labels.about] = ['unclear', null, true];
  labels.signals = signalsOf(words).filter(name => name !== 'standard' || MAKING.has(labels.lens));
  const named = plain(typed);
  labels.roblox = ROBLOX.test(named);
  labels.media = MEDIA.test(named);
  labels.visual = (labels.lens === 'build' || labels.lens === 'improve') && VISUAL.test(named) &&
    !HEADLESS.test(named.replace(NEGATED,' '));
  // A short message that names work is a request of its own; other short ones lean on the conversation.
  const ownRequest = labels.lens && labels.lens !== 'explain' && text.split(/\s+/).length > 2;
  labels.brief = !labels.command && isShort(text) && !ownRequest && wants !== 'prompt';
  return labels;
}
