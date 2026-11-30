import { mkdirSync, rmSync, copyFileSync, writeFileSync } from 'node:fs';
import { configuration } from './routing.mjs';
const config = configuration(process.env.BACKEND_ORIGIN);
const output = new URL('./.vercel/output/', import.meta.url);
rmSync(output, { recursive: true, force: true });
mkdirSync(new URL('static/', output), { recursive: true });
mkdirSync(new URL('static/oauth/', output), { recursive: true });
copyFileSync(new URL('./public/oauth/client-metadata.json', import.meta.url), new URL('static/oauth/client-metadata.json', output));
// The public pages, the same in every mode: the front page, the privacy policy (no sign-in; see platform/privacy/README.md), the branded 404, and what browsers,
// link previews and search engines ask for.
const PUBLIC = ['index.html', 'privacy.html', '404.html', 'robots.txt', 'sitemap.xml', 'favicon.svg', 'favicon.ico', 'apple-touch-icon.png', 'icon-512.png', 'site.webmanifest', 'og.png'];
for (const name of PUBLIC) copyFileSync(new URL('./public/' + name, import.meta.url), new URL('static/' + name, output));
const routes = [{ src: '^/.*$', headers: Object.fromEntries(config.headers[0].headers.map(h => [h.key,h.value])), continue: true }];
if (config.rewrites) {
  const backend = new URL(config.rewrites[0].destination).origin;
  routes.push(
    { src: '^/account/?$', dest: backend + '/account/' },
    { src: '^/account/(.*?)/?$', dest: backend + '/account/$1/' },
    { src: '^/(auth|v1|app)(/.*)?$', dest: backend + '/$1$2' }
  );
} else {
  // Not connected to a server yet: say so at /setup. The front page still shows, so a preview deployment can be reviewed.
  copyFileSync(new URL('./public/setup.html', import.meta.url), new URL('static/setup.html', output));
  routes.push({ src: '^/setup/?$', dest: '/setup.html' });
}
routes.push({ src: '^/$', dest: '/index.html' });
routes.push({ src: '^/privacy/?$', dest: '/privacy.html' });
routes.push({ handle: 'filesystem' }, { src: '^/.*$', dest: '/404.html', status: 404 });
writeFileSync(new URL('config.json', output), JSON.stringify({version:3,routes},null,2)+'\n');
console.log(config.rewrites ? 'Customer HTTPS backend routing built.' : 'Setup routing built (no backend).');
