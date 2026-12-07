/* ================================================================
   archive.js: the faculty and student mentoring archive pages.
   Reads data/<archive>.json from the same folder and builds the page.
   Which archive to show comes from <html data-archive="faculty|students">.
   ================================================================ */
(function () {
  'use strict';

  var KIND   = document.documentElement.getAttribute('data-archive');   // 'faculty' | 'students'
  var CONFIG = window.LING_CONFIG || {};
  var $ = function (id) { return document.getElementById(id); };

  const STOPWORDS = new Set((
    // Articles, conjunctions, prepositions
    'a an the and but or nor so yet for of in on at by to from with into onto upon ' +
    'about above across after against along among around before behind below beneath ' +
    'beside between beyond despite during except inside outside over through throughout ' +
    'under underneath until via within without near off down up out ' +
    // Pronouns & possessives (all forms)
    'i me my mine myself we us our ours ourselves you your yours yourself yourselves ' +
    'he him his himself she her hers herself it its itself they them their theirs themselves ' +
    'who whom whose which what whatever whoever whomever ' +
    // Demonstratives & determiners
    'this that these those some any all both each every either neither none many much ' +
    'few several other another such same different various certain own ' +
    // Be / have / do verbs (all tenses & forms)
    'is am are was were be been being isn aren wasn weren ' +
    'has have had having hasn haven hadn ' +
    'do does did doing done don doesn didn ' +
    // Modal verbs & contractions
    'will would shall should can could may might must ought ' +
    'won wouldn shan shouldn cannot couldn mustn mightn ' +
    // Common contractions (with apostrophes stripped by the regex)
    'im youre hes shes its were theyre ive youve weve theyve ill youll hell shell theyll ' +
    'id youd hed shed wed theyd wont didnt doesnt dont isnt arent wasnt werent ' +
    'hasnt havent hadnt cant couldnt wouldnt shouldnt mustnt mightnt shant ' +
    'thats whats whos heres theres lets ' +
    // High-frequency narrative verbs (all common forms)
    'go goes going gone went ' +
    'come comes coming came ' +
    'get gets getting got gotten ' +
    'give gives giving gave given ' +
    'take takes taking took taken ' +
    'make makes making made ' +
    'put puts putting ' +
    'see sees seeing saw seen ' +
    'know knows knowing knew known ' +
    'think thinks thinking thought ' +
    'say says saying said ' +
    'tell tells telling told ' +
    'ask asks asking asked ' +
    'find finds finding found ' +
    'feel feels feeling felt ' +
    'want wants wanting wanted ' +
    'need needs needing needed ' +
    'try tries trying tried ' +
    'use uses using used ' +
    'work works working worked ' +
    'help helps helping helped ' +
    'keep keeps keeping kept ' +
    'let lets letting ' +
    'start starts starting started ' +
    'turn turns turning turned ' +
    'leave leaves leaving left ' +
    'mean means meaning meant ' +
    'show shows showing showed shown ' +
    'hear hears hearing heard ' +
    'play plays playing played ' +
    'run runs running ran ' +
    'move moves moving moved ' +
    'live lives living lived ' +
    'believe believes believing believed ' +
    'hold holds holding held ' +
    'bring brings bringing brought ' +
    'happen happens happening happened ' +
    'write writes writing wrote written ' +
    'sit sits sitting sat ' +
    'stand stands standing stood ' +
    'lose loses losing lost ' +
    'pay pays paying paid ' +
    'meet meets meeting met ' +
    'set sets setting ' +
    'send sends sending sent ' +
    'expect expects expecting expected ' +
    'remember remembers remembering remembered ' +
    'consider considers considering considered ' +
    'become becomes becoming became ' +
    'seem seems seeming seemed ' +
    'look looks looking looked ' +
    'call calls calling called ' +
    'follow follows following followed ' +
    // Vague nouns
    'thing things something anything nothing everything someone anyone everyone noone ' +
    'somewhere anywhere everywhere nowhere ' +
    'way ways stuff bit lot lots part parts side sides kind kinds sort sorts type types ' +
    'point points piece pieces issue issues matter matters case cases reason reasons ' +
    // Time & quantity
    'time times year years month months week weeks day days hour hours minute minutes ' +
    'today tomorrow yesterday morning afternoon evening night midnight noon ' +
    'often sometimes always never usually frequently rarely occasionally already ' +
    'now then later soon early late ' +
    'ago since while during ' +
    'one two three four five six seven eight nine ten eleven twelve ' +
    'first second third fourth fifth sixth seventh ' +
    'once twice ' +
    // Quantifiers & intensifiers
    'very really quite rather pretty fairly somewhat extremely incredibly absolutely ' +
    'only just even still also too more most less least much many enough ' +
    'almost nearly approximately roughly exactly precisely ' +
    'big small large little tiny huge enormous massive ' +
    'good bad better worse best worst nice fine okay ' +
    'old new young high low long short wide narrow deep shallow ' +
    'great greater greatest ' +
    'whole entire complete full empty ' +
    // Conjunctions & discourse markers
    'because although though however therefore thus hence moreover furthermore nevertheless ' +
    'whereas whether unless until than as if when where why how ' +
    'yet still even though although while whereas given since because ' +
    'also additionally further additionally besides ' +
    'actually basically essentially generally normally typically usually ' +
    'maybe perhaps possibly probably likely surely certainly definitely obviously ' +
    'indeed truly really actually literally ' +
    // Common adverbs
    'here there everywhere anywhere somewhere ' +
    'forward backward upward downward inward outward ' +
    'together alone apart aside away back ' +
    'well however away around inside outside ' +
    // Additional narrative verbs (final pass)
    'spend spends spending spent ' +
    'read reads reading ' +
    'eat eats eating ate eaten ' +
    'watch watches watching watched ' +
    'add adds adding added ' +
    'change changes changing changed ' +
    'open opens opening opened ' +
    'close closes closing closed ' +
    'wait waits waiting waited ' +
    'walk walks walking walked ' +
    'talk talks talking talked ' +
    'speak speaks speaking spoke spoken ' +
    'answer answers answering answered ' +
    'wonder wonders wondering wondered ' +
    'realize realizes realizing realized ' +
    'understand understands understanding understood ' +
    'continue continues continuing continued ' +
    'happen happens happening happened ' +
    'allow allows allowing allowed ' +
    'agree agrees agreeing agreed ' +
    'decide decides deciding decided ' +
    'hope hopes hoping hoped ' +
    'love loves loving loved ' +
    'like likes liking liked ' +
    'mention mentions mentioning mentioned ' +
    'notice notices noticing noticed ' +
    'happen happens happened ' +
    // More quantifiers / vague descriptors
    'next previous current former latter prior recent subsequent ' +
    'else such above below behind ahead ' +
    'ever never always forever often often ' +
    'wise foolish smart stupid clever simple complex easy hard difficult ' +
    'true false correct wrong right wrong real fake ' +
    // Filler/transition that often shows up in narratives
    'instance example case scenario situation context circumstance ' +
    'particularly especially specifically generally usually probably likely ' +
    'literally truly genuinely honestly frankly basically simply easily ' +
    'mostly partly fully entirely completely totally absolutely ' +
    'either neither both together apart alone single double ' +
    // Polite/conversational filler
    'please thanks thank okay ok yes yeah yep nope alright '
  ).split(/\s+/).filter(Boolean));

  /* ---------- small helpers ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function para(s) { return esc(s).replace(/\n{2,}/g, '</p><p>').replace(/\n/g, '<br>'); }
  function isUrl(u) { return typeof u === 'string' && /^https?:\/\//i.test(u); }

  // Older entries store choices as form codes ("tesol-ma"); show them as words
  // and fold them into the same labels the new forms use.
  var LABELS = {
    'coauthored-research': 'Coauthored research', 'conference-presentation': 'Conference presentation',
    'independent-research-project': 'Independent research project',
    'research-lab-assistantship': 'Research lab assistantship',
    'study-abroad-field-work': 'Study abroad / field work', 'study-abroad': 'Study abroad / field work',
    'publication': 'Publication', 'other': 'Other',
    'editing-publishing': 'Editing and Publishing', 'english-applied-linguistics': 'English/Applied Linguistics',
    'linguistic-computing-computational-linguistics': 'Linguistic Computing',
    'linguistics': 'Linguistics', 'tesol': 'TESOL',
    'tesol-ma': 'TESOL (MA)', 'linguistics-ma': 'Linguistics (MA)', 'linguistics-ba': 'Linguistics (BA)',
    'applied-english-linguistics-ba': 'Applied English Linguistics (BA)',
    'editing-publishing-ba': 'Editing and Publishing (BA)'
  };
  function pretty(v) {
    if (!v) return '';
    var k = String(v).trim().toLowerCase();
    if (LABELS[k]) return LABELS[k];
    if (/^[a-z0-9]+(-[a-z0-9]+)+$/.test(k)) {             // an unknown code: "some-new-code"
      k = k.replace(/-/g, ' ');
      return k.charAt(0).toUpperCase() + k.slice(1);
    }
    return String(v).trim();
  }
  function uniq(a) { return a.filter(function (v, i) { return v && a.indexOf(v) === i; }); }
  function fmtDate(iso) {
    var d = iso ? new Date(iso) : null;
    return d && !isNaN(d.getTime())
      ? d.toLocaleDateString('en-US', { year: 'numeric', month: 'short', day: 'numeric' }) : '';
  }
  function images(e) {
    var out = Array.isArray(e.images) ? e.images : (e.image ? String(e.image).split(/[\n;,]+/) : []);
    return out.map(function (s) { return String(s).trim(); })
      .filter(function (s) { return isUrl(s) || /^images\/[^\s"'<>]+$/.test(s); })
      .filter(function (s) { return !/\.(pdf|docx?|pptx?|xlsx?|zip)(\?|$)/i.test(s); });   // documents aren't photos
  }
  function isFormer(e) { return e.status === 'former'; }

  var AIMS = { spiritual: 'Spiritually strengthening', intellectual: 'Intellectually enlarging',
               character: 'Character building', service: 'Lifelong learning and service' };

  /* ---------- what differs between the two archives ---------- */
  var VIEW = KIND === 'students' ? {
    rowClass: 'student-entry-row',
    name:   function (e) { return e.studentName || 'Name not given'; },
    title:  function (e) { return e.title || e.venueDesc || 'Untitled'; },
    formerLabel: 'Alumni', currentLabel: 'Current students',
    text:   function (e) {
      return [e.title, e.transformative, e.joy, e.gratitude, e.growth, e.meaning, e.lookingBack]
        .concat((e.aimsResponses || []).map(function (r) { return r.response; })).filter(Boolean).join(' ');
    },
    areas:  function (e) {
      var legacy = (e.aimsResponses || []).map(function (r) { return AIMS[r.aim]; });
      return uniq((e.growthAreas || []).concat(legacy));
    },
    filters: [
      { id: 'program', all: 'All programs', get: function (e) { return [pretty(e.program)]; } },
      { id: 'area', all: 'All areas of growth', get: function (e) { return VIEW.areas(e); } }
    ],
    stats: function (list) {
      return [
        [list.length, list.length === 1 ? 'Story' : 'Stories'],
        [uniq(list.map(function (e) { return (e.mentorName || '').toLowerCase().trim(); })).length, 'Mentors named', 'Mentor named'],
        [uniq(list.map(function (e) { return pretty(e.program); })).length, 'Programs', 'Program'],
        [list.filter(function (e) { return e.gratitude; }).length, 'Thank-you notes', 'Thank-you note']
      ];
    },
    bars: { title: 'How students grew', filter: 'area', get: function (e) { return VIEW.areas(e); } },
    quoteSets: [
      { el: 'thanks', get: function (e) { return e.gratitude; },
        attr: function (e) { return 'To ' + esc(e.mentorName || 'my mentor') + ', from ' + esc(VIEW.name(e)); } },
      { el: 'meaning', get: function (e) { return e.meaning; },
        attr: function (e) { return esc(VIEW.name(e)) + (e.program ? ', ' + esc(pretty(e.program)) : ''); } }
    ]
  } : {
    rowClass: 'entry-row',
    name:   function (e) { return e.mentor || 'Name withheld'; },
    title:  function (e) { return e.title || e.venue || 'Untitled'; },
    formerLabel: 'Former faculty', currentLabel: 'Current faculty',
    text:   function (e) {
      return [e.title, e.venue, e.accomplishments, e.notes, e.howMentored, e.mentoringMeaning,
              e.impactStudent, e.impactFaculty].filter(Boolean).join(' ');
    },
    mentees: function (e) {
      var named = (e.students || e.mentees || []).length;
      var nums = String(e.menteeCount || '').match(/\d+/g);
      return Math.max(named, nums ? Math.max.apply(null, nums.map(Number)) : 0);
    },
    filters: [
      { id: 'discipline', all: 'All focus areas', get: function (e) { return (e.disciplines || []).map(pretty); } },
      { id: 'type', all: 'All activity types', get: function (e) { return [pretty(e.venueType)]; } },
      { id: 'kind', all: 'All kinds of mentoring', get: function (e) { return e.mentoringKinds || []; } }
    ],
    stats: function (list) {
      return [
        [list.length, list.length === 1 ? 'Mentoring activity' : 'Mentoring activities'],
        [uniq(list.map(function (e) { return (e.mentor || '').toLowerCase().trim(); })).length, 'Mentors', 'Mentor'],
        [list.reduce(function (n, e) { return n + VIEW.mentees(e); }, 0), 'Mentees involved', 'Mentee involved'],
        [uniq([].concat.apply([], list.map(function (e) { return (e.disciplines || []).map(pretty); }))).length, 'Focus areas', 'Focus area']
      ];
    },
    bars: { title: 'Kinds of mentoring', filter: 'kind', get: function (e) { return e.mentoringKinds || []; } },
    quoteSets: [
      { el: 'meaning', get: function (e) { return e.mentoringMeaning; },
        attr: function (e) { return esc(VIEW.name(e)) + (e.mentorRole ? ', ' + esc(e.mentorRole) : ''); } }
    ]
  };

  var all = [];

  /* ---------- scrolling: inside the Brightspot iframe the parent page scrolls ---------- */
  function scrollToEl(el) {
    var y = el.getBoundingClientRect().top + (window.pageYOffset || 0) - 100;   // headroom for a sticky site header
    if (window.parentIFrame && window.parentIFrame.scrollToOffset) {
      window.parentIFrame.scrollToOffset(0, Math.max(0, y));
    } else {
      window.scrollTo({ top: Math.max(0, y), behavior: 'smooth' });
    }
  }

  /* ---------- top-of-page pieces ---------- */
  function renderLinks() {
    document.querySelectorAll('[data-link]').forEach(function (a) {
      var url = CONFIG[a.getAttribute('data-link')];
      if (isUrl(url)) a.href = url; else a.style.display = 'none';
    });
    var cta = document.querySelector('.submit-cta');           // hide the bar if no button is usable
    if (cta && !Array.prototype.some.call(cta.querySelectorAll('a'), function (a) { return a.style.display !== 'none'; })) {
      cta.style.display = 'none';
    }
  }

  function renderStats() {
    $('stats').innerHTML = VIEW.stats(all).map(function (s) {
      return '<div class="stat"><div class="stat-num">' + s[0] + '</div><div class="stat-label">' + esc(s[0] === 1 && s[2] ? s[2] : s[1]) + '</div></div>';
    }).join('');
  }

  // Short answers shown as quotation cards. The section stays hidden until at least one exists.
  function renderQuotes(set) {
    var box = $('quotes-' + set.el), section = $('section-' + set.el);
    if (!box) return;
    var items = all.filter(function (e) { return String(set.get(e) || '').trim(); });
    if (!items.length) return;
    section.classList.remove('hidden');
    var LIMIT = 4;
    function card(e) {
      return '<figure class="quote-card" data-entry-id="' + esc(e.id) + '" tabindex="0">' +
        '<blockquote><p>' + para(String(set.get(e)).trim()) + '</p></blockquote>' +
        '<figcaption>' + set.attr(e) + (isFormer(e) ? ' <span class="badge">' + VIEW.formerLabel + '</span>' : '') +
        '</figcaption></figure>';
    }
    function draw(showAll) {
      box.innerHTML = (showAll ? items : items.slice(0, LIMIT)).map(card).join('') +
        (!showAll && items.length > LIMIT
          ? '<button type="button" class="more-btn">Show all ' + items.length + '</button>' : '');
      var more = box.querySelector('.more-btn');
      if (more) more.addEventListener('click', function () { draw(true); });
    }
    draw(false);
  }

  // Counts per choice, as bars. Clicking a bar filters the entry list below.
  function renderBars() {
    var counts = {};
    all.forEach(function (e) { VIEW.bars.get(e).forEach(function (v) { counts[v] = (counts[v] || 0) + 1; }); });
    var rows = Object.keys(counts).map(function (k) { return [k, counts[k]]; })
      .sort(function (a, b) { return b[1] - a[1] || a[0].localeCompare(b[0]); });
    if (!rows.length) return;
    $('section-bars').classList.remove('hidden');
    var max = rows[0][1];
    $('bars').innerHTML = rows.map(function (r) {
      return '<button type="button" class="bar-row" data-value="' + esc(r[0]) + '" title="Show these entries">' +
        '<span class="bar-label">' + esc(r[0]) + '</span>' +
        '<span class="bar-track"><span class="bar-fill" style="width:' + Math.max(4, Math.round(r[1] / max * 100)) + '%"></span></span>' +
        '<span class="bar-num">' + r[1] + '</span></button>';
    }).join('');
    $('bars').querySelectorAll('.bar-row').forEach(function (b) {
      b.addEventListener('click', function () {
        var sel = $('filter-' + VIEW.bars.filter);
        sel.value = b.getAttribute('data-value');
        renderEntries();
        scrollToEl($('section-entries'));
      });
    });
  }

  function renderCloud() {
    var counts = {};
    all.forEach(function (e) {
      VIEW.text(e).toLowerCase().replace(/[^a-záéíóúñü'\-\s]/g, ' ').split(/\s+/).forEach(function (w) {
        w = w.replace(/'/g, '').replace(/^-+|-+$/g, '');
        if (w.length < 4 || STOPWORDS.has(w)) return;
        counts[w] = (counts[w] || 0) + 1;
      });
    });
    var top = Object.keys(counts).map(function (k) { return [k, counts[k]]; })
      .sort(function (a, b) { return b[1] - a[1] || a[0].localeCompare(b[0]); }).slice(0, 40);
    if (top.length < 8) return;                               // too little text to be meaningful
    $('section-cloud').classList.remove('hidden');
    var hi = top[0][1], lo = top[top.length - 1][1], range = Math.max(1, hi - lo);
    top.sort(function (a, b) { return a[0].localeCompare(b[0]); });
    $('word-cloud').innerHTML = top.map(function (p) {
      var t = (p[1] - lo) / range;
      return '<span style="font-size:' + (15 + t * 34).toFixed(1) + 'px;opacity:' + (0.6 + t * 0.4).toFixed(2) +
        ';color:' + (t > 0.5 ? 'var(--byu-navy)' : 'var(--byu-royal)') + '">' +
        esc(p[0].charAt(0).toUpperCase() + p[0].slice(1)) + '</span>';
    }).join('');
  }

  function renderGallery() {
    var tiles = [];
    all.forEach(function (e) {
      images(e).forEach(function (src) { tiles.push({ id: e.id, src: src, cap: VIEW.title(e) + ' · ' + VIEW.name(e) }); });
    });
    if (!tiles.length) return;
    $('section-gallery').classList.remove('hidden');
    $('gallery').innerHTML = tiles.slice(0, 12).map(function (t) {
      return '<div class="gallery-item" data-entry-id="' + esc(t.id) + '" tabindex="0">' +
        '<img src="' + esc(t.src) + '" alt="" loading="lazy" onerror="this.parentElement.remove()">' +
        '<div class="caption">' + esc(t.cap) + '</div></div>';
    }).join('');
  }

  /* ---------- entries ---------- */
  function buildFilters() {
    var html = '<input type="search" id="search" placeholder="Search entries…" aria-label="Search entries">';
    VIEW.filters.forEach(function (f) {
      var vals = uniq([].concat.apply([], all.map(f.get))).sort();
      html += '<select id="filter-' + f.id + '" aria-label="' + esc(f.all) + '"' + (vals.length ? '' : ' hidden') + '>' +
        '<option value="">' + esc(f.all) + '</option>' +
        vals.map(function (v) { return '<option>' + esc(v) + '</option>'; }).join('') + '</select>';
    });
    var hasFormer = all.some(isFormer);
    html += '<select id="filter-status" aria-label="Current or former"' + (hasFormer ? '' : ' hidden') + '>' +
      '<option value="">Current and former</option>' +
      '<option value="current">' + VIEW.currentLabel + '</option>' +
      '<option value="former">' + VIEW.formerLabel + '</option></select>';
    html += '<select id="sort" aria-label="Sort"><option value="new">Newest first</option>' +
      '<option value="old">Oldest first</option><option value="name">By name</option>' +
      '<option value="title">By title</option></select>';
    $('entries-controls').innerHTML = html;
    $('entries-controls').querySelectorAll('input,select').forEach(function (el) {
      el.addEventListener(el.tagName === 'INPUT' ? 'input' : 'change', renderEntries);
    });
  }

  function filtered() {
    var q = $('search').value.trim().toLowerCase();
    var status = $('filter-status').value;
    var list = all.filter(function (e) {
      if (status && (isFormer(e) ? 'former' : 'current') !== status) return false;
      for (var i = 0; i < VIEW.filters.length; i++) {
        var want = $('filter-' + VIEW.filters[i].id).value;
        if (want && VIEW.filters[i].get(e).indexOf(want) === -1) return false;
      }
      if (q && (VIEW.name(e) + ' ' + (e.mentorName || '') + ' ' + (e.students || []).join(' ') + ' ' + VIEW.text(e))
                 .toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    var sort = $('sort').value;
    list.sort(function (a, b) {
      if (sort === 'name')  return VIEW.name(a).localeCompare(VIEW.name(b));
      if (sort === 'title') return VIEW.title(a).localeCompare(VIEW.title(b));
      var d = String(b.createdAt || '').localeCompare(String(a.createdAt || ''));
      return sort === 'old' ? -d : d;
    });
    return list;
  }

  function chips(list, cls) {
    return list.map(function (v) { return '<span class="chip ' + (cls || '') + '">' + esc(v) + '</span>'; }).join('');
  }
  function badge(e) { return isFormer(e) ? '<span class="badge">' + VIEW.formerLabel + '</span>' : ''; }

  function rowHtml(e) {
    var when = esc(e.term || e.date || fmtDate(e.createdAt));
    if (KIND === 'students') {
      var areas = VIEW.areas(e);
      return '<div class="student-entry-row" data-entry-id="' + esc(e.id) + '" tabindex="0" role="button" aria-expanded="false">' +
        '<div class="row-num"></div><div class="meta">' +
          '<div class="name-line"><span class="student-name">' + esc(VIEW.name(e)) + '</span>' + badge(e) +
            (e.mentorName ? '<span class="mentor-line-small">mentored by ' + esc(e.mentorName) + '</span>' : '') +
            '<span class="date-mono">' + when + '</span></div>' +
          '<div class="venue-line">' + esc(VIEW.title(e)) + '</div>' +
          (areas.length ? '<div class="chip-line">' + chips(areas) + '</div>' : '') +
        '</div><div class="right-meta"><span class="program-tag">' + esc(pretty(e.program)) + '</span></div></div>';
    }
    var names = e.students || e.mentees || [];
    var n = VIEW.mentees(e);
    var preview = names.slice(0, 4).join(', ') + (names.length > 4 ? ', +' + (names.length - 4) + ' more' : '');
    return '<div class="entry-row" data-entry-id="' + esc(e.id) + '" tabindex="0" role="button" aria-expanded="false">' +
      '<div class="row-num"></div><div class="meta">' +
        '<div class="mentor-line"><span class="mentor-name">' + esc(VIEW.name(e)) + '</span>' + badge(e) +
          '<span class="date">' + when + '</span></div>' +
        '<div class="project">' + (e.venueType ? '<span class="type">' + esc(pretty(e.venueType)) + '</span>' : '') +
          esc(VIEW.title(e)) + '</div>' +
        (preview ? '<div class="students">With ' + esc(preview) + '</div>' : '') +
        ((e.mentoringKinds || []).length ? '<div class="chip-line">' + chips(e.mentoringKinds) + '</div>' : '') +
      '</div><div class="right-meta">' +
        (n ? '<span class="student-count">' + n + '</span><span>' + (n === 1 ? 'mentee' : 'mentees') + '</span>' : '') +
        '<span class="discipline-tag">' + esc((e.disciplines || []).map(pretty).join(', ')) + '</span></div></div>';
  }

  function field(label, body, cls) {
    return body ? '<div class="field ' + (cls || '') + '"><div class="field-label">' + esc(label) +
      '</div><div class="field-content">' + body + '</div></div>' : '';
  }
  function textField(label, v, cls) { return field(label, v ? '<p>' + para(v) + '</p>' : '', cls); }

  function detailHtml(e) {
    var sub, body;
    if (KIND === 'students') {
      sub = [VIEW.name(e) + (e.mentorName ? ', mentored by ' + e.mentorName : ''), pretty(e.program),
             e.gradYear ? 'Class of ' + e.gradYear : '', e.venueDesc !== VIEW.title(e) ? e.venueDesc : '',
             e.term || e.date, isFormer(e) ? VIEW.formerLabel : ''];
      body = textField('My story', e.transformative) +
        textField('What it felt like to be mentored well', e.joy) +
        textField('A thank-you to my mentor', e.gratitude, 'field-quote') +
        field('How I grew', (e.growth ? '<p>' + para(e.growth) + '</p>' : '') +
              (VIEW.areas(e).length ? '<div class="chip-line">' + chips(VIEW.areas(e)) + '</div>' : '')) +
        (e.aimsResponses || []).map(function (r) { return textField(AIMS[r.aim] || r.label, r.response); }).join('') +
        textField('Looking back', e.lookingBack) +
        textField('What being mentored well means to me', e.meaning, 'field-quote') +
        textField('Now', e.currentPosition);
    } else {
      var names = e.students || e.mentees || [];
      sub = [pretty(e.venueType), (e.disciplines || []).map(pretty).join(', '),
             'Mentored by ' + VIEW.name(e) + (e.mentorRole ? ' (' + e.mentorRole + ')' : ''),
             e.venue && e.venue !== VIEW.title(e) ? e.venue : '', e.term || e.date,
             isFormer(e) ? VIEW.formerLabel + (e.yearsAtBYU ? ', ' + e.yearsAtBYU : '') : ''];
      body = field('Students mentored' + (VIEW.mentees(e) ? ' (' + VIEW.mentees(e) + ')' : ''),
                   names.length ? '<p>' + esc(names.join(', ')) + '</p>' : (e.menteeLevel ? '<p>' + esc(pretty(e.menteeLevel)) + '</p>' : '')) +
        textField('What we did', e.accomplishments) +
        textField('How I mentored', e.howMentored) +
        field('Kinds of mentoring this shows', (e.mentoringKinds || []).length ? '<div class="chip-line">' + chips(e.mentoringKinds) + '</div>' : '') +
        textField('Impact on students', e.impactStudent) +
        textField('Impact on me', e.impactFaculty) +
        textField('Mentor reflection', e.notes) +
        textField('What mentoring means to me', e.mentoringMeaning, 'field-quote');
    }
    var pics = images(e).map(function (src) {
      return '<img class="modal-img" src="' + esc(src) + '" alt="" loading="lazy" onerror="this.remove()">';
    }).join('');
    return '<h2>' + esc(VIEW.title(e)) + '</h2><div class="modal-sub">' +
      sub.filter(Boolean).map(esc).join(' &middot; ') + '</div>' + body + pics;
  }

  function closePanel(scrollBack) {
    var panel = $('entries-list').querySelector('.entry-detail');
    if (!panel) return null;
    var id = panel.getAttribute('data-panel-for'), row = panel.previousElementSibling;
    panel.remove();
    if (row) { row.classList.remove('is-open'); row.setAttribute('aria-expanded', 'false'); if (scrollBack) scrollToEl(row); }
    return id;
  }

  function openEntry(id, scroll) {
    var e = all.filter(function (x) { return x.id === id; })[0];
    if (!e) return;
    var row = $('entries-list').querySelector('[data-entry-id="' + id + '"]');
    if (!row) {                                  // hidden by the current filters: clear them
      $('entries-controls').querySelectorAll('input,select').forEach(function (el) { if (el.id !== 'sort') el.value = ''; });
      renderEntries();
      row = $('entries-list').querySelector('[data-entry-id="' + id + '"]');
      if (!row) return;
    }
    var was = closePanel(false);
    if (was === id && !scroll) return;           // clicking an open entry closes it
    var panel = document.createElement('div');
    panel.className = 'entry-detail';
    panel.setAttribute('data-panel-for', id);
    panel.setAttribute('role', 'region');
    panel.innerHTML = '<button type="button" class="detail-close detail-close-top" aria-label="Close entry">Close &times;</button>' +
      '<div class="detail-body">' + detailHtml(e) + '</div>' +
      '<button type="button" class="detail-close detail-close-bottom">Close entry &uarr;</button>';
    row.classList.add('is-open'); row.setAttribute('aria-expanded', 'true');
    row.parentNode.insertBefore(panel, row.nextSibling);
    panel.querySelector('.detail-close-top').addEventListener('click', function () { closePanel(false); });
    panel.querySelector('.detail-close-bottom').addEventListener('click', function () { closePanel(true); });
    if (scroll) scrollToEl(row);
  }

  function renderEntries() {
    var list = filtered();
    $('entries-count').textContent = list.length + ' of ' + all.length + (all.length === 1 ? ' entry' : ' entries') + ' shown';
    $('entries-list').innerHTML = list.length ? list.map(rowHtml).join('')
      : '<div class="entry-empty">' + (all.length ? 'No entries match those filters.' : 'No entries yet.') + '</div>';
  }

  /* ---------- start ---------- */
  function start(list) {
    all = (list || []).filter(function (e) { return e && e.id && !e.allPrivate; });
    renderLinks();
    renderStats();
    VIEW.quoteSets.forEach(renderQuotes);
    renderBars();
    renderCloud();
    renderGallery();
    buildFilters();
    renderEntries();

    $('entries-list').addEventListener('click', function (ev) {
      var row = ev.target.closest('.' + VIEW.rowClass);
      if (row) openEntry(row.getAttribute('data-entry-id'), false);
    });
    document.addEventListener('click', function (ev) {
      var hit = ev.target.closest('.quote-card, .gallery-item');
      if (hit) openEntry(hit.getAttribute('data-entry-id'), true);
    });
    document.addEventListener('keydown', function (ev) {
      if (ev.key === 'Escape') { closePanel(false); return; }
      if (ev.key !== 'Enter' && ev.key !== ' ') return;
      var t = ev.target.closest && ev.target.closest('[data-entry-id][tabindex]');
      if (!t) return;
      ev.preventDefault();
      openEntry(t.getAttribute('data-entry-id'), !t.classList.contains(VIEW.rowClass));
    });
  }

  fetch('data/' + KIND + '.json', { cache: 'no-cache' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
    .then(start)
    .catch(function (err) {
      console.error('[mentoring archive] could not load data/' + KIND + '.json:', err);
      $('entries-list').innerHTML = '<div class="entry-empty">The archive could not be loaded. Please try again later.</div>';
      renderLinks();
    });
})();
