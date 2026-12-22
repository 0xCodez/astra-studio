"""Create the public starter artifacts from an explicit Git commit.

Run in the full repository. Only committed paths in studio/install/starter-files.txt
are allowed. This command does not stage, publish or download anything.
"""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
from subprocess import check_output
from io import BytesIO
import json
import re
import tarfile
import zipfile


BASE = Path(__file__).resolve().parents[1]
SETUP = BASE / 'studio' / 'install'
MEDIA = {'.jpg', '.mp4', '.glb', '.pdf'}
ZIP = 'Astra-Studio-Starter.zip'
DOC = 'Astra-Studio.md'
GROUP = '0xCodez/astra-studio'


def git(*args):
    return check_output(['git', *args], cwd=BASE)


def digest(b):
    return sha256(b).hexdigest()


def load(revision):
    sha = git('rev-parse', '--verify', '--end-of-options', revision + '^{commit}').decode().strip()
    allowed = (SETUP / 'starter-files.txt').read_text(encoding='utf-8').splitlines()
    if sorted(set(allowed)) != allowed or len({x.lower() for x in allowed}) != len(allowed):
        raise ValueError('The allowlist must be sorted and unique on macOS and Windows')
    files = {}
    archive = git('archive', '--format=tar', sha)
    with tarfile.open(fileobj=BytesIO(archive), mode='r:') as tar:
        for item in tar:
            if item.isdir():
                continue
            name = item.name
            if (name not in allowed or name in files or not item.isfile()
                    or not re.fullmatch(r'[a-zA-Z0-9_./-]+', name)
                    or any(p in ('', '.', '..') for p in name.split('/'))):
                raise ValueError('Unexpected starter entry ' + name)
            files[name] = tar.extractfile(item).read()
    if set(files) != set(allowed):
        raise ValueError('Missing starter entries ' + str(set(allowed) - set(files)))
    return sha, {k: files[k] for k in allowed}


def pack(files):
    out = BytesIO()
    with zipfile.ZipFile(out, 'w') as z:
        for path, content in files.items():
            info = zipfile.ZipInfo('astra-studio/' + path, date_time=(2020, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    out.seek(0)
    with zipfile.ZipFile(out) as z:
        expected = {'astra-studio/' + name: data for name, data in files.items()}
        if expected != {name: z.read(name) for name in z.namelist()}:
            raise ValueError('Archive did not round trip')
    return out.getvalue()


EXTRACTOR = r"""// Node.js 24. This file and Astra-Studio.md must be neighbours.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const hash = b => createHash('sha256').update(b).digest('hex');
const media = __MEDIA__;
const doc = fs.readFileSync(path.join(__dirname,'Astra-Studio.md'),'utf8').replace(/\r\n/g,'\n');
const pattern = /^~~~~~~~~\w+ file=([a-zA-Z0-9_./-]+) sha256=([0-9a-f]{64})\n([\s\S]*?)^~~~~~~~~$/gm;
const files = new Map();
function valid(name) {
  if (!/^[a-zA-Z0-9_./-]+$/.test(name) || name.split('/').some(p=>!p || p==='.' || p==='..') || files.has(name))
    throw Error('Bad path: ' + name);
}
async function main(){
  const args=process.argv.slice(2);
  if (args.length && !(args.length===1 && args[0]==='--media') && !(args.length===2 && args[0]==='--from'))
    throw Error('Use node unpack.cjs [--media | --from path-to-an-existing-starter]');
  const dest=path.join(__dirname,'astra-studio');
  if (fs.lstatSync(dest,{throwIfNoEntry:false})) throw Error('Choose a fresh folder. The destination already exists.');
  const records=[];
  for (const [,name,expected,text] of doc.matchAll(pattern)) {
    valid(name);
    const b=Buffer.from(text,'utf8');
    if (hash(b)!==expected) throw Error('Source checksum mismatch: '+name);
    records.push(name+'\t'+expected+'\n');
    files.set(name,b);
  }
  if (hash(records.join(''))!=='__SOURCE__') throw Error('Incomplete or reordered source archive');
  if (args.length) {
    for (const [name,expected] of media){
      valid(name);
      let b;
      if (args[0]==='--from') {
        b=fs.readFileSync(path.join(args[1],name));
        if (name.endsWith('.html')) b=Buffer.from(b.toString('utf8').replace(/\r\n/g,'\n'));
      } else {
        const url='https://raw.githubusercontent.com/__GROUP__/__REV__/'+name;
        const r=await fetch(url,{redirect:'error',signal:AbortSignal.timeout(90000)});
        if (!r.ok) throw Error('Could not fetch '+name+' ('+r.status+')');
        b=Buffer.from(await r.arrayBuffer());
      }
      if (hash(b)!==expected) throw Error('Media checksum mismatch: '+name);
      files.set(name,b);
    }
  }
  fs.mkdirSync(dest);
  for (const [name,b] of files){
    const to=path.join(dest,name);
    fs.mkdirSync(path.dirname(to),{recursive:true});
    fs.writeFileSync(to,b,{flag:'wx'});
  }
  console.log(files.size+' verified files → '+dest);
  console.log('cd astra-studio');
  console.log('node tools/check-studio.mjs'+(args.length?'':' --text'));
}
main().catch(e=>{console.error(e.message);process.exitCode=1});"""


def publishable_source(sha, files):
    body, media, records = [], [], []
    for name, data in files.items():
        suffix = PurePosixPath(name).suffix.lower()
        if suffix in MEDIA or name == 'studio/atlas/compare.html':
            media.append([name, digest(data)])
            continue
        source = data.decode('utf-8')
        if not source.endswith('\n') or '\r' in source or re.search(r'^~~~~~~~~', source, re.M):
            raise ValueError('Not suitable for source block: ' + name)
        lang = {'.mjs': 'js', '.py': 'python', '.md': 'markdown'}.get(suffix, suffix[1:] or 'text')
        records.append(name + '\t' + digest(data) + '\n')
        body.append(f'#### `{name}`\n\n~~~~~~~~{lang} file={name} sha256={digest(data)}\n{source}~~~~~~~~\n')
    code = (EXTRACTOR.replace('__MEDIA__', json.dumps(media, indent=2))
            .replace('__SOURCE__', digest(''.join(records).encode()))
            .replace('__GROUP__', GROUP).replace('__REV__', sha))
    intro = f"""# Astra Studio · Portable source edition

**A short route for a chat.** Open [the visual guide](https://github.com/{GROUP}/raw/{sha}/studio/atlas/Astra-Field-Guide.pdf)
and describe one scene. For plain text, jump to the `START-HERE.md` or `START-HERE.ru.md`
source block below. The 15 studies are in `studio/atlas/index.json`. Look up a real
wide view, a construction detail and motion. Preserve the user's design. Test form,
materials and contact in the camera before finishing the shot. Report anything
you could not inspect. The text archive itself contains no photographs or models.

## Restore an editable copy

1. Save this complete UTF-8 document as `Astra-Studio.md` in an empty directory.
   Use [Node.js 24](https://nodejs.org/en/download).
2. Read the JavaScript below and save that block beside this document as `unpack.cjs`.
3. Run **one** of the commands below. The destination must be new. All requested
   files are verified before writing. The extractor runs no project code.
4. Open `astra-studio/README.md`. The full install has {len(files)} files.
   See the [setup guide](https://github.com/{GROUP}/blob/main/studio/install/SETUP.md).

| Command | Contents |
|---|---|
| `node unpack.cjs` | {len(records)} text files. No network. Use `node tools/check-studio.mjs --text` inside the project. |
| `node unpack.cjs --media` | Also fetch {len(media)} media files from the exact public snapshot and verify each digest. |
| `node unpack.cjs --from ../existing-starter` | Read the same media from an existing full starter directory, offline. |

The optional download only requests public files. It sends no brief, local files or credentials.
Keep the companion ZIP if you need the complete library without internet.
The [starter snapshot](https://github.com/{GROUP}/tree/{sha}) pins this edition.

```js
{code}
```

## Source archive

Preserve the eight-tilde fences, line endings and file names. Use the raw file
when copying this document. Do not paste private credentials into the archive.

"""
    return (intro + '\n'.join(body)).encode('utf-8')


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--starter', required=True, help='Reviewed starter commit or local ref')
    parser.add_argument('--out', required=True, type=Path, help='A fresh directory')
    args = parser.parse_args()
    sha, files = load(args.starter)
    products = {ZIP: pack(files), DOC: publishable_source(sha, files)}
    checks = {**products, 'SETUP.md': (SETUP / 'SETUP.md').read_bytes()}
    products['SHA256SUMS'] = ''.join(f'{digest(b)}  {name}\n' for name, b in checks.items()).encode()
    args.out.mkdir(exist_ok=False, parents=True)
    for name, data in products.items():
        (args.out / name).write_bytes(data)
    print(sha, len(files), 'files', len(products[ZIP]), 'ZIP bytes')


if __name__ == '__main__':
    main()
