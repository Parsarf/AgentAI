import assert from 'node:assert/strict';
import { configuration } from './routing.mjs';
assert.equal(configuration().rewrites, undefined);
const c = configuration('https://backend.agentai-demo.com');
assert.deepEqual(c.rewrites.map(r => r.source), ['/account/:path*','/auth/:path*','/v1/:path*','/app/:path*']);
assert.equal(c.rewrites[0].destination, 'https://backend.agentai-demo.com/account/:path*');
assert.ok(c.headers[0].headers.every(h => h.value === 'no-store' || h.value === '0'));
for (const origin of ['http://backend.agentai-demo.com','https://localhost','https://127.0.0.1',
  'https://10.0.0.1','https://[::1]','https://backend.local','https://backend.invalid',
  'https://user:password@backend.agentai-demo.com','https://backend.agentai-demo.com/path',
  'https://backend.agentai-demo.com?x=1','https://backend.agentai-demo.com#x',
  'https://backend.agentai-demo.com:444','garbage']) assert.throws(() => configuration(origin));
console.log('Vercel configuration checks passed (fixed routing, no-store, invalid origins).');

// Verify the actual Build Output API rules, including Django trailing slashes.
const { execFileSync } = await import('node:child_process');
const { readFileSync, existsSync } = await import('node:fs');
const { fileURLToPath } = await import('node:url');
const directory = fileURLToPath(new URL('.', import.meta.url));
const stat = name => new URL('./.vercel/output/static/' + name, import.meta.url);
function build(origin) {
  execFileSync(process.execPath, ['build.mjs'], {cwd:directory,env:{...process.env,BACKEND_ORIGIN:origin}});
  return JSON.parse(readFileSync(new URL('./.vercel/output/config.json',import.meta.url),'utf8'));
}
// Where a path ends up, as Vercel resolves it: the routes before `handle: filesystem` (the header route continues), then a static file, then the rest.
function target(config, path) {
  let filesystem = false;
  for (const route of config.routes) {
    if (route.handle === 'filesystem') { filesystem = true; if (existsSync(stat(path.slice(1))) && path !== '/') return 'file:' + path.slice(1); continue; }
    if (!route.dest) continue;
    const pattern = new RegExp(route.src);
    if (!pattern.test(path)) continue;
    const dest = path.replace(pattern, route.dest);
    return filesystem && route.status ? `${route.status}:${dest}` : dest;
  }
  return null;
}
const PUBLIC = ['index.html','privacy.html','404.html','robots.txt','sitemap.xml','favicon.svg','favicon.ico','apple-touch-icon.png','icon-512.png','site.webmanifest','og.png'];

const live = build('https://backend.agentai-demo.com');
assert.equal(live.version, 3);
for (const name of PUBLIC) assert.ok(existsSync(stat(name)), name + ' is in the live output');
assert.equal(existsSync(stat('setup.html')), false);
assert.equal(target(live, '/'), '/index.html');
assert.equal(target(live, '/account/'), 'https://backend.agentai-demo.com/account/');
assert.equal(target(live, '/account/login/'), 'https://backend.agentai-demo.com/account/login/');
assert.equal(target(live, '/account/login'), 'https://backend.agentai-demo.com/account/login/');
assert.equal(target(live, '/auth/login'), 'https://backend.agentai-demo.com/auth/login');
assert.equal(target(live, '/v1/requests'), 'https://backend.agentai-demo.com/v1/requests');
assert.equal(target(live, '/app/'), 'https://backend.agentai-demo.com/app/');
assert.equal(target(live, '/app/settings/account'), 'https://backend.agentai-demo.com/app/settings/account');
assert.equal(target(live, '/favicon.svg'), 'file:favicon.svg');
assert.equal(target(live, '/og.png'), 'file:og.png');
// A wrong address gets the branded page with a real 404, never the server: /internal stays unreachable.
assert.equal(target(live, '/internal/'), '404:/404.html');
assert.equal(target(live, '/nothing-here'), '404:/404.html');
assert.equal(target(live, '/setup'), '404:/404.html');
assert.ok(live.routes.at(-1).status === 404 && live.routes.at(-1).dest === '/404.html');
console.log('Build output checks passed (front page, account slashes, APIs, public files, branded 404, internal exclusion).');

// The public privacy policy is served at /privacy in both modes, ahead of the filesystem, and is never sent to the server.
assert.equal(target(live, '/privacy'), '/privacy.html'); assert.equal(target(live, '/privacy/'), '/privacy.html'); assert.equal(target(live, '/privacy.html'), 'file:privacy.html');
const setup = build('');
assert.equal(target(setup, '/'), '/index.html'); assert.equal(target(setup, '/setup'), '/setup.html'); assert.ok(existsSync(stat('setup.html')));
assert.equal(target(setup, '/privacy'), '/privacy.html'); assert.equal(target(setup, '/app/'), '404:/404.html');
for (const name of PUBLIC) assert.ok(existsSync(stat(name)), name + ' is in the setup output');
console.log('Vercel public page checks passed (both modes).');

// Search engines: the front page and the policy only; the app, account pages, APIs and the OAuth identity stay out.
const robots = readFileSync(stat('robots.txt'), 'utf8');
for (const line of ['Allow: /$', 'Allow: /privacy', 'Disallow: /app/', 'Disallow: /account/', 'Disallow: /auth/', 'Disallow: /v1/', 'Disallow: /oauth/', 'Sitemap: https://getlumina.pro/sitemap.xml'])
  assert.ok(robots.split('\n').includes(line), 'robots.txt has ' + line);
assert.ok(!/^Disallow: \/$/m.test(robots));
const sitemap = readFileSync(stat('sitemap.xml'), 'utf8');
assert.deepEqual([...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map(m => m[1]), ['https://getlumina.pro/', 'https://getlumina.pro/privacy']);
const front = readFileSync(stat('index.html'), 'utf8');
assert.ok(!/noindex/.test(front), 'the front page can be indexed');
assert.ok(/noindex/.test(readFileSync(stat('404.html'), 'utf8')) && /noindex/.test(readFileSync(stat('setup.html'), 'utf8')));
for (const tag of ['og:title', 'og:description', 'twitter:card', 'name="description"', 'rel="icon"', 'rel="manifest"'])
  assert.ok(front.includes(tag), 'the front page has ' + tag);
assert.ok(front.includes('content="https://getlumina.pro/og.png"'));
assert.ok(!/<script/i.test(front), 'the front page runs no script');
const manifest = JSON.parse(readFileSync(stat('site.webmanifest'), 'utf8'));
assert.equal(manifest.name, 'Lumina'); assert.equal(manifest.start_url, '/app/');
for (const icon of manifest.icons) assert.ok(existsSync(stat(icon.src.slice(1))), icon.src + ' exists');
const png = readFileSync(stat('og.png')); assert.equal(png.readUInt32BE(16), 1200); assert.equal(png.readUInt32BE(20), 630);
const ico = readFileSync(stat('favicon.ico')); assert.equal(ico.readUInt16LE(2), 1); assert.equal(ico[6], 32);
console.log('Search, icon and preview checks passed.');

const identity = JSON.parse(readFileSync(stat('oauth/client-metadata.json'), 'utf8'));
assert.equal(identity.client_id, 'https://getlumina.pro/oauth/client-metadata.json');
assert.deepEqual(identity.redirect_uris, ['https://getlumina.pro/v1/account/mcp/callback']);
assert.equal(identity.token_endpoint_auth_method, 'none');
assert.equal(target(live, '/oauth/client-metadata.json'), 'file:oauth/client-metadata.json');
console.log('Public MCP identity checks passed.');
