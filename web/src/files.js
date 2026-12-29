/* Writes the files: zip, Excel, CSV and the rules file. No libraries.
   Text always goes in as text, so long IDs and leading zeros are never changed. */
const Files = (() => {
  'use strict';
  const { plain, Day, Money } = RF, te = new TextEncoder();
  const NOTICE = 'FICTIONAL TEST DATA ONLY - generated for testing, demo, or training use.';
  const XML = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n';
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, '');

  // ---- zip --------------------------------------------------------------------------
  const CRC = new Uint32Array(256).map((_, i) => { let c = i; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
  const crc = b => { let c = 0xffffffff; for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 255] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; };
  async function squeeze(bytes) {
    try { const s = new Blob([bytes]).stream().pipeThrough(new CompressionStream('deflate-raw')); return new Uint8Array(await new Response(s).arrayBuffer()); } catch (e) { return null; } // older browsers: store it as it is
  }
  /* entries: [name, text or bytes]. */
  async function zip(entries) {
    const parts = [], dir = []; let off = 0;
    for (const [name, data] of entries) {
      const n = te.encode(name), raw = typeof data === 'string' ? te.encode(data) : data, small = raw.length > 200 ? await squeeze(raw) : null, isSmall = small && small.length < raw.length, body = isSmall ? small : raw, sum = crc(raw);
      const head = isEnd => {
        const len = isEnd ? 46 : 30, b = new Uint8Array(len + n.length), v = new DataView(b.buffer), k = isEnd ? 6 : 4;
        v.setUint32(0, isEnd ? 0x02014b50 : 0x04034b50, true); if (isEnd) v.setUint16(4, 20, true);
        v.setUint16(k, 20, true); v.setUint16(k + 2, 0x0800, true); v.setUint16(k + 4, isSmall ? 8 : 0, true); v.setUint16(k + 8, 0x21, true); v.setUint32(k + 10, sum, true); v.setUint32(k + 14, body.length, true); v.setUint32(k + 18, raw.length, true); v.setUint16(k + 22, n.length, true);
        if (isEnd) v.setUint32(42, off, true); b.set(n, len); return b;
      };
      const h = head(false); dir.push(head(true)); parts.push(h, body); off += h.length + body.length;
    }
    const size = dir.reduce((s, b) => s + b.length, 0), end = new Uint8Array(22), v = new DataView(end.buffer);
    v.setUint32(0, 0x06054b50, true); v.setUint16(8, entries.length, true); v.setUint16(10, entries.length, true); v.setUint32(12, size, true); v.setUint32(16, off, true);
    const out = new Uint8Array(off + size + 22); let p = 0; for (const b of [...parts, ...dir, end]) { out.set(b, p); p += b.length; } return out;
  }

  // ---- Excel --------------------------------------------------------------------------
  const colName = j => { let s = ''; for (j++; j > 0; j = Math.floor((j - 1) / 26)) s = String.fromCharCode(65 + (j - 1) % 26) + s; return s; };
  const FILLS = { head: 'FFD9EAD3', yellow: 'FFFFF2A8', section: 'FFD9E2EC' }, ERRORS = ['#NULL!', '#DIV/0!', '#VALUE!', '#REF!', '#NAME?', '#NUM!', '#N/A'];
  const NS = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main', REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', PKG = 'http://schemas.openxmlformats.org/package/2006/';
  const MIN_DAY = Day.of(1900, 3, 1).n - 61;
  /* sheets: [{name, rows: [{values, bold, size, fill}], widths, merges, filter, freeze, errors}] */
  async function xlsx(sheets) {
    const fonts = ['|11'], fills = ['', '-'], styles = ['0|0|0'], find = (list, x) => { const i = list.indexOf(x); return i < 0 ? list.push(x) - 1 : i; };
    const cell = (v, r, j, row, sheet) => {
      const fmt = v instanceof Money ? 4 : v instanceof Day ? 164 : 0;
      const s = find(styles, `${fmt}|${find(fonts, `${row.bold ? 'b' : ''}|${row.size || 11}`)}|${row.fill ? find(fills, FILLS[row.fill]) : 0}`), at = `r="${colName(j)}${r}"${s ? ` s="${s}"` : ''}`;
      if (v === '' || v === null || v === undefined) return s ? `<c ${at}/>` : '';
      if (v instanceof Money) return `<c ${at}><v>${v}</v></c>`;
      if (v instanceof Day) return `<c ${at}><v>${v.n - MIN_DAY}</v></c>`;
      if (typeof v === 'number') return `<c ${at}><v>${v}</v></c>`;
      if (sheet.errors && ERRORS.includes(v)) return `<c ${at} t="e"><v>${v}</v></c>`;
      return `<c ${at} t="inlineStr"><is><t xml:space="preserve">${esc(v).slice(0, 32767)}</t></is></c>`;
    };
    const bodies = sheets.map(s => {
      const across = Math.max(1, ...s.rows.slice(0, 50).map(r => r.values.length));
      const rows = s.rows.map((r, i) => `<row r="${i + 1}">${r.values.map((v, j) => cell(v, i + 1, j, r, s)).join('')}</row>`).join('');
      return `${XML}<worksheet xmlns="${NS}">${s.freeze ? '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>' : ''}${s.widths ? `<cols>${s.widths.map((w, j) => `<col min="${j + 1}" max="${j + 1}" width="${w}" customWidth="1"/>`).join('')}</cols>` : ''}<sheetData>${rows}</sheetData>${s.filter ? `<autoFilter ref="A1:${colName(across - 1)}${s.rows.length}"/>` : ''}${s.merges && s.merges.length ? `<mergeCells count="${s.merges.length}">${s.merges.map(n => `<mergeCell ref="A${n}:${colName(across - 1)}${n}"/>`).join('')}</mergeCells>` : ''}</worksheet>`;
    });
    const xf = s => { const [n, f, l] = s.split('|'); return `<xf numFmtId="${n}" fontId="${f}" fillId="${l}" borderId="0" xfId="0"${n !== '0' ? ' applyNumberFormat="1"' : ''}${f !== '0' ? ' applyFont="1"' : ''}${l !== '0' ? ' applyFill="1"' : ''}/>`; };
    const list = (tag, items) => `<${tag} count="${items.length}">${items.join('')}</${tag}>`, each = fn => sheets.map((s, i) => fn(s, i + 1)).join('');
    return zip([
      ['[Content_Types].xml', `${XML}<Types xmlns="${PKG}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>${each((s, n) => `<Override PartName="/xl/worksheets/sheet${n}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>`)}</Types>`],
      ['_rels/.rels', `${XML}<Relationships xmlns="${PKG}relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
      ['xl/workbook.xml', `${XML}<workbook xmlns="${NS}" xmlns:r="${REL}"><sheets>${each((s, n) => `<sheet name="${esc(s.name.slice(0, 31))}" sheetId="${n}" r:id="rId${n}"/>`)}</sheets>${sheets.some(s => s.filter) ? `<definedNames>${sheets.map((s, i) => s.filter ? `<definedName name="_xlnm._FilterDatabase" localSheetId="${i}" hidden="1">'${esc(s.name)}'!$A$1:$${colName(Math.max(1, s.rows[0].values.length) - 1)}$${s.rows.length}</definedName>` : '').join('')}</definedNames>` : ''}</workbook>`],
      ['xl/_rels/workbook.xml.rels', `${XML}<Relationships xmlns="${PKG}relationships">${each((s, n) => `<Relationship Id="rId${n}" Type="${REL}/worksheet" Target="worksheets/sheet${n}.xml"/>`)}<Relationship Id="rId${sheets.length + 1}" Type="${REL}/styles" Target="styles.xml"/></Relationships>`],
      ['xl/styles.xml', `${XML}<styleSheet xmlns="${NS}"><numFmts count="1"><numFmt numFmtId="164" formatCode="m/d/yyyy"/></numFmts>${list('fonts', fonts.map(f => { const [b, z] = f.split('|'); return `<font>${b ? '<b/>' : ''}<sz val="${z}"/><name val="Calibri"/></font>`; }))}${list('fills', fills.map(f => f.length > 1 ? `<fill><patternFill patternType="solid"><fgColor rgb="${f}"/></patternFill></fill>` : `<fill><patternFill patternType="${f ? 'gray125' : 'none'}"/></fill>`))}<borders count="1"><border><left/><right/><top/><bottom/><diagonal/></border></borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>${list('cellXfs', styles.map(xf))}<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>`],
      ...bodies.map((b, i) => [`xl/worksheets/sheet${i + 1}.xml`, b]),
    ]);
  }
  /* Fit columns to their usual text, so one long title can't stretch one. */
  const widths = rows => rows[0].values.map((_, j) => { const n = rows.slice(0, 200).map(r => plain(r.values[j]).length).filter(Boolean).sort((a, b) => a - b), usual = n.length ? n[Math.min(n.length - 1, Math.floor(n.length * .9))] : 0; return Math.min(Math.max(usual + 2, 9), 34); });
  const about = extra => ({ name: 'About this file', rows: [NOTICE, ...(extra ? [extra] : [])].map(t => ({ values: [t] })), widths: [90] });

  function messyXlsx(t) {
    const look = { header: { bold: 1, fill: 'head' }, header_repeat: { bold: 1, fill: 'head' }, title: { bold: 1 }, section: { bold: 1, fill: 'section' }, subtotal: { bold: 1 } };
    const rows = t.rows.map((r, i) => ({ values: r.values, ...look[r.kind], ...(r.kind === 'title' && i === 0 ? { size: 14 } : {}), ...(t.highlighted.has(i + 1) ? { fill: 'yellow' } : {}) }));
    const sheets = [{ name: t.sheet.title, rows, widths: widths(rows), merges: t.rows.flatMap((r, i) => r.kind === 'title' || r.kind === 'section' ? [i + 1] : []), errors: true }];
    if (t.options.extra_tabs) sheets.push({ name: 'OLD do not use', rows: t.rows.slice(t.headerRow - 1, t.headerRow + 12).map(r => ({ values: r.values })), errors: true }, { name: 'Sheet3', rows: [] });
    return xlsx([...sheets, about()]);
  }
  const tab = (name, head, rows) => { const all = [{ values: head, bold: 1, fill: 'head' }, ...rows.map(values => ({ values }))]; return { name, rows: all, widths: widths(all), filter: true, freeze: true }; };
  function columnLabels(t) {
    const out = Object.fromEntries(t.sheet.columns.map(c => [c.key, c.label]));
    if (t.options.joined_columns) for (const j of t.sheet.joins) { out[j.label] = j.label; for (const p of j.parts) out[p] = `${out[p]} (in ${j.label})`; }
    return out;
  }
  /* Every change in row order: [row, column, problem, in the file, should be]. */
  function changeRows(t) {
    const labels = columnLabels(t), name = Object.fromEntries(DATA.problems.map(p => [p.key, p.label]));
    return [...t.changes].sort((a, b) => a.row - b.row).map(c => [c.row, labels[c.column] || (c.row !== t.headerRow ? '(whole row)' : '(whole column)'), name[c.problem], plain(c.messy), plain(c.clean)]);
  }
  const cleanRows = s => s.rows.map(r => s.columns.map(c => plain(r[c.key])));
  function counts(t) { const n = {}; for (const c of t.changes) n[c.problem] = (n[c.problem] || 0) + 1; return DATA.problems.filter(p => n[p.key]).map(p => [p.label, p.example, n[p.key]]); }
  const answerKey = (t, messyName) => xlsx([
    tab('Summary', ['problem', 'what_it_looks_like', 'times'], counts(t)),
    tab('Every change', ['row', 'column', 'problem', 'in_the_file', 'should_be'], changeRows(t)),
    tab('Clean list', t.sheet.columns.map(c => c.key), cleanRows(t.sheet)),
    about(`Answer key for ${messyName}. Row numbers match that file.`),
  ]);

  // ---- CSV and rules ------------------------------------------------------------------------
  const csvText = (rows, sep = ',') => rows.map(r => r.map(v => { const s = plain(v); return s.includes(sep) || /["\r\n]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s; }).join(sep) + '\r\n').join('');
  const CP1252 = '\u20ac\u0081\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152\u008d\u017d\u008f\u0090\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u009d\u017e\u0178';
  /* Windows' old Western character set. What it can't hold becomes a question mark. */
  const oldBytes = (text, isStrict = true) => Uint8Array.from(text, ch => { const c = ch.codePointAt(0); if (c < 128 || (c >= 160 && c < 256)) return c; const i = CP1252.indexOf(ch); return i < 0 || (isStrict && c < 160) ? 63 : 128 + i; });
  const messyCsv = t => { const isOld = !!t.options.old_encoding, text = csvText(t.rows.map(r => r.values), isOld ? ';' : ','); return isOld ? oldBytes(text) : te.encode(text); };
  const cleanCsv = s => te.encode(csvText([s.columns.map(c => c.key), ...cleanRows(s)]));

  const TYPES = { date: 'date', money: 'decimal', email: 'email', phone: 'phone', number: 'integer' };
  function rules(sheet, lookups = {}) {
    const q = JSON.stringify, out = [`target: ${q(sheet.title)}`, `key: ${q(sheet.keyColumn)}`, 'fields:'];
    for (const c of sheet.columns) {
      out.push(`- name: ${q(c.key)}`);
      if (TYPES[c.role]) out.push(`  type: ${TYPES[c.role]}`);
      if (c.required) out.push('  required: true'); if (c.unique) out.push('  unique: true');
      if (c.role === 'id' || c.role === 'zip') { const n = new Set(sheet.rows.map(r => plain(r[c.key]).length)); if (n.size === 1) out.push(`  min_length: ${[...n][0]}`, `  max_length: ${[...n][0]}`); }
      if (lookups[c.key]) out.push('  lookup:', `    file: ${q(lookups[c.key].file)}`, `    column: ${q(lookups[c.key].column)}`);
      if (c.role === 'category') out.push('  allowed:', ...[...new Set([...Object.keys(c.variants || {}), ...sheet.rows.filter(r => r[c.key] !== null).map(r => plain(r[c.key]))])].sort((a, b) => a < b ? -1 : 1).map(v => `  - ${q(v)}`));
    }
    return te.encode([...out, 'settings:', '  extra_columns: warn', ''].join('\n'));
  }

  /* The files for one messy list, as [{name, kind, build}]. Built only when saved. */
  function messySet(t, stem, format, lookups) {
    const messy = `${stem}_messy.${format}`;
    return [
      { name: messy, kind: 'The messy list', build: () => format === 'xlsx' ? messyXlsx(t) : messyCsv(t) },
      { name: `${stem}_answer_key.xlsx`, kind: 'What is wrong, row by row', build: () => answerKey(t, messy) },
      { name: `${stem}_clean.csv`, kind: 'The same list, correct', build: () => cleanCsv(t.sheet) },
      { name: `${stem}_rules.yml`, kind: 'Rules a clean list has to meet', build: () => rules(t.sheet, lookups) },
    ];
  }
  return { zip, xlsx, esc, XML, messySet, changeRows, counts, csvText, oldBytes, te };
})();
