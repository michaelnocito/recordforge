/* Documents: the ones that match a customer list, and six stand-alone kinds.
   Written as PDF or Word. Every page says SAMPLE. */
const Docs = (() => {
  'use strict';
  const { Money, fake, plain, commas, rpartition, roundEven } = RF, D = DATA.documents;
  const FOOTER = 'FICTIONAL \u2014 For testing, demo, and training use only. Not a valid legal or financial document.';
  const sum = items => new Money(items.reduce((n, i) => n + i.quantity * i.price.cents, 0));
  const totals = items => { const sub = sum(items), tax = new Money(roundEven(sub.cents * 8 / 100)); return [['Subtotal', sub], ['Tax (8%)', tax], ['Total Due', new Money(sub.cents + tax.cents)]]; };
  const title = type => type.split('_').map(w => w[0].toUpperCase() + w.slice(1)).join(' ');
  const doc = o => ({ due: null, items: [], buyerLabel: 'Bill To', vendorLabel: 'From', ...o });

  // ---- matching documents ---------------------------------------------------------
  const SELLER = DATA.seller;
  const partyOf = (co, who) => ({ name: co.company_name, address1: co.street, address2: `${co.city}, ${co.state} ${co.zip}`, phone: who.phone, email: who.email });
  function lineItems(rng, amount, first) {
    const others = DATA.words.SERVICES.filter(s => s !== first), names = rng.sample(others, rng.int(1, 2)); let left = amount.cents; const items = [];
    for (const n of names) { const part = roundEven(amount.cents * rng.int(10, 30) / 100); items.push({ description: n, quantity: 1, price: new Money(part) }); left -= part; }
    return [{ description: first, quantity: 1, price: new Money(left) }, ...items];
  }
  function dealDoc(rng, kind, deal, co, who) {
    const isInvoice = kind === 'invoice', start = isInvoice ? deal.close_date : deal.opened_date, number = deal.deal_id.replace(/^D-/, '');
    const ending = isInvoice ? `Please pay within 30 days and put INV-${number} on your payment.` : `This quote is good for 45 days. Reply to ${SELLER.email} to accept it or ask for changes.`;
    return { ids: [who.contact_id, co.company_id, deal.deal_id], data: doc({ type: kind, number: `${isInvoice ? 'INV' : 'Q'}-${number}`, date: start.long, due: start.plus(isInvoice ? 30 : 45).long, buyer: partyOf(co, who), vendor: SELLER, items: lineItems(rng, deal.amount, rpartition(deal.deal_name, ' - ')[2]),
      notes: `Attention: ${who.first_name} ${who.last_name}, ${who.job_title}\nYour account manager: ${deal.owner}\nAccount number: ${co.company_id}\n\n${ending}`, buyerLabel: isInvoice ? 'Bill To' : 'Prepared For' }) };
  }
  const letter = (who, co) => ({ ids: [who.contact_id, co.company_id, ''], data: doc({ type: 'account_letter', number: `Account ${co.company_id}`, date: who.last_contact_date.long, buyer: partyOf(co, who), vendor: SELLER, buyerLabel: 'To',
    notes: `Dear ${who.first_name} ${who.last_name},\n\nThank you for your time. ${co.company_name} has been with us since ${who.created_date.y}, and we want to keep your details right.\n\nWe have you as ${who.job_title}, at ${who.phone} and ${who.email}. Our mail goes to ${co.street}, ${co.city}, ${co.state} ${co.zip}.\n\nIf any of that has changed, please call ${who.owner} at ${SELLER.phone}.\n\nSincerely,\n${who.owner}\n${SELLER.name}` }) });
  const form = (who, co) => ({ ids: [who.contact_id, co.company_id, ''], data: doc({ type: 'contact_form', number: `Form ${who.contact_id}`, date: who.created_date.long, buyer: partyOf(co, who), vendor: SELLER, buyerLabel: 'Filled In By', vendorLabel: 'Sent To',
    notes: 'CONTACT DETAILS\n\n' + [['First name', who.first_name], ['Last name', who.last_name], ['Job title', who.job_title], ['Email', who.email], ['Phone', who.phone], ['How did you hear about us?', who.lead_source], ['May we email you?', who.can_email], ['Company', co.company_name], ['Industry', co.industry], ['Website', co.website], ['Employees', co.employee_count]].map(([l, v]) => `${l}: ${plain(v)}`).join('\n') }) });
  function matching(crm, count, rng) {
    const companies = new Map(crm.companies.rows.map(c => [c.company_name, c])), contacts = new Map(crm.contacts.rows.map(c => [c.email, c]));
    const won = crm.deals.rows.filter(d => d.stage === 'Closed Won'), open = crm.deals.rows.filter(d => !d.stage.startsWith('Closed')), all = crm.contacts.rows, now = all.filter(c => c.lifecycle_stage === 'Customer'), customers = now.length ? now : all;
    const forDeal = (kind, pool) => () => { const d = rng.choice(pool); return dealDoc(rng, kind, d, companies.get(d.company_name), contacts.get(d.contact_email)); };
    const forContact = (make, pool) => () => { const c = rng.choice(pool); return make(c, companies.get(c.company_name)); };
    const makers = [...(won.length ? [forDeal('invoice', won)] : []), forContact(letter, customers), ...(open.length ? [forDeal('quote', open)] : []), forContact(form, all)];
    return Array.from({ length: count }, (_, i) => makers[i % makers.length]());
  }

  // ---- stand-alone documents: the text comes from the Python package -----------------
  const padded = day => `${day.month} ${String(day.d).padStart(2, '0')}, ${day.y}`;
  const dates = (rng, today) => { const a = today.plus(rng.int(-60, 0)); return [padded(a), padded(a.plus(rng.int(15, 45)))]; };
  function items(rng, kind, n) {
    const isGoods = kind === 'products';
    return rng.sample(isGoods ? DATA.fakes.PRODUCTS : DATA.fakes.SERVICES, n).map(description => ({ description, quantity: isGoods ? rng.int(1, 50) : rng.int(1, 5), price: new Money((isGoods ? rng.int(15, 500) : rng.int(500, 8000)) * 100) }));
  }
  const write = (type, values) => D[type].notes.map(p => { if (typeof p === 'string') return p; const v = values[p[0]]; if (v === undefined) throw new Error(`No value for ${p[0]}`); return p[1] === ',' ? commas(v) : v; }).join('');
  const base = (rng, today) => { const buyer = fake.party(rng), vendor = fake.party(rng), [doc_date, due_date] = dates(rng, today), v = { doc_date, due_date }; for (const [n, p] of [['buyer', buyer], ['vendor', vendor]]) for (const k in p) v[`${n}.${k}`] = p[k]; return { buyer, vendor, v }; };
  const lines = (list, fn) => list.map(fn).join('\n');
  const BUILD = {
    invoice(rng, b) { const list = items(rng, 'services', rng.int(2, 4)); b.v.payment_method = rng.choice(D.invoice.payment_methods).replace('{vendor}', b.vendor.name); b.v.payment_note = rng.choice(D.invoice.payment_terms_notes); b.v.inv_num = `INV-${rng.int(100000, 999999)}`; return { number: b.v.inv_num, due: b.v.due_date, items: list }; },
    purchase_order(rng, b) { const list = items(rng, 'products', rng.int(3, 6)); b.v.shipping_terms = rng.choice(D.purchase_order.shipping_terms); b.v.po_num = `PO-${rng.int(100000, 999999)}`; b.v._PO_CONDITIONS = D.purchase_order.po_conditions; return { number: b.v.po_num, due: b.v.due_date, items: list }; },
    intake_form(rng, b) {
      const d = D.intake_form, v = b.v; v.contact = fake.person(rng); v.alt_contact = fake.person(rng); [v.service_name, v.service_desc, v.service_context] = rng.choice(d.services); v.industry = rng.choice(d.industries);
      v.emp_count = rng.choice(['1\u201350', '51\u2013200', '201\u2013500', '501\u20131,000', '1,001\u20135,000', '5,000+']); v.timeline = rng.choice(d.timelines); v.budget = rng.choice(d.budgets); v.pain_point = rng.choice(d.pain_points);
      v.priorities_text = rng.choice(d.priorities).map((p, i) => `${i + 1}. ${p}`).join('\n  ');
      v.how_heard = rng.choice(['Referral from a current client', 'LinkedIn / professional network', 'Industry conference or event', 'Online search', 'Industry association membership', 'Published case study or white paper']);
      v.record_id = Array.from({ length: 8 }, () => '0123456789ABCDEF'[rng.below(16)]).join(''); return { number: `INT-${v.record_id}` };
    },
    sop(rng, b) {
      const v = b.v, p = rng.choice(D.sop.procedures); v.owner = fake.person(rng); v.approver = fake.person(rng); v.dept = rng.choice(D.sop.departments); v.sop_num = `SOP-${rng.int(100, 999)}-${rng.int(10, 99)}`; v.version = `1.${rng.int(0, 3)}`; v.review_freq = rng.choice(['Annually', 'Every 18 months', 'Every 24 months']);
      Object.assign(v, { "proc['title'].upper()": p.title.toUpperCase(), "proc['purpose']": p.purpose, "proc['scope']": p.scope, 'review_freq.lower()': v.review_freq.toLowerCase(), definitions_block: lines(p.definitions, x => `  ${x[0]}: ${x[1]}`), roles_block: lines(p.roles, x => `  ${x[0]}: ${x[1]}`), steps_block: p.steps.map((x, i) => `  Step ${i + 1}: ${x[0]}\n  ${x[1]}`).join('\n\n'), qc_block: lines(p.qc, x => `  \u2713 ${x}`), refs_block: lines(p.references, x => `  - ${x}`) });
      return { number: v.sop_num };
    },
    contract(rng, b) {
      const d = D.contract, v = b.v; v.flat_fee = rng.int(5, 50) * 1000; v.scope = rng.choice(d.scopes); v.state = rng.choice(d.states); v.buyer_corp = rng.choice(d.corp_types); v.vendor_corp = rng.choice(d.corp_types); v.payment_sched = rng.choice(d.payment_schedules); v.notice_days = rng.choice([15, 30, 45]); v.cure_days = rng.choice([10, 15, 30]);
      return { number: `AGR-${rng.int(2024, 2026)}-${rng.int(10000, 99999)}`, due: v.due_date };
    },
    offer_letter(rng, b) {
      const d = D.offer_letter, v = b.v; v.start_date = v.due_date; v.candidate = fake.person(rng); [v.position, v.department, v.manager_title] = rng.choice(d.positions); v.manager = fake.person(rng); v.salary = rng.int(55, 145) * 1000; const pct = rng.choice([0, 5, 8, 10, 12, 15]), good = rng.choice(d.benefit_packages); v.accept_days = rng.choice([5, 7, 10]);
      v.bonus_line = pct ? `\nAnnual Performance Bonus: Target ${pct}% of base salary ($${commas(Math.floor(v.salary * pct / 100))}), paid annually based on individual and company performance.` : '';
      v['candidate.split()[0]'] = v.candidate.split(' ')[0]; v['salary // 26'] = Math.floor(v.salary / 26); for (const k in good) v[`benefits['${k}']`] = good[k];
      return { number: `OFR-${rng.int(100000, 999999)}` };
    },
  };
  function standAlone(type, rng, today) { const b = base(rng, today), rest = BUILD[type](rng, b); return doc({ type, date: b.v.doc_date, buyer: b.buyer, vendor: b.vendor, ...rest, notes: write(type, b.v) }); }

  // ---- PDF ---------------------------------------------------------------------------------
  const PW = 612, PH = 792, SIDE = 54, WIDE = PW - SIDE * 2;
  const pdfText = s => String.fromCharCode(...Files.oldBytes(String(s).replaceAll('\u2713', '\u2022'), false));
  const measure = (s, size, isBold) => { const w = isBold ? DATA.helveticaBold : DATA.helvetica; let n = 0; for (const c of pdfText(s)) n += w[c.charCodeAt(0) - 32] || 0; return n * size / 1000; };
  function wrap(text, size, isBold, width) {
    const out = []; let line = '';
    for (const word of String(text).split(/\s+/).filter(Boolean)) { const next = line ? `${line} ${word}` : word; if (line && measure(next, size, isBold) > width) { out.push(line); line = word; } else line = next; }
    return [...out, line];
  }
  function pdf(d) {
    const pages = []; let ops, y; const f = n => +n.toFixed(2);
    const put = (x, at, s, size = 9, isBold = false, gray = 0) => ops.push(`BT /${isBold ? 'B' : 'R'} ${size} Tf ${gray} g ${f(x)} ${f(at)} Td (${pdfText(s).replace(/[\\()]/g, '\\$&')}) Tj ET`);
    const right = (x, at, s, size, isBold, gray) => put(x - measure(s, size, isBold), at, s, size, isBold, gray);
    const rule = (x1, x2, at, w = .5, gray = .83) => ops.push(`${w} w ${gray} G ${f(x1)} ${f(at)} m ${f(x2)} ${f(at)} l S`);
    const box = (x, at, w, h, gray) => ops.push(`${gray} g ${f(x)} ${f(at)} ${f(w)} ${f(h)} re f`);
    const page = () => {
      ops = []; pages.push(ops); y = PH - SIDE;
      const half = measure('SAMPLE', 72, true) / 2, k = Math.SQRT1_2; ops.push(`q /W gs 1 0 0 rg BT /B 72 Tf ${f(k)} ${f(k)} ${f(-k)} ${f(k)} ${f(PW / 2 - half * k)} ${f(PH / 2 - half * k)} Tm (SAMPLE) Tj ET Q`);
      put((PW - measure(FOOTER, 7)) / 2, 32.4, FOOTER, 7, false, .45);
    };
    const room = h => { if (y - h < 72) page(); };
    page(); y -= 18; put(SIDE, y, title(d.type), 18, true); right(PW - SIDE, y + 11, d.number, 9, false, .4); right(PW - SIDE, y - 1, d.due ? `${d.date}  \u00b7  Due: ${d.due}` : d.date, 9, false, .4); y -= 12; rule(SIDE, PW - SIDE, y); y -= 18;
    const top = y; [[d.buyerLabel, d.buyer, SIDE], [d.vendorLabel, d.vendor, SIDE + WIDE / 2]].forEach(([label, p, x]) => {
      let at = top; put(x, at, label.toUpperCase(), 7, true, .4); at -= 13; for (const l of wrap(p.name, 9, true, WIDE / 2 - 20)) { put(x, at, l, 9, true); at -= 13; }
      for (const l of [p.address1, p.address2, p.phone, p.email]) { put(x, at, l); at -= 13; } y = Math.min(y, at);
    }); y -= 14;
    if (d.items.length) {
      const cols = [270, 43, 90, 79], left = SIDE + (WIDE - 482) / 2, ends = cols.map((_, i) => left + cols.slice(0, i + 1).reduce((a, b) => a + b, 0)), h = 20;
      const row = (cells, isBold, gray) => { room(h); if (gray) box(left, y - h, 482, h, gray); put(left + 6, y - 13, cells[0], 9, isBold); cells.slice(1).forEach((c, i) => right(ends[i + 1] - 6, y - 13, c, 9, isBold)); y -= h; };
      const grid = () => { rule(left, ends[3], y, .25, .8); [left, ...ends].forEach(x => ops.push(`.25 w .8 G ${f(x)} ${f(y)} m ${f(x)} ${f(y + h)} l S`)); };
      row(['Description', 'Qty', 'Unit Price', 'Total'], true, .88); grid();
      d.items.forEach((it, i) => { row([it.description, String(it.quantity), `$${it.price.comma}`, `$${new Money(it.quantity * it.price.cents).comma}`], false, i % 2 ? .957 : 0); grid(); });
      totals(d.items).forEach(([l, v], i) => row(['', '', l, `$${v.comma}`], i === 2)); y -= 16;
    }
    for (const para of d.notes.split('\n')) for (const l of wrap(para, 9, false, WIDE)) { room(13); y -= 13; if (l) put(SIDE, y, l); }
    const objs = [`<</Type/Catalog/Pages 2 0 R/Lang(en-US)>>`, `<</Type/Pages/Count ${pages.length}/Kids[${pages.map((_, i) => `${6 + i * 2} 0 R`).join(' ')}]>>`, ...['Helvetica', 'Helvetica-Bold'].map(n => `<</Type/Font/Subtype/Type1/BaseFont/${n}/Encoding/WinAnsiEncoding>>`), `<</Title(${pdfText(`${title(d.type)} ${d.number}`).replace(/[\\()]/g, '\\$&')})/Producer(RecordForge)/Subject(Fictional test document)>>`];
    for (const [i, p] of pages.entries()) { const s = p.join('\n'); objs.push(`<</Type/Page/Parent 2 0 R/MediaBox[0 0 ${PW} ${PH}]/Resources<</Font<</R 3 0 R/B 4 0 R>>/ExtGState<</W<</ca .15>>>>>>/Contents ${7 + i * 2} 0 R>>`, `<</Length ${s.length}>>stream\n${s}\nendstream`); }
    let out = '%PDF-1.4\n%\u00e2\u00e3\u00cf\u00d3\n'; const at = objs.map((o, i) => { const n = out.length; out += `${i + 1} 0 obj\n${o}\nendobj\n`; return n; }), start = out.length;
    out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n${at.map(n => `${String(n).padStart(10, '0')} 00000 n \n`).join('')}trailer\n<</Size ${objs.length + 1}/Root 1 0 R/Info 5 0 R>>\nstartxref\n${start}\n%%EOF\n`;
    return Uint8Array.from(out, c => c.charCodeAt(0));
  }

  // ---- Word -----------------------------------------------------------------------------------
  const WNS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"', { esc, XML } = Files;
  const run = (t, { size = 10, bold, color, italic } = {}) => `<w:r><w:rPr><w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:cs="Calibri"/>${bold ? '<w:b/>' : ''}${italic ? '<w:i/>' : ''}${color ? `<w:color w:val="${color}"/>` : ''}<w:sz w:val="${size * 2}"/></w:rPr><w:t xml:space="preserve">${esc(t)}</w:t></w:r>`;
  const para = (runs = '', { align, after = 80 } = {}) => `<w:p><w:pPr><w:spacing w:after="${after}"/>${align ? `<w:jc w:val="${align}"/>` : ''}</w:pPr>${runs}</w:p>`;
  const grid = (cols, rows, border) => `<w:tbl><w:tblPr><w:tblW w:w="${cols.reduce((a, b) => a + b, 0)}" w:type="dxa"/>${border ? `<w:tblBorders>${['top', 'left', 'bottom', 'right', 'insideH', 'insideV'].map(s => `<w:${s} w:val="single" w:sz="4" w:space="0" w:color="BFBFBF"/>`).join('')}</w:tblBorders>` : ''}<w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>${cols.map(c => `<w:gridCol w:w="${c}"/>`).join('')}</w:tblGrid>${rows.map(r => `<w:tr>${r.map((c, i) => `<w:tc><w:tcPr><w:tcW w:w="${cols[i]}" w:type="dxa"/></w:tcPr>${c}</w:tc>`).join('')}</w:tr>`).join('')}</w:tbl>`;
  function docx(d) {
    const party = (label, p) => para(run(label.toUpperCase(), { size: 7, bold: 1, color: '666666' }), { after: 20 }) + para(run(p.name, { bold: 1 }), { after: 0 }) + [p.address1, p.address2, p.phone, p.email].map(t => para(run(t, { size: 9 }), { after: 0 })).join('');
    const line = (cells, bold) => cells.map((c, i) => para(run(c, { size: 9, bold }), { after: 20, align: i ? 'right' : '' }));
    const table = d.items.length ? grid([4860, 900, 1800, 1800], [line(['Description', 'Qty', 'Unit Price', 'Total'], 1), ...d.items.map(i => line([i.description, String(i.quantity), `$${i.price.comma}`, `$${new Money(i.quantity * i.price.cents).comma}`])), ...totals(d.items).map(([l, v], i) => line(['', '', l, `$${v.comma}`], i === 2))], true) + para() : '';
    const body = para(run(title(d.type), { size: 18, bold: 1 }), { after: 40 }) + para(run([d.number, d.date, ...(d.due ? [`Due: ${d.due}`] : [])].join('   \u00b7   '), { size: 9, color: '666666' }), { after: 200 }) + grid([4680, 4680], [[party(d.buyerLabel, d.buyer), party(d.vendorLabel, d.vendor)]]) + para() + table + d.notes.split('\n').map(t => para(t ? run(t) : '', { after: 40 })).join('') + para(run(FOOTER, { size: 7, italic: 1, color: '666666' }));
    const REL = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships', PKG = 'http://schemas.openxmlformats.org/package/2006/', T = 'application/vnd.openxmlformats-officedocument.wordprocessingml.';
    return Files.zip([
      ['[Content_Types].xml', `${XML}<Types xmlns="${PKG}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="${T}document.main+xml"/><Override PartName="/word/header1.xml" ContentType="${T}header+xml"/></Types>`],
      ['_rels/.rels', `${XML}<Relationships xmlns="${PKG}relationships"><Relationship Id="rId1" Type="${REL}/officeDocument" Target="word/document.xml"/></Relationships>`],
      ['word/_rels/document.xml.rels', `${XML}<Relationships xmlns="${PKG}relationships"><Relationship Id="rId1" Type="${REL}/header" Target="header1.xml"/></Relationships>`],
      ['word/header1.xml', `${XML}<w:hdr ${WNS}>${para(run('SAMPLE', { size: 36, color: 'CCCCCC' }), { align: 'center' })}</w:hdr>`],
      ['word/document.xml', `${XML}<w:document ${WNS} xmlns:r="${REL}"><w:body>${body}<w:sectPr><w:headerReference w:type="default" r:id="rId1"/><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1080" w:left="1440" w:header="500" w:footer="500" w:gutter="0"/></w:sectPr></w:body></w:document>`],
    ]);
  }
  const render = (d, format) => format === 'docx' ? docx(d) : pdf(d);
  /* The list that ties each matching document to its records. */
  const index = made => Files.te.encode(Files.csvText([['file', 'document_type', 'contact_id', 'company_id', 'deal_id', 'amount_before_tax'], ...made.map(m => [m.name, m.data.type, ...m.ids, m.data.items.length ? sum(m.data.items) : ''])]));
  return { matching, standAlone, render, index, title, totals, TYPES: Object.keys(BUILD) };
})();
