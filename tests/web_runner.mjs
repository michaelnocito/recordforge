// Runs the browser engine in Node for tests/test_web_parity.py.
// usage: node web_runner.mjs request.json  ->  JSON on stdout
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const src = join(dirname(fileURLToPath(import.meta.url)), '..', 'web', 'src');
const { data, jobs } = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const code = ['rng.js', 'engine.js', 'files.js', 'documents.js'].map(n => readFileSync(join(src, n), 'utf8')).join('\n');
const { RF, Files, Docs, PyRandom } = new Function('DATA', code + '\nreturn { RF, Files, Docs, PyRandom };')(data);
const text = v => v === null ? null : String(v);

const out = [];
for (const job of jobs) {
  if (job.document) {
    const d = Docs.standAlone(job.document, new PyRandom(job.seed), RF.Day.iso(job.today));
    if (job.dir) for (const f of ['pdf', 'docx']) writeFileSync(join(job.dir, `${job.document}.${f}`), await Docs.render(d, f));
    out.push({ ...d, items: d.items.map(i => [i.description, i.quantity, text(i.price)]), totals: d.items.length ? Docs.totals(d.items).map(t => text(t[1])) : [] });
    continue;
  }
  const made = RF.make(job), r = { tables: [], documents: [] };
  for (const t of made.tables) {
    const stem = `t_${t.sheet.key}`, links = job.list === 'crm' && t.sheet.key === 'deals' ? { company_id: { file: 't_companies_clean.csv', column: 'company_id' } } : undefined;
    for (const f of Files.messySet(t, stem, job.format, links)) if (job.dir) writeFileSync(join(job.dir, f.name), await f.build());
    r.tables.push({ headers: t.headers, headerRow: t.headerRow, kinds: t.rows.map(x => x.kind), rows: t.rows.map(x => x.values.map(text)), highlighted: [...t.highlighted],
      changes: t.changes.map(c => [c.problem, c.column, RF.plain(c.messy), RF.plain(c.clean), c.row]) });
  }
  if (job.documents) r.documents = Docs.matching(made.crm, job.documents, made.rng).map(m => ({ ids: m.ids, ...m.data, items: m.data.items.map(i => [i.description, i.quantity, text(i.price)]) }));
  out.push(r);
}
process.stdout.write(JSON.stringify(out));
