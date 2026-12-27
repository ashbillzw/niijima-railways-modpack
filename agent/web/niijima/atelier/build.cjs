const fs = require('node:fs');
const { createHash } = require('node:crypto');
const esbuild = require('esbuild');
const icon = require('./icons.cjs');

process.chdir(__dirname);
const read = file => fs.readFileSync(file, 'utf8');
const { outputFiles: [bundle] } = esbuild.buildSync({
  stdin: {
    contents: "import './studio.js'; import './v3.js'; import './atelier.js'; import './wardrobe.js'",
    resolveDir: __dirname,
  },
  loader: { '.woff2': 'binary', '.ttf': 'binary', '.png': 'dataurl' },
  bundle: true, write: false, minify: true, charset: 'utf8', legalComments: 'inline',
  banner: { js: '/*' + read('node_modules/three/LICENSE') + '*/' },
});
const hash = createHash('sha256').update(bundle.contents).digest('hex').slice(0, 12);
const script = 'atelier-' + hash + '.js';
const css = ['studio.css', 'atelier.css', 'gallery.css', 'salon.css', 'salon-details.css',
  'responsive.css', 'album-responsive.css', 'tools-responsive.css', 'fold.css', 'fold-responsive.css', 'entrance.css']
  .map(read).join('\n')
  .replace(/@rim-(\w+)@/g, (_, key) =>
    'url("data:image/svg+xml,' + encodeURIComponent(read('portrait-' + key + '.svg')) + '")');
const page = read('studio.html')
  .replace('@script@', script)
  .replace('<!--SALON-->', () => read('salon.html'))
  .replace('@connecting@', () => 'data:image/png;base64,' + fs.readFileSync('connecting.png').toString('base64'))
  .replace(/@(\w+)@/g, (_, key) => icon(key))
  .replace('/*COMMON*/', () => read('common.css'))
  .replace('/*STUDIO*/', () => css);

fs.mkdirSync('build/licenses', { recursive: true });
for (const file of fs.readdirSync('fonts').filter(f => f.endsWith('OFL.txt'))) {
  fs.copyFileSync('fonts/' + file, 'build/licenses/' + file);
}
fs.copyFileSync('node_modules/three/LICENSE', 'build/licenses/three.txt');
fs.writeFileSync('build/' + script, bundle.contents);
fs.writeFileSync('build/index.html', page.replace(/\r?\n/g, '\r\n'));
console.log('build/index.html + ' + script);
