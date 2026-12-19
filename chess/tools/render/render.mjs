// node render.mjs scene.glb out.png '{"w":1600,"h":1000,"eye":[..],"target":[..]}'
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const here = path.dirname(fileURLToPath(import.meta.url));
const [glb, out, json] = process.argv.slice(2);
const P = JSON.parse(json);
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const page = await browser.newPage({ viewport: { width: P.w, height: P.h }, deviceScaleFactor: 1 });
page.on('pageerror', (e) => console.error('page error:', e.message));
await page.route('http://render.local/**', (route) => {
  const u = new URL(route.request().url()).pathname;
  let f;
  if (u === '/') f = path.join(here, 'page.html');
  else if (u === '/scene.glb') f = path.resolve(glb);
  else if (u.startsWith('/three/')) f = path.join(here, 'node_modules', u);
  else return route.fulfill({ status: 404 });
  const type = f.endsWith('.html') ? 'text/html' : f.endsWith('.js') ? 'text/javascript' : 'application/octet-stream';
  route.fulfill({ status: 200, contentType: type, body: fs.readFileSync(f) });
});
await page.goto('http://render.local/#' + encodeURIComponent(JSON.stringify(P)));
await page.waitForFunction(() => document.title === 'done', null, { timeout: 300000 });
await page.locator('canvas').screenshot({ path: out });
await browser.close();
