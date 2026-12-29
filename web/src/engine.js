/* The messy-list engine: a port of recordforge/messy. tests/test_web_parity.py
   checks that it makes the same rows, changes and files as the Python one.
   Randomness is drawn in the same order there, so keep the order here. */
const RF = (() => {
  'use strict';
  const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  const p2 = n => String(n).padStart(2, '0'), commas = n => String(n).replace(/\B(?=(\d{3})+$)/g, ',');

  // ---- values -----------------------------------------------------------------
  /* A calendar day with no time or time zone. */
  class Day {
    constructor(n) { const d = new Date(n * 864e5); this.n = n; this.y = d.getUTCFullYear(); this.m = d.getUTCMonth() + 1; this.d = d.getUTCDate(); }
    static of(y, m, d) { return new Day(Date.UTC(y, m - 1, d) / 864e5); }
    static iso(s) { return Day.of(...s.split('-').map(Number)); }
    plus(n) { return new Day(this.n + n); }
    get month() { return MONTHS[this.m - 1]; }
    get long() { return `${this.month} ${this.d}, ${this.y}`; }
    toString() { return `${this.y}-${p2(this.m)}-${p2(this.d)}`; }
  }
  /* An amount in whole cents, so sums stay exact. */
  class Money {
    constructor(cents) { this.cents = cents; }
    get whole() { return Math.floor(this.cents / 100); }
    get isWhole() { return this.cents % 100 === 0; }
    get comma() { return `${commas(this.whole)}.${p2(this.cents % 100)}`; }
    toString() { return `${this.whole}.${p2(this.cents % 100)}`; }
  }
  const plain = v => v === null || v === undefined ? '' : String(v);
  const isBlank = v => v === null || v === undefined || v === '';
  const rpartition = (s, sep) => { const i = s.lastIndexOf(sep); return i < 0 ? ['', '', s] : [s.slice(0, i), sep, s.slice(i + sep.length)]; };
  /* Python rounds halves to the even number. */
  const roundEven = x => { const f = Math.floor(x), r = x - f; return r > .5 || (r === .5 && f % 2) ? f + 1 : f; };
  const share = (rate, total) => total && rate > 0 ? Math.min(total, Math.max(1, roundEven(rate * total))) : 0;

  // ---- what each cell problem does ----------------------------------------------
  const dateText = (v, style) => {
    const yy = p2(v.y % 100), mon = v.month.slice(0, 3);
    return [`${v.m}/${v.d}/${v.y}`, `${p2(v.m)}/${p2(v.d)}/${yy}`, v.long, `${v.d}-${mon}-${yy}`, `${v.y}-${p2(v.m)}-${p2(v.d)}`, `${p2(v.d)}.${p2(v.m)}.${v.y}`, `${mon} ${v.d} ${v.y}`, `${v.d}/${v.m}/${v.y}`][style];
  };
  const isLetters = s => /^\p{L}+$/u.test(s);
  const CELL = {
    broken_links: (v, c, rng) => `${plain(v).replace(/\d+$/, '')}9${rng.int(1000, 9999)}`,
    garbled_text: v => { const t = plain(v), out = [...t].map(ch => DATA.garbled[ch] || ch).join(''); return out !== t ? out : null; },
    lost_zeros: v => { const t = plain(v); return t.startsWith('0') && /[^0]/.test(t) ? t.replace(/^0+/, '') : null; },
    vague_dates: (v, c, rng) => rng.choice([`Q${Math.floor((v.m - 1) / 3) + 1} ${v.y}`, `end of ${v.month}`, `${v.month} ${v.y}?`, `${v.y}`]),
    bad_emails: (v, c, rng) => { const t = plain(v), i = t.indexOf('@'), name = t.slice(0, i), domain = t.slice(i + 1); return rng.choice([`${name}@`, `${name}${domain}`, `${name}@${domain.replaceAll('.', ',')}`, `${t}; accounts@${domain}`, `${name} @${domain}`]); },
    missing: () => '',
    placeholders: (v, c, rng) => rng.choice(c.role === 'date' ? ['TBD', 'N/A', '1/1/1900', 'unknown'] : ['N/A', 'TBD', '-', 'unknown', 'none', '?']),
    cell_errors: (v, c, rng) => rng.choice(['#REF!', '#N/A', '#VALUE!', '#NAME?']),
    typos: (v, c, rng) => {
      const t = plain(v), spots = []; for (let i = 1; i < t.length - 2; i++) if (isLetters(t.slice(i, i + 2)) && t[i] !== t[i + 1]) spots.push(i);
      if (!spots.length) return null;
      const i = rng.choice(spots); return rng.random() < .5 ? t.slice(0, i) + t[i + 1] + t[i] + t.slice(i + 2) : t.slice(0, i) + t.slice(i + 1);
    },
    spaces: (v, c, rng) => { const t = plain(v), forms = [`${t} `, ` ${t}`, `${t}  `]; if (t.includes(' ')) forms.push(t.replace(' ', '  '), t.replace(' ', '\u00a0')); return rng.choice(forms); },
    casing: (v, c, rng) => { const t = plain(v), forms = [t.toUpperCase(), t.toLowerCase()].filter(f => f !== t); return forms.length ? rng.choice(forms) : null; },
    date_formats: (v, c, rng, office) => dateText(v, office ? ({ 1: 2, 2: 7 }[office] ?? 3) : rng.below(7)),
    value_variants: (v, c, rng, office) => { const forms = (c.variants || {})[plain(v)] || []; return !forms.length ? null : office ? forms[(office - 1) % forms.length] : rng.choice(forms); },
    company_variants: (v, c, rng) => {
      const t = plain(v), [base, , suffix] = rpartition(t, ' ');
      if (!DATA.suffixForms[suffix] || !base) return rng.choice([t.toUpperCase(), `The ${t}`]);
      const forms = DATA.suffixForms[suffix].map(s => `${base} ${s}`.trim()); forms.push(`${base}, ${suffix}`, t.toUpperCase());
      if (base.includes(' & ')) forms.push(t.replaceAll(' & ', ' and '));
      return rng.choice(forms.filter(f => f !== t));
    },
    name_order: v => { const [first, , last] = rpartition(plain(v), ' '); return first ? `${last}, ${first}` : null; },
    money_text: (v, c, rng, office) => {
      const w = v.whole; let forms = [`$${v.comma}`, `$${commas(w)}`, `${w} USD`, `USD ${commas(w)}`, `${commas(w)}.00`];
      if (w >= 1000 && w % 1000 === 0) forms.push(`${w / 1000}k`);
      if (!v.isWhole) forms = [`$${v.comma}`, `${v} USD`, `USD ${v.comma}`];
      return office ? forms[office % 3] : rng.choice(forms);
    },
    phone_formats: (v, c, rng, office) => {
      const d = plain(v).replace(/\D/g, '').slice(-10); if (d.length !== 10) return null;
      const a = d.slice(0, 3), b = d.slice(3, 6), e = d.slice(6), forms = [`${a}-${b}-${e}`, `${a}.${b}.${e}`, d, `+1 ${a} ${b} ${e}`, `1-${a}-${b}-${e}`, `(${a})${b}-${e}`, `(${a}) ${b}-${e} x${rng.int(10, 99)}`];
      return office ? forms[office] : rng.choice(forms);
    },
  };
  /* Stands in for the generator when we only ask "can this cell be changed?" */
  const STILL = { choice: a => a[0], int: a => a, below: () => 0, random: () => 0 };

  // ---- breaking a list -------------------------------------------------------------
  const change = (problem, column, messy, clean, row = null) => ({ problem, column, messy, clean, row });
  const newRow = (cells, source, office = 0, isExtra = false) => ({ cells: { ...cells }, source, office, isExtra, changes: [], repeats: null });
  const setCell = (row, col, problem, value) => { row.changes.push(change(problem, col.key, value, row.cells[col.key])); row.cells[col.key] = value; };
  function freeCells(rows, cols) {
    const free = [];
    for (const r of rows) for (const c of cols) if (!isBlank(r.cells[c.key]) && !r.changes.some(x => x.column === c.key)) free.push([r, c]);
    return free;
  }
  function breakCells(rows, sheet, problem, roles, rate, rng, isCombined, isJoined) {
    const fn = CELL[problem]; let cols = sheet.columns.filter(c => roles.includes(c.role));
    if (problem === 'missing' || problem === 'placeholders') cols = cols.filter(c => c.key !== sheet.keyColumn);
    if (problem === 'placeholders' && isJoined) { const parts = sheet.joins.flatMap(j => j.parts); cols = cols.filter(c => !parts.includes(c.key)); }
    const isHabit = isCombined && DATA.teamHabits.includes(problem); let pool = freeCells(rows, cols);
    if (isHabit) pool = pool.filter(([r]) => r.office);
    else { pool = pool.filter(([r, c]) => fn(r.cells[c.key], c, STILL, 0) !== null); pool = rng.sample(pool, share(rate, pool.length)); }
    for (const [r, c] of pool) { const v = r.cells[c.key], n = fn(v, c, rng, isHabit ? r.office : 0); if (n !== null && n !== v) setCell(r, c, problem, n); }
  }
  function swapColumns(rows, sheet, rate, rng) {
    const find = role => sheet.columns.find(c => c.role === role);
    const pairs = DATA.swaps.map(([a, b]) => [find(a), find(b)]).filter(([a, b]) => a && b); if (!pairs.length) return;
    const free = rows.filter(r => !r.changes.length);
    for (const r of rng.sample(free, share(rate, free.length))) {
      const [from, to] = rng.choice(pairs), moved = r.cells[from.key], lost = r.cells[to.key]; if (isBlank(moved) || isBlank(lost)) continue;
      r.changes.push(change('wrong_column', to.key, moved, lost), change('wrong_column', from.key, '', moved)); r.cells[to.key] = moved; r.cells[from.key] = '';
    }
  }
  function reuseIds(rows, sheet, rate, rng) {
    const col = sheet.columns.find(c => c.key === sheet.keyColumn), free = rows.filter(r => !r.changes.some(c => c.column === col.key));
    const n = Math.min(share(rate, free.length), Math.floor(free.length / 2)), picked = rng.sample(free, n * 2);
    for (let i = 0; i < n; i++) setCell(picked[i], col, 'reused_ids', picked[n + i].cells[col.key]);
  }
  const nextId = (id, step) => { const digits = /\d*$/.exec(id)[0]; return id.slice(0, id.length - digits.length) + String(Number(digits || 0) + step).padStart(digits.length || 1, '0'); };
  const otherName = (v, col, rng) => DATA.words.NICKNAMES[plain(v)] || CELL[col.role === 'company' ? 'company_variants' : 'casing'](v, col, rng, 0) || v;
  function nearDuplicates(rows, sheet, rate, rng) {
    const names = sheet.columns.filter(c => ['company', 'person', 'first'].includes(c.role)), k = sheet.keyColumn;
    const last = sheet.rows.reduce((m, r) => plain(r[k]) > m ? plain(r[k]) : m, '');
    return rng.sample(rows, share(rate, rows.length)).map((r, i) => {
      const cells = { ...sheet.rows[r.source], [k]: nextId(last, i + 1) };
      for (const c of names) cells[c.key] = otherName(cells[c.key], c, rng);
      for (const c of sheet.columns) if (c.role === 'phone' && cells[c.key]) cells[c.key] = CELL.phone_formats(cells[c.key], c, rng, 0);
      const extra = newRow(cells, r.source, r.office, true); extra.changes.push(change('near_duplicates', null, cells[k], null)); return extra;
    });
  }
  const exactDuplicates = (rows, rate, rng) => rng.sample(rows, share(rate, rows.length)).map(r => {
    const copy = newRow(r.cells, r.source, r.office, true); copy.changes.push(change('exact_duplicates', null, null, null)); copy.repeats = r; return copy;
  });
  function breakRows(sheet, options, rng, isCombined) {
    const total = Math.max(sheet.rows.length, 1), rows = sheet.rows.map((r, i) => newRow(r, i, isCombined ? Math.floor(i * 3 / total) : 0));
    if (options.wrong_column) swapColumns(rows, sheet, options.wrong_column, rng);
    if (options.reused_ids) reuseIds(rows, sheet, options.reused_ids, rng);
    for (const [problem, roles] of DATA.cellProblems) if (options[problem]) breakCells(rows, sheet, problem, roles, options[problem], rng, isCombined, !!options.joined_columns);
    const extras = []; if (options.near_duplicates) extras.push(...nearDuplicates(rows, sheet, options.near_duplicates, rng));
    if (options.exact_duplicates) extras.push(...exactDuplicates(rows, options.exact_duplicates, rng));
    const out = [...rows];
    for (const x of extras) { const spots = []; out.forEach((r, i) => { if (r.office === x.office) spots.push(i + 1); }); out.splice(rng.choice(spots.length ? spots : [out.length]), 0, x); }
    return out;
  }

  // ---- laying it out ------------------------------------------------------------------
  const isJoin = c => !!c.parts;
  const fill = (layout, values) => { let i = 0; return layout.replace(/\{(\d*)\}/g, (m, n) => values[n === '' ? i++ : +n]); };
  function renderJoin(join, cells, isFlipped) {
    const values = join.parts.map(p => plain(cells[p])), text = fill(isFlipped && join.flipped ? join.flipped : join.layout, values);
    return values.every(Boolean) ? text : text.split(/\s+/).filter(Boolean).join(' ').replace(/^[ ,]+|[ ,]+$/g, '').replaceAll(' ,', ',');
  }
  function shownColumns(sheet, options) {
    const joins = options.joined_columns ? sheet.joins : [], shown = [];
    for (const c of sheet.columns) { const item = joins.find(j => j.parts.includes(c.key)) || c; if (!shown.includes(item)) shown.push(item); }
    return shown;
  }
  const blanks = n => Array(n).fill('');
  const sheetRow = (kind, values, messy = null) => ({ kind, values, messy });
  function layOut(sheet, broken, options, rng, today) {
    const shown = shownColumns(sheet, options), labelOf = k => sheet.columns.find(c => c.key === k).label, headers = [], changes = [];
    for (const c of shown) {
      let text = c.label;
      if (isJoin(c)) { changes.push(change('joined_columns', c.label, text, `Split into ${c.parts.map(labelOf).join(', ')}`)); headers.push(text); continue; }
      if (options.header_names && c.aliases) { text = rng.choice(c.aliases); changes.push(change('header_names', c.key, text, c.label)); }
      headers.push(text);
    }
    // Names written last name first. One team always does.
    const flip = shown.find(j => isJoin(j) && j.flipped), flipRate = options.name_order || 0;
    if (flip && flipRate) {
      const isCombined = broken.some(r => r.office);
      for (const r of broken) {
        const isHit = isCombined ? r.office === 1 : rng.random() < flipRate;
        if (isHit && !r.isExtra && flip.parts.every(p => r.cells[p])) r.changes.push(change('name_order', flip.label, renderJoin(flip, r.cells, true), renderJoin(flip, sheet.rows[r.source])));
      }
    }
    const width = headers.length, money = shown.map((c, i) => c.role === 'money' ? i : -1).filter(i => i >= 0);
    let blocks = [['', broken]];
    if (sheet.groupColumn && (options.section_rows || options.subtotals)) {
      const by = new Map(); for (const r of broken) { const g = plain(sheet.rows[r.source][sheet.groupColumn]); if (!by.has(g)) by.set(g, []); by.get(g).push(r); }
      blocks = [...by].sort((a, b) => a[0] < b[0] ? -1 : 1);
    }
    const body = [];
    for (const [name, block] of blocks) {
      if (options.section_rows && name) body.push(sheetRow('section', [name.toUpperCase(), ...blanks(width - 1)]));
      for (const r of block) body.push(sheetRow('data', shown.map(c => isJoin(c) ? renderJoin(c, r.cells, r.changes.some(x => x.problem === 'name_order' && x.column === c.label)) : r.cells[c.key]), r));
      if (options.subtotals && money.length) {
        const values = blanks(width); values[0] = `${name} total`.trim();
        for (const i of money) values[i] = new Money(block.reduce((sum, r) => { const a = r.isExtra ? null : sheet.rows[r.source][shown[i].key]; return a ? sum + a.cents : sum; }, 0));
        body.push(sheetRow('subtotal', values));
      }
    }
    if (options.blank_rows) {
      const spots = []; body.forEach((r, i) => { if (i > 0 && r.kind === 'data' && body[i - 1].kind === 'data') spots.push(i); });
      for (const i of rng.sample(spots, Math.min(spots.length, Math.max(1, Math.floor(body.length / 25)))).sort((a, b) => b - a)) body.splice(i, 0, sheetRow('blank', blanks(width)));
    }
    if (options.repeated_headers) {
      let spots = []; for (let i = DATA.repeatEvery; i < body.length; i += DATA.repeatEvery) spots.push(i); if (!spots.length) spots = [Math.floor(body.length / 2)];
      for (const i of spots.reverse()) body.splice(i, 0, sheetRow('header_repeat', [...headers]));
    }
    if (options.footer_notes) body.push(sheetRow('blank', blanks(width)), sheetRow('footer', ['* Yellow = waiting on an answer. Ask before you delete anything.', ...blanks(width - 1)]));
    if (options.empty_column) {
      const spot = Math.floor(headers.length / 2); headers.splice(spot, 0, 'Field_07');
      for (const r of body) r.values.splice(spot, 0, r.kind === 'header_repeat' ? 'Field_07' : '');
      changes.push(change('empty_column', null, 'Field_07', 'Leave this column out'));
    }
    if (options.unlabeled_column) {
      headers.push(''); for (const r of body) r.values.push(r.kind === 'data' && rng.random() < .15 ? rng.choice(DATA.sideNotes) : '');
      changes.push(change('unlabeled_column', null, 'side notes', 'Name it or leave it out'));
    }
    const top = [];
    if (options.title_rows) {
      const day = today.plus(-rng.int(20, 400));
      for (const t of [sheet.title.toUpperCase(), `Last updated ${day.m}/${day.d}/${day.y}, do not sort!!`, '']) top.push(sheetRow(t ? 'title' : 'blank', [t, ...blanks(headers.length - 1)]));
    }
    const table = { sheet, shown, headers, options, rows: [...top, sheetRow('header', [...headers]), ...body], headerRow: top.length + 1, changes, highlighted: new Set() };
    for (const c of changes) c.row = table.headerRow;
    if (options.color_meaning) {
      const numbers = []; table.rows.forEach((r, i) => { if (r.kind === 'data') numbers.push(i + 1); });
      table.highlighted = new Set(rng.sample(numbers, Math.max(1, Math.floor(numbers.length / 12))).sort((a, b) => a - b));
      for (const n of table.highlighted) changes.push(change('color_meaning', null, 'yellow row', 'Waiting on an answer. Needs a status column', n));
    }
    numberChanges(table); return table;
  }
  function numberChanges(table) {
    const rowOf = new Map(), firstOf = new Map();
    table.rows.forEach((r, i) => { if (r.messy) { rowOf.set(r.messy, i + 1); if (!r.messy.isExtra) firstOf.set(r.messy.source, i + 1); } });
    table.rows.forEach((r, i) => {
      const n = i + 1, fix = DATA.rowFixes[r.kind];
      if (fix) table.changes.push(change(fix[0], null, r.values.find(v => v !== '') ?? '', fix[1], n));
      else if (r.kind === 'blank' && n > table.headerRow) table.changes.push(change('blank_rows', null, '', 'Leave it out', n));
      for (const c of r.messy ? r.messy.changes : []) {
        c.row = n;
        if (c.problem === 'near_duplicates') c.clean = `Same record as row ${firstOf.get(r.messy.source)}. Keep one`;
        else if (c.problem === 'exact_duplicates') c.clean = `Copy of row ${rowOf.get(r.messy.repeats)}. Keep one`;
        table.changes.push(c);
      }
    });
  }

  // ---- clean lists --------------------------------------------------------------------
  const W = DATA.words, F = DATA.fakes, keys = Object.keys;
  const slug = t => t.normalize('NFKD').toLowerCase().replace(/[^a-z0-9]/g, '');
  const crmPhone = (rng, area) => `(${area}) 555-01${p2(rng.int(0, 99))}`;
  const between = (rng, a, b) => a.plus(rng.int(0, Math.max(b.n - a.n, 0)));
  function buildCrm(rng, nCompanies, nContacts, nDeals, today) {
    nCompanies = Math.max(nCompanies, 1); nContacts = Math.max(nContacts, 1); nDeals = Math.max(nDeals, 1);
    const pairs = []; for (const n of W.COMPANY_NAMES) for (const ind of keys(W.TRADES)) for (const t of W.TRADES[ind]) pairs.push([`${n} ${t}`, ind]);
    rng.shuffle(pairs);
    const companies = []; for (let i = 0; i < nCompanies; i++) {
      const [base, industry] = pairs[i % pairs.length], again = Math.floor(i / pairs.length), name = again ? `${base} ${again + 1}` : base;
      const [city, state, zip, area] = rng.choice(W.PLACES), staff = rng.choice([4, 9, 12, 18, 25, 40, 65, 110, 240, 600]);
      companies.push({ company_id: `C-${10001 + i}`, company_name: `${name} ${rng.choice(W.SUFFIXES)}`, industry, website: `www.${slug(name)}.example`, phone: crmPhone(rng, area),
        street: `${rng.int(10, 9900)} ${rng.choice(['Mill', 'Water', 'Union', 'Depot', 'Orchard', 'Canal'])} ${rng.choice(['St', 'Ave', 'Rd', 'Blvd'])}`,
        city, state, zip, country: 'United States', employee_count: staff, annual_revenue: new Money(staff * rng.int(90, 260) * 100000), owner: rng.choice(keys(W.REPS)) });
    }
    const contacts = [], taken = new Set(); for (let i = 0; i < nContacts; i++) {
      const co = i < companies.length ? companies[i] : rng.choice(companies), first = rng.choice(W.FIRST_NAMES), last = rng.choice(W.LAST_NAMES);
      const domain = co.website.replace(/^www\./, ''), stem = `${slug(first)}.${slug(last)}`; let email = `${stem}@${domain}`, n = 2;
      while (taken.has(email)) email = `${stem}${n++}@${domain}`; taken.add(email);
      const created = between(rng, Day.of(today.y - 8, 1, 1), today.plus(-60));
      contacts.push({ contact_id: String(i + 1).padStart(5, '0'), first_name: first, last_name: last, company_name: co.company_name, job_title: rng.choice(keys(W.JOB_TITLES)), email,
        phone: crmPhone(rng, co.phone.slice(1, 4)), city: co.city, state: co.state, zip: co.zip, country: co.country, lead_source: rng.choice(keys(W.LEAD_SOURCES)), lifecycle_stage: rng.choice(keys(W.STAGES)),
        can_email: rng.weighted(['Yes', 'No'], [4, 1]), created_date: created, last_contact_date: between(rng, created, today), owner: co.owner });
    }
    const companyOf = new Map(companies.map(c => [c.company_name, c])), deals = []; for (let i = 0; i < nDeals; i++) {
      const who = rng.choice(contacts), co = companyOf.get(who.company_name), stage = rng.choice(keys(W.DEAL_STAGES)), opened = between(rng, who.created_date, today.plus(-30));
      const close = stage.startsWith('Closed') ? between(rng, opened, today) : today.plus(rng.int(10, 180));
      const amount = new Money(rng.random() < .7 ? rng.int(3, 160) * 50000 : rng.int(150000, 7999999));
      deals.push({ deal_id: `D-${20001 + i}`, deal_name: `${rpartition(co.company_name, ' ')[0]} - ${rng.choice(W.SERVICES)}`, company_id: co.company_id, company_name: co.company_name, contact_email: who.email, stage, amount,
        opened_date: opened, close_date: close, lead_source: who.lead_source, owner: co.owner });
    }
    const address = { label: 'City/St/Zip', parts: ['city', 'state', 'zip'], layout: '{}, {} {}' }, name = { label: 'Full Name', parts: ['first_name', 'last_name'], layout: '{} {}', flipped: '{1}, {0}' };
    const sheet = (key, title, rows, keyColumn, groupColumn, joins = []) => ({ key, title, columns: DATA.columns[key], rows, keyColumn, groupColumn, joins });
    return { companies: sheet('companies', 'Companies', companies, 'company_id', 'industry', [address]), contacts: sheet('contacts', 'Contacts', contacts, 'contact_id', 'owner', [name, address]), deals: sheet('deals', 'Deals', deals, 'deal_id', 'stage') };
  }
  const fake = {
    company: rng => `${rng.choice(F.FIRST_WORDS)} ${rng.choice(F.INDUSTRY_WORDS)} ${rng.choice(F.CORP_SUFFIXES)}`,
    person: rng => `${rng.choice(F.FIRST_NAMES)} ${rng.choice(F.LAST_NAMES)}`,
    phone: rng => `(${rng.int(201, 989)}) 555-01${p2(rng.int(0, 99))}`,
    email: (rng, company) => { const s = company.split(' ')[0].toLowerCase().replace(/[^\p{L}\p{N}]/gu, ''), domain = rng.choice(F.EMAIL_DOMAINS); return `${rng.choice([...F._EMAIL_PREFIXES, s])}@${domain}`; },
    address: rng => { const [city, state] = rng.choice(F.CITIES), street = `${rng.int(100, 9999)} ${rng.choice(F.STREETS)} ${rng.choice(F.STREET_TYPES)}`; return [street, `${city}, ${state} ${rng.int(10000, 99999)}`]; },
    party: rng => { const name = fake.company(rng), [address1, address2] = fake.address(rng), phone = fake.phone(rng); return { name, address1, address2, phone, email: fake.email(rng, name) }; },
  };
  const SIMPLE = {
    customers: (rng, i) => { const company = fake.company(rng); return { customer_id: `CUST-${1000 + i}`, name: fake.person(rng), company, email: fake.email(rng, company), phone: fake.phone(rng) }; },
    vendors: (rng, i) => ({ vendor_id: `VEND-${1000 + i}`, vendor_name: fake.company(rng), contact_name: fake.person(rng), phone: fake.phone(rng), status: rng.choice(['Active', 'Pending', 'Inactive']) }),
    transactions: (rng, i, today) => { const posted_date = today.plus(rng.int(-180, 0)); return { txn_id: `TXN-${100000 + i}`, account: `ACCT-${rng.int(1000, 9999)}`, amount: new Money(rng.int(50, 5000) * 100), currency: 'USD', posted_date }; },
    employees: (rng, i) => ({ employee_id: `EMP-${1000 + i}`, name: fake.person(rng), department: rng.choice(['HR', 'Finance', 'IT', 'Operations', 'Legal', 'Marketing', 'Procurement']), title: rng.choice(['Analyst', 'Manager', 'Coordinator', 'Specialist', 'Director', 'Associate', 'Lead']), phone: fake.phone(rng) }),
    inventory: (rng, i) => ({ sku: `SKU-${10000 + i}`, item_name: rng.choice(F.PRODUCTS), quantity: rng.int(0, 250), warehouse: rng.choice(['East', 'West', 'Central', 'North', 'South']), status: rng.choice(['In Stock', 'Low Stock', 'Backorder']) }),
  };
  /* The clean list or lists for a key, and the linked customer set behind them. */
  function buildLists(key, rng, n, today) {
    if (DATA.crmLists[key]) {
      const third = Math.floor(n / 3) + 1, half = Math.floor(n / 2);
      const crm = key === 'companies' ? buildCrm(rng, n, n, half, today) : key === 'deals' ? buildCrm(rng, Math.floor(n / 4) + 1, half + 1, n, today) : buildCrm(rng, third, n, half + 1, today);
      return { sheets: DATA.crmLists[key][2].map(k => crm[k]), crm };
    }
    const [title, group] = DATA.simple[key], columns = DATA.columns[key], rows = []; for (let i = 0; i < n; i++) rows.push(SIMPLE[key](rng, i, today));
    return { sheets: [{ key, title, columns, rows, keyColumn: columns[0].key, groupColumn: group, joins: [] }], crm: null };
  }

  // ---- choices ----------------------------------------------------------------------------
  /* Problem rates for a style and level, or for a hand-picked list of problems. */
  function buildOptions(style, level, picked, format) {
    const drop = format === 'xlsx' ? DATA.csvOnly : DATA.excelOnly, scale = DATA.levels[level], out = {};
    const names = picked ? DATA.problems.map(p => p.key).filter(k => picked.includes(k)) : DATA.styles.find(s => s.key === style).problems;
    for (const k of names) { const p = DATA.problems.find(x => x.key === k); if (!drop.includes(k)) out[k] = p.group === 'layout' ? 1 : Math.min(p.rate * scale, DATA.maxRate); }
    return out;
  }
  function make({ list, style, level, problems = null, rows, format, seed, today }) {
    const rng = new PyRandom(seed), day = Day.iso(today), options = buildOptions(style, level, problems, format), { sheets, crm } = buildLists(list, rng, rows, day);
    return { tables: sheets.map(s => layOut(s, breakRows(s, options, rng, style === 'combined'), options, rng, day)), crm, rng, today: day };
  }
  return { make, plain, Day, Money, fake, commas, rpartition, roundEven };
})();
