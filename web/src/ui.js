{
'use strict';
const $ = id => document.getElementById(id), $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const num = n => Number(n).toLocaleString('en-US'), many = (n, one, more) => `${num(n)} ${n === 1 ? one : more || one + 's'}`;
const say = t => { $('live').textContent = ''; setTimeout(() => { $('live').textContent = t; }, 60); };
const PAGE = 100, LEVELS = { light: 'A little', typical: 'Typical', heavy: 'Very' }, GROUPS = { cell: 'In the cells', row: 'In the rows', layout: 'Around the data' };
const DOC_TEXT = { invoice: ['Invoice', 'Line items, tax and a total'], purchase_order: ['Purchase order', "A buyer's order with items and terms"], intake_form: ['Intake form', 'A request with contact details'], sop: ['Procedure', 'Step-by-step work instructions'], contract: ['Contract', 'A services agreement, about four pages'], offer_letter: ['Offer letter', 'A job offer with pay and benefits'] };
const KEY = 'recordforge.web.v1', newSeed = () => 1 + Math.floor(Math.random() * 99999);

// ---- choices, kept on this device ---------------------------------------------------
const START = { mode: 'lists', list: 'crm', style: 'tracker', level: 'typical', rows: 120, format: 'xlsx', extra: 0, extraFormat: 'pdf', own: null, doc: 'invoice', many: 3, docFormat: 'pdf', seed: newSeed(), mark: true };
const O = { ...START };
const within = (v, low, high, or) => { const n = Math.floor(Number(v)); return Number.isFinite(n) && v !== '' && v !== null ? Math.min(high, Math.max(low, n)) : or; };
/* Take only choices this version still knows, so an old save always opens. */
function take(saved) {
  if (!saved || typeof saved !== 'object') return;
  const allowed = { mode: ['lists', 'docs'], list: DATA.cards.map(c => c.key), style: DATA.styles.map(s => s.key), level: Object.keys(DATA.levels), format: ['xlsx', 'csv'], extraFormat: ['pdf', 'docx'], docFormat: ['pdf', 'docx'], doc: Docs.TYPES };
  for (const k in allowed) if (allowed[k].includes(saved[k])) O[k] = saved[k];
  for (const [k, low, high] of [['rows', 1, 20000], ['extra', 0, 50], ['many', 1, 50], ['seed', 0, 4294967295]]) if (k in saved) O[k] = within(saved[k], low, high, O[k]);
  if (Array.isArray(saved.own)) O.own = saved.own.filter(k => DATA.problems.some(p => p.key === k)); if (typeof saved.mark === 'boolean') O.mark = saved.mark;
}
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(O)); } catch (e) { /* no storage */ } };

// ---- making -----------------------------------------------------------------------------
let made = null, view = 0, page = 0, shown = PAGE, marks = null;
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
const usual = () => DATA.styles.find(s => s.key === O.style).problems;
const card = () => DATA.cards.find(c => c.key === O.list);
function make() {
  view = O.mode === (made && made.mode) ? view : 0; page = 0; shown = PAGE; $('err').hidden = true;
  const stem = `${O.mode === 'lists' ? O.list : O.doc}_${O.seed}`, files = [], day = today();
  if (O.mode === 'lists') {
    const r = RF.make({ ...O, problems: O.own, today: day }), isSet = r.tables.length > 1, name = t => isSet ? `${stem}_${t.sheet.key}` : stem;
    const links = { company_id: { file: `${stem}_companies_clean.csv`, column: 'company_id' } };
    for (const t of r.tables) files.push(...Files.messySet(t, name(t), O.format, isSet && t.sheet.key === 'deals' ? links : undefined));
    const docs = card().has_documents && O.extra ? Docs.matching(r.crm, O.extra, r.rng) : [];
    docs.forEach((d, i) => { d.name = `${d.data.type}_${O.seed}_${i + 1}.${O.extraFormat}`; });
    if (docs.length) files.push({ name: `${stem}_document_index.csv`, kind: 'Which record each document belongs to', build: () => Docs.index(docs) }, ...docs.map(d => ({ name: d.name, folder: `${stem}_documents/`, kind: Docs.title(d.data.type), build: () => Docs.render(d.data, O.extraFormat) })));
    made = { mode: O.mode, stem, files, tables: r.tables, docs: docs.map(d => d.data) };
  } else {
    const rng = new PyRandom(O.seed), docs = Array.from({ length: O.many }, () => Docs.standAlone(O.doc, rng, RF.Day.iso(day)));
    docs.forEach((d, i) => files.push({ name: `${stem}_${i + 1}.${O.docFormat}`, kind: d.number, build: () => Docs.render(d, O.docFormat) }));
    made = { mode: O.mode, stem, files, tables: [], docs };
  }
  view = Math.min(view, made.tables.length + (made.docs.length ? 1 : 0) - 1); keep(); draw();
}

// ---- drawing -------------------------------------------------------------------------------
const pick = (name, key, title, text, on) => `<label class="pick"><input type="radio" name="${name}" value="${key}"${on ? ' checked' : ''}><b>${esc(title)}</b><span>${esc(text)}</span></label>`;
function drawChoices() {
  $('list').innerHTML = DATA.cards.map(c => `<option value="${c.key}">${esc(c.title)}</option>`).join('');
  $('styles').innerHTML = DATA.styles.map(s => pick('style', s.key, s.label, s.summary, s.key === O.style)).join('');
  $('levels').innerHTML = Object.keys(DATA.levels).map(k => `<label><input type="radio" name="level" value="${k}"${k === O.level ? ' checked' : ''}>${LEVELS[k] || k}</label>`).join('');
  $('docTypes').innerHTML = Docs.TYPES.map(k => pick('doc', k, ...DOC_TEXT[k], k === O.doc)).join('');
  $('problems').innerHTML = Object.keys(GROUPS).map(g => `<h2>${GROUPS[g]}</h2>${DATA.problems.filter(p => p.group === g).map(p => `<label class="check"><input type="checkbox" name="problem" value="${p.key}"><span>${esc(p.label)}<small>${esc(p.example)}</small></span></label>`).join('')}`).join('');
  for (const k of ['list', 'rows', 'format', 'extra', 'extraFormat', 'many', 'docFormat']) $(k).value = O[k];
  $('mark').checked = O.mark; if (O.extra) $('matching').open = true; if (O.own) $('own').open = true;
}
function draw() {
  const isLists = O.mode === 'lists', c = card(), n = made.files.length;
  $$('[data-mode]').forEach(b => b.setAttribute('aria-pressed', b.dataset.mode === O.mode)); $$('[data-for]').forEach(e => { e.hidden = e.dataset.for !== O.mode; });
  $('title').textContent = isLists ? 'Make a messy spreadsheet' : 'Make a sample document'; $('listText').textContent = c.text + '.'; $('matching').hidden = !c.has_documents; $('seed').value = O.seed;
  const on = O.own || usual(), skip = O.format === 'xlsx' ? DATA.csvOnly : DATA.excelOnly;
  $$('[name=problem]').forEach(i => { i.checked = on.includes(i.value) && !skip.includes(i.value); i.disabled = skip.includes(i.value); });
  $('ownNote').textContent = O.own ? 'Your own mix.' : 'Ticked now: the usual mix for the choice above.'; $('usual').hidden = !O.own;
  $('all').textContent = n === 1 ? `Download ${made.files[0].name.split('.').pop() === 'pdf' ? 'the PDF' : 'the file'}` : `Download all ${n} files`; $('one').hidden = n === 1;
  $('files').innerHTML = made.files.map((f, i) => `<button type="button" data-file="${i}"><span><b>${esc(f.name)}</b><span>${esc(f.kind)}</span></span><i>Save</i></button>`).join('');
  const tabs = [...made.tables.map(t => t.sheet.title), ...(made.docs.length && made.tables.length ? ['Documents'] : [])];
  $('tabs').hidden = tabs.length < 2; $('tabs').innerHTML = tabs.map((t, i) => `<button type="button" data-view="${i}" aria-pressed="${i === view}">${esc(t)}</button>`).join('');
  drawView();
}
function drawView() {
  const t = made.tables[view]; $('markBox').hidden = $('what').hidden = !t; $('grid').scrollTop = $('grid').scrollLeft = 0; shown = PAGE;
  if (t) { marks = findMarks(t); drawTable(t); } else drawPaper();
}
/* Which cells to mark, as "row:column" (row starts at 1, column -1 is the whole row). */
function findMarks(t) {
  const at = new Map(), spot = t.options.empty_column ? Math.floor(t.shown.length / 2) : Infinity;
  const put = (r, c, x) => { const k = `${r}:${c}`; at.has(k) ? at.get(k).push(x) : at.set(k, [x]); };
  const lines = Files.changeRows(t), raw = [...t.changes].sort((a, b) => a.row - b.row);
  raw.forEach((c, i) => {
    let j = c.column === null ? -1 : t.shown.findIndex(s => s.key === c.column || s.label === c.column && s.parts || (s.parts || []).includes(c.column)); if (j >= spot) j++;
    if (c.problem === 'empty_column') j = spot; if (c.problem === 'unlabeled_column') j = t.headers.length - 1; put(c.row, j, lines[i]);
  });
  return at;
}
const cellText = v => v instanceof RF.Money ? (O.format === 'csv' ? String(v) : v.comma) : v instanceof RF.Day && O.format !== 'csv' ? `${v.m}/${v.d}/${v.y}` : RF.plain(v);
function rowHtml(t, i) {
  const r = t.rows[i], n = i + 1, bad = (j, text) => marks.has(`${n}:${j}`) ? ` class="bad" role="button" tabindex="-1" aria-pressed="false" data-at="${n}:${j}" aria-label="${esc(`${text || 'Blank'}, row ${n}. What is wrong?`)}"` : '';
  const first = marks.has(`${n}:-1`) ? bad(-1, `Row ${n}`).replace('class="bad"', 'class="no bad"') : ' class="no"';
  return `<tr class="row-${r.kind}${t.highlighted.has(n) ? ' hl' : ''}"><td${first}>${n}</td>${r.values.map((v, j) => { const s = cellText(v), b = bad(j, s); return `<td${b || (typeof v === 'object' && v ? ' class="num"' : '')}>${esc(s)}</td>`; }).join('')}</tr>`;
}
function drawTable(t) {
  const bad = t.changes.length, records = t.rows.filter(r => r.kind === 'data').length;
  $('sum').textContent = `${many(bad, 'problem')} in ${many(records, 'record')}`;
  $('what').innerHTML = bad ? 'Pick a marked cell to see what is wrong with it.' : 'No problems in this one.';
  $('grid').className = `grid${O.mark ? ' marked' : ''}`;
  $('grid').innerHTML = `<table><caption class="sr">${esc(t.sheet.title)}, as it looks in the file</caption><tbody></tbody></table>`; addRows(t, 0);
}
function addRows(t, from) {
  const to = Math.min(shown, t.rows.length), rows = []; for (let i = from; i < to; i++) rows.push(rowHtml(t, i));
  $('grid').querySelector('tbody').insertAdjacentHTML('beforeend', rows.join('')); const old = $('more'); if (old) old.remove();
  if (to < t.rows.length) $('grid').insertAdjacentHTML('beforeend', `<button type="button" class="btn more" id="more">Show more rows (${num(t.rows.length - to)} left)</button>`);
  const first = $('grid').querySelector('.bad'); if (first && !$('grid').querySelector('.bad[tabindex="0"]')) first.tabIndex = 0;
}
function explain(cell) {
  $$('.bad[aria-pressed=true]').forEach(c => c.setAttribute('aria-pressed', 'false')); $$('.bad[tabindex="0"]').forEach(c => { c.tabIndex = -1; }); cell.setAttribute('aria-pressed', 'true'); cell.tabIndex = 0;
  const q = s => s === '' ? 'blank' : `<q>${esc(s)}</q>`;
  $('what').innerHTML = marks.get(cell.dataset.at).map(([row, col, problem, seen, fix]) => `<b>${esc(problem)}</b>, row ${row}${col.startsWith('(') ? '' : `, ${esc(col)}`}. ${col.startsWith('(') ? esc(/^(Not data|Leave|Same|Copy|Name|Waiting)/.test(fix) ? fix + '.' : fix) : `In the file: ${q(seen)}. Should be: ${q(fix)}`}`).join('<br>');
}
function drawPaper() {
  const d = made.docs[page], m = c => `$${c.comma}`, n = made.docs.length; $('sum').textContent = `${many(n, 'document')}`;
  const who = (label, p) => `<div><h3>${esc(label)}</h3><b>${esc(p.name)}</b><br>${[p.address1, p.address2, p.phone, p.email].map(esc).join('<br>')}</div>`;
  $('grid').className = 'grid'; $('grid').innerHTML = `${n > 1 ? `<div class="steps"><button type="button" class="btn" id="prev">Back</button><span>${page + 1} of ${n}</span><button type="button" class="btn" id="next">Next</button></div>` : ''}<article class="paper"><header><h2>${esc(Docs.title(d.type))}</h2><p>${esc(d.number)}<br>${esc(d.date)}${d.due ? `<br>Due: ${esc(d.due)}` : ''}</p></header><div class="who">${who(d.buyerLabel, d.buyer)}${who(d.vendorLabel, d.vendor)}</div>${d.items.length ? `<table><thead><tr><th scope="col">Description</th><th scope="col">Qty</th><th scope="col">Price</th><th scope="col">Total</th></tr></thead><tbody>${d.items.map(i => `<tr><td>${esc(i.description)}</td><td>${i.quantity}</td><td>${m(i.price)}</td><td>${m(new RF.Money(i.quantity * i.price.cents))}</td></tr>`).join('')}${Docs.totals(d.items).map(([l, v]) => `<tr><td>${l}</td><td></td><td></td><td>${m(v)}</td></tr>`).join('')}</tbody></table>` : ''}<div class="notes">${esc(d.notes)}</div><p class="fine">Fictional. For testing, demo and training use only.</p></article>`;
}

// ---- saving -----------------------------------------------------------------------------------
let vault = null; const inClaude = !!(window.claude && window.claude.use);
if (inClaude) window.claude.use('downloads').then(d => { vault = d; }).catch(() => {});
const fail = t => { $('err').textContent = t; $('err').hidden = false; };
async function save(name, data) {
  if (inClaude) {
    if (!vault) vault = await window.claude.use('downloads').catch(() => null);
    if (!vault) return fail('Files cannot be saved from this view. Open the page in a browser.');
    // Claude's own save box has no .yml, so that one goes in a zip.
    if (name.endsWith('.yml')) { data = await Files.zip([[name, data]]); name = name.replace(/yml$/, 'zip'); }
    try { await vault.save({ filename: name, data: new Blob([data]) }); say(`${name} saved.`); } catch (e) { if (e && e.code === 'declined') say('Not saved.'); else fail(e && e.code === 'rate_limited' ? 'A save is already open. Finish that one, then try again.' : 'That file could not be saved. Please try again.'); }
    return;
  }
  const u = URL.createObjectURL(new Blob([data], { type: 'application/octet-stream' })), a = document.createElement('a'); a.href = u; a.download = name; document.body.append(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(u), 30000); say(`${name} saved to your downloads.`);
}
async function busy(button, text, work) {
  const was = button.innerHTML; button.disabled = true; button.textContent = text; $('err').hidden = true; await new Promise(r => setTimeout(r, 30));
  try { await work(); } catch (e) { fail('That did not work. Try fewer rows.'); } button.disabled = false; button.innerHTML = was;
}
const saveAll = () => busy($('all'), 'Making files...', async () => {
  const m = made; if (m.files.length === 1) return save(m.files[0].name, await m.files[0].build());
  const out = []; for (const f of m.files) out.push([`${m.stem}/${f.folder || ''}${f.name}`, await f.build()]); await save(`${m.stem}.zip`, await Files.zip(out));
});

// ---- actions ------------------------------------------------------------------------------------
let wait = 0; const soon = () => { clearTimeout(wait); wait = setTimeout(make, 250); };
$('side').addEventListener('submit', e => { e.preventDefault(); clearTimeout(wait); make(); });
$('side').addEventListener('input', e => {
  const i = e.target, LIMITS = { rows: [1, 20000], extra: [0, 50], many: [1, 50], seed: [0, 4294967295] };
  if (LIMITS[i.id]) { if (i.value === '') return; O[i.id] = within(i.value, ...LIMITS[i.id], O[i.id]); return soon(); }
});
$('side').addEventListener('change', e => {
  const i = e.target;
  if (i.type === 'number') { i.value = O[i.id]; return; }
  if (i.name === 'problem') { O.own = $$('[name=problem]:checked').map(x => x.value); if (!O.own.length) say('No problems picked. The list is clean.'); }
  else if (i.name === 'style') { O.style = i.value; O.own = null; } else if (i.name) O[i.name] = i.value; else O[i.id] = i.value;
  make();
});
$('side').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.mode) { O.mode = b.dataset.mode; make(); } else if (b.id === 'fresh') { O.seed = newSeed(); make(); say('New data made.'); } else if (b.id === 'usual') { O.own = null; make(); $('own').querySelector('summary').focus(); }
  else if (b.dataset.file) { const f = made.files[+b.dataset.file]; busy(b, 'Saving...', async () => save(f.name, await f.build())); }
});
$('tabs').addEventListener('click', e => { const b = e.target.closest('[data-view]'); if (!b) return; view = +b.dataset.view; $$('[data-view]').forEach(x => x.setAttribute('aria-pressed', x === b)); drawView(); });
$('mark').addEventListener('change', e => { O.mark = e.target.checked; keep(); $('grid').classList.toggle('marked', O.mark); $('what').innerHTML = O.mark ? 'Pick a marked cell to see what is wrong with it.' : 'Marks are off. This is how the file looks.'; });
$('grid').addEventListener('click', e => {
  const b = e.target.closest('button, .bad'); if (!b) return;
  if (b.id === 'more') { const from = shown; shown += PAGE * 5; addRows(made.tables[view], from); } else if (b.id === 'prev' || b.id === 'next') { page = (page + (b.id === 'next' ? 1 : -1) + made.docs.length) % made.docs.length; const id = b.id; drawPaper(); $(id).focus({ preventScroll: true }); say(`Document ${page + 1} of ${made.docs.length}`); } else if (O.mark) explain(b);
});
$('grid').addEventListener('keydown', e => {
  const c = e.target.closest('.bad'); if (!c || !O.mark) return; if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); return explain(c); }
  const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key]; if (!step) return; e.preventDefault(); const all = $$('.bad', $('grid')), n = all[all.indexOf(c) + step]; if (n) { explain(n); n.focus(); }
});
$('all').onclick = saveAll;
$('jump').onclick = () => { const isDown = $('jump').dataset.down === '1', calm = matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth'; if (isDown) { scrollTo({ top: 0, behavior: calm }); $('main').focus({ preventScroll: true }); } else { $('data').scrollIntoView({ behavior: calm }); $('data').focus({ preventScroll: true }); } };
addEventListener('scroll', () => { const isDown = $('data').getBoundingClientRect().top < innerHeight / 2; $('jump').dataset.down = isDown ? '1' : ''; $('jump').textContent = isDown ? 'Change it' : 'See the file'; }, { passive: true });
if (window.ResizeObserver) { const dock = document.querySelector('.dock'); new ResizeObserver(() => document.documentElement.style.setProperty('--dockh', `${dock.offsetHeight}px`)).observe(dock); }

// ---- colors, shared with Mike's other pages ------------------------------------------
{
  const F = [['aqua', 'Aqua', '#6fd3ee', '#1aa3c7', '#0f86a8', '#fff', '#dff3fa', '#0a5f78'], ['tangerine', 'Tangerine', '#ffc27a', '#ff9a2e', '#e57d10', '#4a2400', '#ffefdc', '#8a4200'], ['grape', 'Grape', '#c3a4ea', '#8b5cc4', '#6d3fa8', '#fff', '#efe6fa', '#4d2a80'], ['lime', 'Lime', '#b5e58a', '#7cc242', '#5ea52a', '#1f3d0c', '#eaf7dc', '#2f6b0f'], ['strawberry', 'Strawberry', '#f7a0b3', '#e44a6c', '#c8304f', '#fff', '#fde6ec', '#8f1d36'], ['blueberry', 'Blueberry', '#94b8f5', '#3f7be0', '#2a5fc0', '#fff', '#e3ecfc', '#1d4590'], ['black', 'Black', '#5c5c66', '#2b2b31', '#111114', '#fff', '#ececef', '#18181b'], ['slate', 'Slate', '#a3b1bf', '#5f6f80', '#435160', '#fff', '#e8edf2', '#2f3b48'], ['matrix', 'Matrix', '#4dff88', '#00c853', '#00872f', '#001a08', '#0b2414', '#4dff88']];
  let t = {}; try { t = JSON.parse(localStorage.getItem('candy.theme.v1')) || {}; } catch (e) { /* no storage */ }
  const host = document.documentElement.dataset.theme; let fl = F.some(f => f[0] === t.flavor) ? t.flavor : 'aqua', chosen = ['light', 'dark'].includes(t.mode) ? t.mode : null; const mq = matchMedia('(prefers-color-scheme: dark)');
  const mode = () => fl === 'matrix' ? 'dark' : chosen || host || (mq.matches ? 'dark' : 'light');
  const paint = () => { const r = document.documentElement, f = F.find(x => x[0] === fl); r.dataset.theme = mode(); r.dataset.flavor = fl; ['--fa', '--fb', '--fc', '--fink', '--fsoft', '--fdeep'].forEach((k, i) => r.style.setProperty(k, f[i + 2])); $$('.dot').forEach(d => d.setAttribute('aria-pressed', d.dataset.f === fl)); $('lights').textContent = mode() === 'dark' ? 'Light mode' : 'Dark mode'; };
  $('palette').innerHTML = F.map(f => `<button type="button" class="dot" data-f="${f[0]}" aria-label="${f[1]}"><i style="background:linear-gradient(160deg,${f[2]},${f[3]})"></i></button>`).join('') + '<button type="button" class="btn quiet" id="lights"></button>';
  $('pal').onclick = () => { const p = $('palette'); p.hidden = !p.hidden; $('pal').setAttribute('aria-expanded', !p.hidden); };
  $('palette').onclick = e => { const b = e.target.closest('button'); if (!b) return; if (b.id === 'lights') chosen = mode() === 'dark' ? 'light' : 'dark'; else fl = b.dataset.f; try { localStorage.setItem('candy.theme.v1', JSON.stringify(chosen ? { flavor: fl, mode: chosen } : { flavor: fl })); } catch (x) { /* no storage */ } paint(); };
  mq.addEventListener('change', paint); paint();
}

// A new version of a Claude page reloads it. The choices come back, so the data does too.
const hot = window.claude && window.claude.hot;
if (hot && hot.snapshot) hot.snapshot(() => O);
const boot = d => { let saved = null; try { saved = JSON.parse(localStorage.getItem(KEY)); } catch (e) { /* no storage */ } take(saved); take(d); drawChoices(); make(); };
if (hot && hot.ready) hot.ready(boot); else boot();
}
