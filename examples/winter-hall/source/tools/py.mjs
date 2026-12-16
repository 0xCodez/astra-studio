// Cross-platform Python launcher for npm scripts: finds python3 / python / py -3 with numpy.
// Usage: node tools/py.mjs <script.py> [args...]      (set PYTHON=... to force an interpreter)
import { spawnSync } from 'node:child_process';
import { findPython } from './lib/media.mjs';

const python = findPython();
if (!python) { console.error('python not found: install Python 3.10+ and `pip install numpy`'); process.exit(1); }
if (!python.numpy) { console.error(`${python.command} ${python.version} has no numpy: run \`${python.command} -m pip install numpy\``); process.exit(1); }
const result = spawnSync(python.command, [...python.prefix, ...process.argv.slice(2)], { stdio: 'inherit' });
process.exit(result.status ?? 1);
