// Scaffold a project (docs) and a shot (code + renders dir) from templates.
// Usage: node tools/new-shot.mjs <project> <shot>
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';

const [project, shot] = process.argv.slice(2);
const SLUG = /^[a-z0-9][a-z0-9-]*$/;
if (!project || !shot || !SLUG.test(project) || !SLUG.test(shot)) {
  console.error('usage: new-shot.mjs <project> <shot>   (lowercase, digits, dashes)');
  process.exit(2);
}

const fill = dir => {
  for (const f of readdirSync(dir)) {
    const p = join(dir, f);
    const text = readFileSync(p, 'utf8');
    writeFileSync(p, text.replaceAll('{{PROJECT}}', project).replaceAll('{{SHOT}}', shot));
  }
};

const docs = join('projects', project);
if (!existsSync(docs)) {
  cpSync(join('projects', '_template'), docs, { recursive: true });
  fill(docs);
  console.log(`created ${docs}/ (${readdirSync(docs).join(', ')})`);
}

const code = join('threejs', project, shot);
if (existsSync(code)) { console.error(`${code} already exists`); process.exit(1); }
cpSync(join('threejs', '_template'), code, { recursive: true });
fill(code);
mkdirSync(join('renders', project, shot), { recursive: true });
console.log(`created ${code}/ and renders/${project}/${shot}/`);
console.log(`preview: npm run dev  →  http://localhost:5173/${project}/${shot}/`);
