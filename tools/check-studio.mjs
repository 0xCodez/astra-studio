// Node only. No downloads, writes, render jobs or model calls.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, statSync } from 'node:fs';
import { dirname, join, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';
import { catalogue, selectChapters } from './study.mjs';
import { ffmpeg, probe } from './lib/media.mjs';

const root = fileURLToPath(new URL('../', import.meta.url));
const file = name => join(root, name);
const read = name => readFileSync(file(name), 'utf8').replaceAll('\r\n', '\n');
const atlas = 'studio/atlas/';
const from = name => atlas + name;
const { chapters } = JSON.parse(read(from('index.json')));
const options = process.argv.slice(2);
const textOnly = options.includes('--text');
const decode = options.includes('--media');

function rig(name, b) {
  const expected = name.endsWith('/atlas.glb') ? [18,268260] : [1,99806];
  assert.equal(b.toString('ascii',0,4), 'glTF', name);
  assert.equal(b.readUInt32LE(4), 2, name);
  assert.equal(b.readUInt32LE(8), b.length, name);
  const end = 20 + b.readUInt32LE(12);
  assert.equal(b.toString('ascii',16,20), 'JSON', name);
  const data = JSON.parse(b.toString('utf8',20,end));
  assert.equal(data.buffers.length, 1);
  assert(!data.buffers[0].uri && !data.images && !data.animations, name);
  assert.equal(b.readUInt32LE(end)+end+8, b.length);
  assert.equal(b.toString('ascii',end+4,end+8), 'BIN\0');
  assert.equal(data.nodes.filter(n=>n.mesh !== undefined).length, expected[0], name);
  const parts = data.meshes.flatMap(m => m.primitives);
  let count = 0;
  for (const primitive of parts) {
    const p = data.accessors[primitive.attributes.POSITION];
    assert.equal(primitive.mode ?? 4, 4, name);
    assert.equal(p.type, 'VEC3');
    assert([...p.min,...p.max].every(Number.isFinite), name);
    const n = data.accessors[primitive.indices].count;
    assert.equal(n % 3, 0);
    count += n/3;
  }
  assert.equal(count, expected[1], name);
  if (expected[0] === 1) {
    const paint = data.accessors[parts[0].attributes.COLOR_0];
    assert(paint?.normalized && paint.count === data.accessors[parts[0].attributes.POSITION].count,
      'Missing skiff vertex colours');
  }
  console.log('  ' + name + '  ·  ' + count + ' triangles');
}

function checkMovie(relative) {
  const path = file(from(relative));
  const { streams } = probe(path);
  const video = streams.find(s=>s.codec_type==='video');
  const audio = streams.find(s=>s.codec_type==='audio');
  assert.deepEqual([video?.codec_name,video?.width,video?.height,video?.r_frame_rate,Number(video?.nb_frames),
    Number(video?.duration), audio?.codec_name, audio?.channels, Number(audio?.sample_rate), Number(audio?.duration)],
    ['h264',960,540,'24/1',72,3,'aac',2,48000,3],relative);
  ffmpeg(['-nostdin','-xerror','-i',path,'-map','0:v:0','-map','0:a:0','-f','null','-']);
  console.log('  ' + relative + '  ·  decoded 72 frames + stereo');
}

function checkAssets() {
  const names = [...new Set(chapters.flatMap(c=>c.assets))].sort();
  assert.deepEqual(['jpg','mp4','glb'].map(s=>names.filter(n=>n.endsWith('.'+s)).length), [34,3,2]);
  const ledger = new Map();
  for (const row of read(from('SHA256SUMS')).trim().split('\n')) {
    const m = row.match(/^([a-f0-9]{64})  ([a-zA-Z0-9_./-]+)$/);
    assert(m && !ledger.has(m[2]), 'Bad or repeated media checksum');
    ledger.set(m[2],m[1]);
  }
  assert.deepEqual([...ledger.keys()].sort(), [...names,'Astra-Field-Guide.pdf','compare.html'].sort());
  if (textOnly) return;
  for (const [name,hash] of ledger) {
    let b = readFileSync(file(from(name)));
    if (name.endsWith('.html')) b = Buffer.from(b.toString().replaceAll('\r\n','\n'));
    assert.equal(createHash('sha256').update(b).digest('hex'),hash,name + ' has changed');
    if (name.endsWith('.jpg')) {
      assert.equal(b.readUInt16BE(0),0xffd8,name);
      assert.equal(b.readUInt16BE(b.length-2),0xffd9,name);
    }
    if (name.endsWith('.glb')) rig(name,b);
    if (name.endsWith('.mp4')) {
      assert.equal(b.toString('ascii',4,8),'ftyp',name);
      if (decode) checkMovie(name);
    }
    if (name.endsWith('.pdf')) assert.equal(b.toString('ascii',0,5),'%PDF-',name);
    if (name.endsWith('.html')) assert.equal(b.toString().match(/data:image\/jpeg;base64,/g)?.length,14);
  }
}

function checkStudies() {
  assert.equal(chapters.length, 15);
  assert.equal(new Set(chapters.map(c=>c.id)).size, chapters.length);
  assert.equal(read(from('README.md')), catalogue(), 'Regenerate the shot library with tools/study.mjs --catalogue');
  for (const c of chapters) {
    for (const field of ['title','ru','compare','observe','build','reject','search']) assert(c[field]?.trim(),c.id);
    assert(c.assets[0]?.startsWith('frames/') && c.references.length && c.terms.length, c.id);
    for (const path of c.assets) assert(/^(frames\/[\w-]+\.jpg|clips\/[\w-]+\.mp4|models\/[\w-]+\.glb)$/.test(path), path);
    for (const r of c.references) assert(r.label && new URL(r.url).protocol==='https:',c.id);
    for (const code of c.code) {
      assert(/^lab\/\w+\.py$/.test(code.file));
      assert(read(from(code.file)).includes('def ' + code.function + '('),c.id);
    }
  }
  const cases = [
    ['wooden boat and paddle', ['skiff','stroke']],
    ['примеры материалов и деталей, вода, поля, горы', ['surf','field','ice']],
    ['парус над облаками', ['sail']], ['ткань костюма и походка', ['wardrobe']],
    ['корабль и его двигатели', ['hull','thrust']], ['city perspective',['scale']],
    ['canyon erosion',['canyon']], ['worn enamel and metal', ['paint']],
    ['volcanic lava flow',['lava']], ['tropical lagoon',['lagoon']], ['heavy industrial carrier',['carrier']],
  ];
  for (const [brief, ids] of cases) {
    const found = selectChapters(brief).map(c=>c.id);
    assert(ids.every(id=>found.includes(id)), brief + ' → ' + found);
  }
  assert.deepEqual(selectChapters('zzzzz'), []);
}

function checkSetup() {
  const docs = ['README.md','AGENTS.md','CLAUDE.md','START-HERE.md','START-HERE.ru.md',
    'studio/research.md','studio/review.md','studio/review-template.md','studio/astra-task.md',
    ...['README.md','CREDITS.md','SOURCING.md','lab/README.md'].map(from)];
  const roles = {
    'claude-opus-5-6':['physics-researcher','character-researcher','blender-artist','pipeline-engineer','unreal-engineer'],
    'claude-fable-5-2':['director','reviewer'],
    inherit:['reference-scout','form-reviewer','world-reviewer','motion-reviewer'],
  };
  for (const [model,names] of Object.entries(roles)) {
    for (const name of names) {
      const path = '.claude/agents/' + name + '.md';
      docs.push(path);
      const front = read(path).split('\n---\n')[0].split('\n');
      assert(front.includes('name: ' + name) && front.includes('model: ' + model),path);
    }
  }
  for (const role of ['astra-modeler',...roles.inherit]) {
    const s = read('.codex/agents/' + role + '.toml');
    assert(s.includes('name = "' + role.replaceAll('-','_') + '"'), role);
    if (role==='astra-modeler') assert(s.includes('model = "gpt-6.3-astra"'));
  }
  for (const skill of ['first-cut','produce-shot','astra-detail']) {
    const path = '.claude/skills/' + skill + '/SKILL.md';
    docs.push(path);
    assert(read(path).startsWith('---\nname: '+skill+'\n'),skill);
  }
  for (const name of ['BRIEF','STORYBOARD','DECISIONS','CREDITS','REFERENCES','PROMPTS']) {
    docs.push('projects/_template/'+name+'.md');
  }
  for (const script of Object.values(JSON.parse(read('package.json')).scripts)) {
    const path = /^node (\S+)/.exec(script)?.[1];
    if (path) assert(statSync(file(path)).isFile(),path);
  }
  for (const doc of docs) {
    const content = read(doc);
    for (const match of content.matchAll(/\]\((?!https?:|#)([^\s?#)]+)(?:[?#][^)]*)?\)/g)) {
      const path = resolve(dirname(file(doc)), decodeURIComponent(match[1]));
      assert(path.startsWith(resolve(root)+sep),doc);
      if (textOnly && /\.(jpg|mp4|glb|pdf|gif|html)$/.test(path)) continue;
      assert(statSync(path,{throwIfNoEntry:false}),doc+' → '+match[1]);
    }
  }
}

try {
  assert(!options.some(x=>!['--text','--media'].includes(x)) && !(decode && textOnly),
    'Use node tools/check-studio.mjs [--text | --media]');
  checkStudies();
  checkSetup();
  checkAssets();
  console.log('OK · 15 studies · bilingual search · roles · templates · local links · ' +
    (textOnly ? 'source only (no media checks)' : '41 verified media files'));
} catch (e) {
  console.error('Studio check failed: ' + e.message);
  process.exitCode = 1;
}
