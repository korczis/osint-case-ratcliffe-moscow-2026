// The built site (_site/) served as GitHub Pages serves it: under the production path
// (site-kit.json), a directory answers with its index.html, and a missing path answers 404 with
// the site's 404.html.
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';

import { BASE } from './fixtures.mjs';

const PORT = Number(process.env.SITE_PORT ?? 4173);
const ROOT = path.resolve(import.meta.dirname, '../../_site');
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript',
  '.json': 'application/json', '.txt': 'text/plain; charset=utf-8', '.xml': 'application/xml',
  '.png': 'image/png', '.svg': 'image/svg+xml', '.pdf': 'application/pdf',
  '.md': 'text/markdown; charset=utf-8', '.yaml': 'text/yaml; charset=utf-8',
};

function resolve(pathname) {
  if (!pathname.startsWith(BASE)) return null;
  let file = path.join(ROOT, decodeURIComponent(pathname.slice(BASE.length)));
  if (!file.startsWith(ROOT)) return null;
  if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
  return fs.existsSync(file) ? file : null;
}

http.createServer((req, res) => {
  const file = resolve(new URL(req.url, 'http://localhost').pathname);
  if (!file) {
    res.writeHead(404, { 'content-type': TYPES['.html'] });
    res.end(fs.readFileSync(path.join(ROOT, '404.html')));
    return;
  }
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] ?? 'application/octet-stream' });
  res.end(fs.readFileSync(file));
}).listen(PORT, '127.0.0.1');
